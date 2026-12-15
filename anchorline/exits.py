"""Independent exit worker. Needs no model. All exit reasons (stop, thesis, deadline)
go through request_close, which reserves only the quantity not already being closed,
so two exits cannot over-close or reverse a position."""
from datetime import datetime, timedelta
from . import calendar as cal, execution as ex

LEAD = timedelta(minutes=30)   # start closing this long before the deadline close


def set_deadline(c, ticker, entry_session, pilot_end):
    dl = cal.exit_deadline(entry_session, pilot_end)
    c.execute("INSERT INTO deadlines VALUES(?,?) ON CONFLICT(ticker) DO UPDATE SET deadline_utc=excluded.deadline_utc",
              (ticker, dl.isoformat()))
    return dl


def request_close(c, ticker, reason):
    """Reserve and persist a closing intent for the unreserved remainder. None if nothing to close."""
    c.execute("BEGIN IMMEDIATE")
    try:
        held = ex.held_qty(c, ticker)
        pending = c.execute("SELECT COALESCE(SUM(qty),0) FROM closes WHERE ticker=? AND status='active'", (ticker,)).fetchone()[0]
        qty = abs(held) - pending
        if qty <= 0:
            c.execute("COMMIT"); return None
        n = c.execute("SELECT COUNT(*) FROM closes WHERE ticker=?", (ticker,)).fetchone()[0]
        cid = f"close-{ticker}-{n+1}"
        close_id = c.execute("INSERT INTO closes(ticker,qty,reason,client_id) VALUES(?,?,?,?) RETURNING id",
                             (ticker, qty, reason, cid)).fetchone()[0]
        c.execute("INSERT INTO orders(client_id,close_id,ticker,side,qty,state) VALUES(?,?,?,?,?, 'intent')",
                  (cid, close_id, ticker, "sell" if held > 0 else "buy", qty))
        c.execute("COMMIT"); return cid
    except BaseException:
        c.execute("ROLLBACK"); raise


def run_once(c, broker, now: datetime, submit_enabled: bool):
    """One pass: reconcile open orders, then close anything past (deadline - LEAD).
    Runs on startup too, so missed deadlines are caught up. Closes are only sent while open."""
    for (cid,) in c.execute("SELECT client_id FROM orders WHERE state NOT IN ('filled','cancelled','rejected','intent')").fetchall():
        ex.reconcile(c, broker, cid)
    sent = []
    if not cal.is_open(now):
        return sent
    for t, dl in c.execute("SELECT ticker,deadline_utc FROM deadlines").fetchall():
        if now >= datetime.fromisoformat(dl) - LEAD:
            cid = request_close(c, t, "deadline")
            if cid:
                ex.submit(c, broker, cid, submit_enabled); sent.append(cid)
    return sent
