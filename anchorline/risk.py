"""Deterministic risk engine + SQLite ledger. The model never reaches this
module's approvals: it only supplies a Proposal; quantity comes from code.
All money is Decimal (stored as TEXT). Reservation is one BEGIN IMMEDIATE
transaction, so concurrent requests cannot jointly oversubscribe."""
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from . import db
from decimal import Decimal as D, ROUND_FLOOR

SCHEMA = """
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS equity(id INTEGER PRIMARY KEY, at TEXT NOT NULL, equity TEXT NOT NULL, funding TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS positions(ticker TEXT PRIMARY KEY, signed_value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY, idem_key TEXT UNIQUE NOT NULL, at TEXT NOT NULL,
  ticker TEXT, direction TEXT, approved INTEGER NOT NULL, qty TEXT, reasons TEXT NOT NULL, policy_version TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reservations(id INTEGER PRIMARY KEY, decision_id INTEGER UNIQUE NOT NULL, ticker TEXT NOT NULL,
  direction TEXT NOT NULL, qty TEXT NOT NULL, notional TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'active');
"""


@dataclass(frozen=True)
class Policy:
    version: str = "p1"
    long_cap: D = D("0.075")
    short_cap: D = D("0.03")
    gross_cap: D = D("0.80")
    short_total_cap: D = D("0.20")
    risk_per_trade: D = D("0.0025")
    daily_trigger: D = D("0.99")
    pilot_trigger: D = D("0.97")
    stock_ceiling: D = D("0.10")
    max_quote_age: timedelta = timedelta(seconds=60)
    shorts_enabled: bool = False  # gated; see docs/03 short gate
    paused: bool = False          # policy email: no new entries
    excluded: frozenset = frozenset()   # policy email: blocked tickers
    stop_pct: D = D("0.04")        # candidate strategy stop distance (unvalidated)


@dataclass(frozen=True)
class Proposal:
    idem_key: str          # stable per event+direction; replays return the same decision
    ticker: str
    direction: str         # "long" | "short"
    entry: D
    stop: D                # from strategy/invalidation, never tightened here
    cost_per_share: D      # conservative spread+slippage allowance
    liquidity_qty: int     # from a documented volume/spread rule, supplied by caller


def connect(target, schema=None):
    c = db.connect(target, schema)
    c.executescript(SCHEMA)
    return c


def _get(c, k, default=None):
    r = c.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
    return r[0] if r else default


