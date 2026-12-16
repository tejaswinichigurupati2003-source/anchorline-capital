"""One autonomous tick (run by the scheduler every few minutes). Order: verify account -> snapshot ->
reconcile -> loss triggers -> exits (independent of models) -> entries (only if reconciled, not stopped,
model budget ok). Exits and reconciliation never depend on the model/news path."""
import os
import sys
from datetime import date, datetime, timezone
from decimal import Decimal as D

from . import learning, policy as pol, calendar as cal, config, exits, execution as ex, pipeline as pl, reconcile as rc, report, risk
from .alpaca import ReadOnlyClient
from .alpaca_exec import AlpacaBroker
from .universe import UNIVERSE

PILOT_END = date(2026, 12, 18)       # PDF date; UNCONFIRMED. Override with PILOT_END_DATE.
ROUTES = [("gemini", "gemini-3.5-flash-lite"), ("openrouter", "google/gemini-3.5-flash-lite")]
CONC_EXIT = D("0.095")


def tick(c, cfg, client, broker, now, policy=None, pilot_end=PILOT_END, routes=ROUTES, news=None, link_check=pl.links.check):
    pol.init(c)
    policy, log = policy or pol.active_policy(c), []
    anow = now.replace(tzinfo=timezone.utc)      # calendar/exits use aware UTC; the ledger stores naive UTC
    acct = client.account()
    equity = D(acct["equity"])
    today = anow.astimezone(cal.NY).date().isoformat()
    rc.snapshot(c, acct, now)
    for k, v in (("last_tick", now.isoformat()), ("mode", cfg.mode), ("orders_enabled", str(cfg.submit_orders).lower())):
        risk._set(c, k, v)                       # heartbeat + flags for the dashboard
    if risk._get(c, "session_date") != today:
        risk.start_session(c, equity); risk._set(c, "session_date", today)
    for (cid,) in c.execute("SELECT client_id FROM orders WHERE state NOT IN ('filled','cancelled','rejected','intent')").fetchall():
        ex.reconcile(c, broker, cid)             # apply fills BEFORE comparing positions, else a fresh fill looks like a mismatch
    positions = client.positions()
    issues = rc.reconcile(c, positions, client.open_orders())
    risk.update_triggers(c, equity, policy)
    log.append(f"recon_issues={len(issues)}")
    # --- exits & order upkeep: no model, no news ---
    for (cid,) in c.execute("SELECT client_id FROM orders WHERE state='intent'").fetchall():
        if cal.is_open(anow): ex.submit(c, broker, cid, cfg.submit_orders)
    sent = exits.run_once(c, broker, anow, cfg.submit_orders)
    learned = learning.update(c)               # credit completed round trips to their news sources
    held = {p["symbol"]: p for p in positions}
    for t, p in held.items():
        reason = None
        stop_hit = D(p.get("unrealized_plpc") or 0) <= -pl.STOP_PCT
        if risk._get(c, "pilot_stop") == "1": reason = "pilot_drawdown_stop"
        elif stop_hit: reason = "stop"
        elif abs(D(p["market_value"])) >= CONC_EXIT * equity: reason = "concentration"
        if reason and cal.is_open(anow):
            cid = exits.request_close(c, t, reason)
            if cid: ex.submit(c, broker, cid, cfg.submit_orders); sent.append(cid)
    log.append(f"closes_sent={len(sent)}")
    # --- entries ---
    if issues or risk._get(c, "pilot_stop") == "1" or risk._get(c, "daily_stop") == "1":
        log.append("entries_blocked"); return log
    if news is None:
        news = client._get("/v1beta1/news?limit=50&sort=desc&include_content=true", "https://data.alpaca.markets")["news"]
    have = {r[0] for r in c.execute("SELECT doc_id FROM fetched_ids")}
    for n in news:                                  # funnel input: every distinct article ever fetched, counted once
        if str(n["id"]) not in have:
            c.execute("INSERT INTO fetched_ids VALUES(?) ON CONFLICT DO NOTHING", (str(n["id"]),))
    seen = {r[0] for r in c.execute("SELECT doc_id FROM seen_docs")}
    docs = [pl.to_doc(n) for n in news if set(n["symbols"]) & set(UNIVERSE) and str(n["id"]) not in seen][:15]   # unseen only, so old items never crowd out new ones
    counts = {}
    for d in docs:
        o = pl.process(c, d, routes, cfg.max_model_spend, now, client, policy, pilot_end, live=cfg.submit_orders, link_check=link_check)
        counts[o.split(":")[0]] = counts.get(o.split(":")[0], 0) + 1
        if o == "budget_exhausted": break
    log.append(f"docs={counts}")
    rows = c.execute("SELECT r.id,r.ticker FROM reservations r WHERE r.status='active' AND r.direction IS NOT NULL "
                     "AND NOT EXISTS (SELECT 1 FROM orders o WHERE o.reservation_id=r.id)").fetchall()
    for rid, t in rows:
        cid = f"e{rid}"
        ex.create_intent(c, rid, cid)
        exits.set_deadline(c, t, date.fromisoformat(today), pilot_end)
        if cal.is_open(anow): ex.submit(c, broker, cid, cfg.submit_orders)
    log.append(f"entries_placed={len(rows)}")
    return log


