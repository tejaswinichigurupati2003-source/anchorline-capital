"""Order lifecycle over a Broker. Intent is persisted BEFORE the send; an unknown
send result is reconciled by client_order_id before any retry; fills apply once
(PRIMARY KEY on fill_id). Reservation stays at full notional until the order is
terminal, while fills also raise the position: this double-counts partials, which
is conservative. shortcut: no partial release (R12), upgrade before unattended use."""
from decimal import Decimal as D

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders(client_id TEXT PRIMARY KEY, reservation_id INTEGER, close_id INTEGER, ticker TEXT NOT NULL,
  side TEXT NOT NULL, qty INTEGER NOT NULL, state TEXT NOT NULL, filled_qty INTEGER NOT NULL DEFAULT 0, broker_id TEXT);
CREATE TABLE IF NOT EXISTS closes(id INTEGER PRIMARY KEY, ticker TEXT NOT NULL, qty INTEGER NOT NULL, reason TEXT NOT NULL,
  client_id TEXT UNIQUE NOT NULL, status TEXT NOT NULL DEFAULT 'active');
CREATE TABLE IF NOT EXISTS deadlines(ticker TEXT PRIMARY KEY, deadline_utc TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fills(fill_id TEXT PRIMARY KEY, client_id TEXT NOT NULL, qty INTEGER NOT NULL, price TEXT NOT NULL);
"""
TERMINAL = {"filled", "cancelled", "rejected"}


class BrokerTimeout(Exception):
    pass


class SubmissionDisabled(Exception):
    pass


class BrokerRejected(Exception):
    pass


def held_qty(c, ticker):
    """Signed quantity from applied fills (buy +, sell -). Source of truth for closing."""
    return c.execute("SELECT COALESCE(SUM(CASE o.side WHEN 'buy' THEN f.qty ELSE -f.qty END),0) FROM fills f "
                     "JOIN orders o ON o.client_id=f.client_id WHERE o.ticker=?", (ticker,)).fetchone()[0]


def init(c):
    c.executescript(SCHEMA)


def create_intent(c, reservation_id, client_id):
    """Persist intent for an active reservation (state 'intent'). Idempotent on client_id."""
    r = c.execute("SELECT ticker,direction,qty FROM reservations WHERE id=? AND status='active'", (reservation_id,)).fetchone()
    if not r:
        raise ValueError("no active reservation")
    side = "buy" if r[1] == "long" else "sell"
    c.execute("INSERT INTO orders(client_id,reservation_id,ticker,side,qty,state) VALUES(?,?,?,?,?,'intent') ON CONFLICT DO NOTHING",
              (client_id, reservation_id, r[0], side, int(r[2])))


def submit(c, broker, client_id, enabled: bool):
    if not enabled:
        raise SubmissionDisabled("ORDER_SUBMISSION_ENABLED is false")
    row = c.execute("SELECT ticker,side,qty,state FROM orders WHERE client_id=?", (client_id,)).fetchone()
    if not row:
        raise ValueError("no persisted intent; refusing to send")
    if row[3] == "intent":
        c.execute("UPDATE orders SET state='submitting' WHERE client_id=? AND state='intent'", (client_id,))
        try:
            broker.submit(client_id, row[0], row[1], row[2])
            c.execute("UPDATE orders SET state='submitted' WHERE client_id=?", (client_id,))
        except BrokerTimeout:
            c.execute("UPDATE orders SET state='unknown' WHERE client_id=?", (client_id,))
        except BrokerRejected:                          # definitive refusal: release what it reserved
            c.execute("UPDATE orders SET state='rejected' WHERE client_id=?", (client_id,))
            c.execute("UPDATE reservations SET status='closed' WHERE id=(SELECT reservation_id FROM orders WHERE client_id=?)", (client_id,))
            c.execute("UPDATE closes SET status='closed' WHERE id=(SELECT close_id FROM orders WHERE client_id=?)", (client_id,))
            return
    # submitting/unknown (e.g. after a crash): never resend blind; look it up first
    reconcile(c, broker, client_id)


def reconcile(c, broker, client_id):
    """Adopt broker truth by client id; apply each fill once; resolve unknown sends."""
    state = c.execute("SELECT state FROM orders WHERE client_id=?", (client_id,)).fetchone()[0]
    b = broker.get_by_client_id(client_id)
    if b is None:
        if state in ("submitting", "unknown"):          # broker has no record: safe to resend once
            row = c.execute("SELECT ticker,side,qty FROM orders WHERE client_id=?", (client_id,)).fetchone()
            try:
                broker.submit(client_id, *row)
                c.execute("UPDATE orders SET state='submitted' WHERE client_id=?", (client_id,))
            except BrokerTimeout:
                c.execute("UPDATE orders SET state='unknown' WHERE client_id=?", (client_id,))
        return
    c.execute("BEGIN IMMEDIATE")
    try:
        o = c.execute("SELECT ticker,side,reservation_id,close_id FROM orders WHERE client_id=?", (client_id,)).fetchone()
        for f in b["fills"]:
            if c.execute("INSERT INTO fills VALUES(?,?,?,?) ON CONFLICT DO NOTHING", (f["id"], client_id, f["qty"], str(f["price"]))).rowcount:
                signed = D(f["price"]) * f["qty"] * (1 if o[1] == "buy" else -1)
                cur = c.execute("SELECT signed_value FROM positions WHERE ticker=?", (o[0],)).fetchone()
                new = (D(cur[0]) if cur else D(0)) + signed      # exact Decimal; inside the locked transaction
                c.execute("INSERT INTO positions VALUES(?,?) ON CONFLICT(ticker) DO UPDATE SET signed_value=excluded.signed_value",
                          (o[0], str(new)))
        filled = c.execute("SELECT COALESCE(SUM(qty),0) FROM fills WHERE client_id=?", (client_id,)).fetchone()[0]
        st = b["status"] if b["status"] in TERMINAL else ("partial" if filled else "submitted")
        c.execute("UPDATE orders SET state=?,filled_qty=?,broker_id=? WHERE client_id=?", (st, filled, b["id"], client_id))
        if st in TERMINAL:
            c.execute("UPDATE reservations SET status='closed' WHERE id=?", (o[2],))
            c.execute("UPDATE closes SET status='closed' WHERE id=?", (o[3],))
        if o[3] is not None and held_qty(c, o[0]) == 0:   # a CLOSE left us flat: drop position value and deadline
            c.execute("DELETE FROM positions WHERE ticker=?", (o[0],))
            c.execute("DELETE FROM deadlines WHERE ticker=?", (o[0],))
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK"); raise


class SimBroker:
    """Deterministic fault-controllable stand-in. Simulated behaviour only; says nothing about Alpaca."""
    def __init__(self):
        self.orders, self.timeout_next_submit = {}, False

    def submit(self, client_id, ticker, side, qty):
        if client_id in self.orders:
            raise ValueError("duplicate client_order_id")  # Alpaca also rejects duplicates
        self.orders[client_id] = {"id": f"B{len(self.orders)+1}", "status": "accepted", "fills": [], "qty": qty}
        if self.timeout_next_submit:
            self.timeout_next_submit = False
            raise BrokerTimeout()                         # accepted, but the caller never hears

    def fill(self, client_id, fill_id, qty, price):
        o = self.orders[client_id]; o["fills"].append({"id": fill_id, "qty": qty, "price": price})
        if sum(f["qty"] for f in o["fills"]) >= o["qty"]: o["status"] = "filled"

    def cancel(self, client_id):
        if self.orders[client_id]["status"] != "filled": self.orders[client_id]["status"] = "cancelled"

    def get_by_client_id(self, client_id):
        o = self.orders.get(client_id)
        return None if o is None else {**o, "fills": list(o["fills"])}
