"""Event -> analysis -> code gate -> risk decision. SHADOW by default: decisions are recorded but
no reservation is held and no order exists (this module has no broker write path at all).
Candidate parameters below are NOT validated: stop 4%, liquidity 0.5% of prior-day volume, cost = spread + 5 bps."""
import html
import json
import re
from datetime import datetime, timezone
from decimal import Decimal as D

from . import calendar as cal, evidence as ev, learning, links, models, risk
from .universe import UNIVERSE, VERSION

STOP_PCT, LIQ_PCT, COST_BPS = D("0.04"), D("0.005"), D("0.0005")
SCHEMA = """CREATE TABLE IF NOT EXISTS seen_docs(doc_id TEXT PRIMARY KEY, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS analyses(id INTEGER PRIMARY KEY, doc_id TEXT NOT NULL, at TEXT NOT NULL, route TEXT NOT NULL,
  analysis TEXT NOT NULL, gate TEXT NOT NULL, outcome TEXT NOT NULL, decision_id INTEGER, universe_version TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS docs(doc_id TEXT PRIMARY KEY, title TEXT NOT NULL, url TEXT, published_at TEXT);
CREATE TABLE IF NOT EXISTS fetched_ids(doc_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS tick_log(id INTEGER PRIMARY KEY, at TEXT NOT NULL, ok INTEGER NOT NULL, detail TEXT NOT NULL);"""


def init(c):
    c.executescript(SCHEMA)
    c.executescript(links.SCHEMA)
    c.executescript(learning.SCHEMA)
    models.init(c)


def to_doc(n) -> ev.Doc:
    text = html.unescape(re.sub(r"<[^>]+>", " ", (n.get("summary") or "") + " " + (n.get("content") or "")))
    pub = datetime.fromisoformat(n["created_at"].replace("Z", "+00:00")).astimezone(timezone.utc).replace(tzinfo=None)
    return ev.Doc(str(n["id"]), n["headline"], re.sub(r"\s+", " ", text).strip(), pub, n.get("url", ""))


def entry_window_ok(now_utc: datetime):
    from datetime import timedelta
    aware = now_utc.replace(tzinfo=timezone.utc)
    d = aware.astimezone(cal.NY).date()
    return cal.is_session(d) and cal.open_at(d) + timedelta(minutes=5) <= aware <= cal.close_at(d) - timedelta(minutes=60)


def build_proposal(doc_id, a, quote, prev_volume, stop_pct=STOP_PCT) -> risk.Proposal:
    q = quote["quote"]; bid, ask = D(str(q["bp"])), D(str(q["ap"]))
    if bid <= 0 or ask <= 0 or ask < bid:
        raise ValueError("bad quote")
    long_ = a["direction"] == "long"
    entry = ask if long_ else bid
    stop = entry * (1 - stop_pct) if long_ else entry * (1 + stop_pct)
    return risk.Proposal(f"{doc_id}:{a['ticker']}:{a['direction']}", a["ticker"], a["direction"], entry, stop,
                         (ask - bid) + entry * COST_BPS, int(D(prev_volume) * LIQ_PCT))


def process(c, doc, routes, cap, now, client, policy, pilot_end, universe=UNIVERSE, live=False, link_check=links.check):
    """One document. Returns outcome string. Never raises on model failure (records and moves on)."""
    if c.execute("SELECT 1 FROM seen_docs WHERE doc_id=?", (doc.doc_id,)).fetchone():
        return "seen"
    c.execute("INSERT INTO seen_docs VALUES(?,?) ON CONFLICT DO NOTHING", (doc.doc_id, now.isoformat()))
    c.execute("INSERT INTO docs VALUES(?,?,?,?) ON CONFLICT DO NOTHING", (doc.doc_id, doc.title, doc.url, doc.published_at.isoformat()))
    a = route = None
    for route in routes:
        try:
            a, _ = models.analyze(c, route, doc.title, doc.text, now, cap); break
        except models.BudgetExhausted:
            return "budget_exhausted"           # stop new analysis; exits/reconcile are elsewhere
        except models.ModelError:
            continue
    if a is None:
        return "model_unavailable"
    gate = ev.verify(a, doc, universe, now)
    outcome, did = "abstain", None
    if a["direction"] != "abstain":
        key = ev.event_key(a["ticker"], a["event_type"], doc.published_at)
        if gate:
            outcome = "blocked_by_gate"
        elif c.execute("SELECT 1 FROM kv WHERE k=?", ("event:" + key,)).fetchone():
            outcome = "duplicate_event"
        elif not entry_window_ok(now):
            outcome = "outside_entry_window"
        elif learning.blocked(c, learning.source_of(doc.url)):
            outcome = "blocked_by_source_score"
        elif not links.verify_and_record(c, doc.doc_id, doc.url, now, link_check)[0]:
            outcome = "blocked_by_link: source link did not open"      # checked only for trades that would otherwise proceed
        else:
            try:
                cal.exit_deadline(now.replace(tzinfo=timezone.utc).astimezone(cal.NY).date(), pilot_end)
                bars = client._get(f"/v2/stocks/{a['ticker']}/bars?timeframe=1Day&limit=1&feed=iex", "https://data.alpaca.markets")
                prop = build_proposal(doc.doc_id, a, client.quote(a["ticker"]), bars["bars"][-1]["v"], policy.stop_pct)
                d = risk.reserve(c, prop, policy, now)
                did = d["id"]
                if not live:
                    c.execute("UPDATE reservations SET status='shadow' WHERE decision_id=?", (did,))   # shadow: hold nothing
                c.execute("INSERT INTO kv VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", ("event:" + key, str(did)))
                outcome = ("approved" if live else "would_trade") if d["approved"] else "risk_rejected: " + "; ".join(d["reasons"])
            except Exception as e:             # missing quote/bars or no exit window: fail closed
                outcome = f"no_trade: {type(e).__name__}: {e}"[:160]
    c.execute("INSERT INTO analyses(doc_id,at,route,analysis,gate,outcome,decision_id,universe_version) VALUES(?,?,?,?,?,?,?,?)",
              (doc.doc_id, now.isoformat(), f"{route[0]}:{route[1]}", json.dumps(a), json.dumps(gate), outcome, did, VERSION))
    return outcome