def _set(c, k, v):
    c.execute("INSERT INTO kv VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))


def record_equity(c, at: datetime, equity: D, funding: D):
    c.execute("INSERT INTO equity(at,equity,funding) VALUES(?,?,?)", (at.isoformat(), str(equity), str(funding)))


def set_position(c, ticker, signed_value: D):
    c.execute("INSERT INTO positions VALUES(?,?) ON CONFLICT(ticker) DO UPDATE SET signed_value=excluded.signed_value",
              (ticker, str(signed_value)))


def start_session(c, equity: D):
    """Persist the daily base; pilot high-water mark only ever rises."""
    _set(c, "session_base", equity)
    _set(c, "daily_stop", "0")
    if equity > D(_get(c, "hwm", "0")):
        _set(c, "hwm", equity)


def update_triggers(c, equity: D, p: Policy):
    """Call on every equity update. Trips are persisted (survive restart) and
    cancel pending entries. Exactly-at-threshold trips (<=)."""
    c.execute("BEGIN IMMEDIATE")
    try:
        if equity > D(_get(c, "hwm", "0")):
            _set(c, "hwm", equity)
        tripped = False
        base, hwm = D(_get(c, "session_base", "0")), D(_get(c, "hwm", "0"))
        if base and equity <= base * p.daily_trigger:
            _set(c, "daily_stop", "1"); tripped = True
        if hwm and equity <= hwm * p.pilot_trigger:
            _set(c, "pilot_stop", "1"); tripped = True
        if tripped:
            c.execute("UPDATE reservations SET status='cancelled' WHERE status='active'")
        c.execute("COMMIT")
    except BaseException:
        c.execute("ROLLBACK"); raise


def _floor(x: D) -> int:
    return int(x.to_integral_value(ROUND_FLOOR)) if x > 0 else 0


def reserve(c, pr: Proposal, p: Policy, now: datetime) -> dict:
    """Approve/resize/reject and, if approved, reserve atomically. Idempotent."""
    c.execute("BEGIN IMMEDIATE")
    try:
        row = c.execute("SELECT id,approved,qty,reasons FROM decisions WHERE idem_key=?", (pr.idem_key,)).fetchone()
        if row:
            c.execute("COMMIT")
            return {"id": row[0], "approved": bool(row[1]), "qty": int(row[2] or 0), "reasons": json.loads(row[3]), "replay": True}
        qty, why = _decide(c, pr, p, now)
        did = c.execute(
            "INSERT INTO decisions(idem_key,at,ticker,direction,approved,qty,reasons,policy_version) VALUES(?,?,?,?,?,?,?,?) RETURNING id",
            (pr.idem_key, now.isoformat(), pr.ticker, pr.direction, int(qty > 0), str(qty), json.dumps(why), p.version)).fetchone()[0]
        if qty > 0:
            c.execute("INSERT INTO reservations(decision_id,ticker,direction,qty,notional) VALUES(?,?,?,?,?)",
                      (did, pr.ticker, pr.direction, str(qty), str(pr.entry * qty)))
        c.execute("COMMIT")
        return {"id": did, "approved": qty > 0, "qty": qty, "reasons": why, "replay": False}
    except BaseException:
        c.execute("ROLLBACK"); raise


def _decide(c, pr, p, now):
    if pr.direction not in ("long", "short"):
        return 0, ["invalid direction"]
    if p.paused:
        return 0, ["entries paused by policy"]
    if pr.ticker in p.excluded:
        return 0, ["ticker excluded by policy"]
    if pr.direction == "short" and not p.shorts_enabled:
        return 0, ["shorts disabled (gate not passed)"]
    if _get(c, "pilot_stop") == "1":
        return 0, ["pilot drawdown stop active"]
    if _get(c, "recon_block") == "1":
        return 0, ["broker/ledger reconciliation mismatch"]
    if _get(c, "daily_stop") == "1":
        return 0, ["daily loss stop active"]
    eq = c.execute("SELECT at,equity,funding FROM equity ORDER BY id DESC LIMIT 1").fetchone()
    if not eq:
        return 0, ["no equity snapshot"]
    if now - datetime.fromisoformat(eq[0]) > p.max_quote_age:
        return 0, ["stale equity snapshot"]
    E, funding = D(eq[1]), D(eq[2])
    if E <= 0 or pr.entry <= 0:
        return 0, ["invalid equity or price"]
    dist = pr.entry - pr.stop if pr.direction == "long" else pr.stop - pr.entry
    if dist <= 0:
        return 0, ["stop on wrong side of entry"]

    long_x = short_x = tk = D(0)
    for t, v in c.execute("SELECT ticker,signed_value FROM positions"):
        v = D(v); long_x += max(v, 0); short_x += max(-v, 0)
        if t == pr.ticker: tk += abs(v)
    reserved = D(0)
    for t, d, n in c.execute("SELECT ticker,direction,notional FROM reservations WHERE status='active'"):
        n = D(n); reserved += n
        if d == "long": long_x += n
        else: short_x += n
        if t == pr.ticker: tk += n

    cap = (p.long_cap if pr.direction == "long" else p.short_cap) * E
    rooms = {
        "per-stock cap": (cap - tk) / pr.entry,
        "gross cap": (p.gross_cap * E - long_x - short_x) / pr.entry,
        "planned risk": p.risk_per_trade * E / (dist + pr.cost_per_share),
        "liquidity": D(pr.liquidity_qty),
        "funding": (funding - reserved) / pr.entry,  # reserved opening notional is already committed
    }
    if pr.direction == "short":
        rooms["aggregate short cap"] = (p.short_total_cap * E - short_x) / pr.entry
    sized = {k: _floor(v) for k, v in rooms.items()}
    qty = min(sized.values())
    if qty < 1:
        return 0, [f"zero size: binding={min(sized, key=sized.get)}"]
    binder = min(sized, key=sized.get)
    return qty, [f"approved {qty}; binding={binder}"]


def concentration_breaches(c, p: Policy):
    """Assignment 10% ceiling on marked values (monitor; caller cancels/reduces)."""
    E = D(c.execute("SELECT equity FROM equity ORDER BY id DESC LIMIT 1").fetchone()[0])
    return [t for t, v in c.execute("SELECT ticker,signed_value FROM positions") if abs(D(v)) > p.stock_ceiling * E]