def daily_report(c, cfg, now, user, pw):
    """One pre-open report per NY date: built from 08:45 ET on session days, with catch-up later the same
    day (the reference builds missed their window and never sent). Sent only if EMAIL_SEND_ENABLED + recipient."""
    from zoneinfo import ZoneInfo
    ny = now.replace(tzinfo=timezone.utc).astimezone(ZoneInfo("America/New_York"))
    if not cal.is_session(ny.date()) or (ny.hour, ny.minute) < (8, 45):
        return
    period = ny.date().isoformat()
    if not c.execute("SELECT 1 FROM reports WHERE period=?", (period,)).fetchone():
        report.save(c, period, report.build_json(c, period, now), now)
        print("report built:", period)
    to = os.environ.get("REPORT_RECIPIENT", "")
    if to and user and pw:
        from . import mailbox
        print("report status:", report.deliver(c, period, cfg, mailbox.smtp_factory(user, pw), to, user))


def main():
    config.load_dotenv()
    cfg = config.load()
    if cfg.mode == "replay":
        raise SystemExit("worker needs TRADING_MODE=shadow|paper")
    url = config.database_url()
    if not url:
        raise SystemExit("no database URL; refusing to run (no unrecorded orders)")
    c = risk.connect(url); ex.init(c); pl.init(c); report.init(c); pol.init(c)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    user, pw, sender = (os.environ.get(k, "") for k in ("MAIL_USER", "MAIL_APP_PASSWORD", "POLICY_SENDER"))
    if user and pw and sender:                      # read-only poll; absent config = visibly idle, not an error
        from . import mailbox
        try:
            res = [pol.process(c, m, sender, now) for m in mailbox.fetch_from(user, pw, sender)]
            print("policy mail:", [r for r in res if r != "duplicate"] or "nothing new")
        except Exception as e:
            print("policy mail poll failed:", type(e).__name__)
    client = ReadOnlyClient(cfg.broker_url, os.environ["ALPACA_API_KEY_ID"], os.environ["ALPACA_API_SECRET_KEY"])
    equity = D(client.account()["equity"])
    broker = AlpacaBroker(client, cfg.submit_orders, equity)
    end = date.fromisoformat(os.environ.get("PILOT_END_DATE", PILOT_END.isoformat()))
    daily_report(c, cfg, now, user, pw)
    try:
        out = " | ".join(tick(c, cfg, client, broker, now, pilot_end=end))
    except Exception as e:                          # job health must show failures, then still fail loudly
        c.execute("INSERT INTO tick_log(at,ok,detail) VALUES(?,0,?)", (now.isoformat(), type(e).__name__)); raise
    c.execute("INSERT INTO tick_log(at,ok,detail) VALUES(?,1,?)", (now.isoformat(), out[:200]))
    print(out)


if __name__ == "__main__":
    main()
