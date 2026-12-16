"""Pre-open report built from the ledger only (HTML + plain-text alternative), plus guarded delivery. Previews are
always available; actual sending needs EMAIL_SEND_ENABLED=true AND a configured recipient/SMTP. One report per
period key (unique), bounded retries, visible state. Nothing here is sent while sending is disabled.
The stored body is JSON (the data); text and HTML are rendered from it at send time. A legacy plain-text body still sends."""
import html
import json
import os
import smtplib
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal as D
from email.message import EmailMessage

SCHEMA = """CREATE TABLE IF NOT EXISTS reports(period TEXT PRIMARY KEY, body TEXT NOT NULL, status TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, error TEXT);"""
MAX_ATTEMPTS = 3
SITE = "https://anchorline-capital-eight.vercel.app"
REPO = "https://github.com/tejaswinichigurupati2003-source/anchorline-capital"


def init(c):
    c.executescript(SCHEMA)


def _money(x):
    return f"${D(str(x)):,.2f}"


def _one(c, sql, default=None):
    r = c.execute(sql).fetchone()
    return r[0] if r and r[0] is not None else default


def data(c, period: str, now: datetime, simulated=False) -> dict:
    q = lambda sql: c.execute(sql).fetchall()
    since = (now - timedelta(hours=24)).isoformat()
    eq = q("SELECT equity,funding FROM equity ORDER BY id DESC LIMIT 1")
    first = _one(c, "SELECT equity FROM equity ORDER BY id LIMIT 1", "100000")
    equity, cash = (eq[0] if eq else (first, first))
    dl = dict(q("SELECT ticker,deadline_utc FROM deadlines"))
    reviewed = []
    for out, an, title, url in q("SELECT a.outcome,a.analysis,d.title,d.url FROM analyses a LEFT JOIN docs d ON d.doc_id=a.doc_id "
                                 "ORDER BY a.id DESC LIMIT 8"):
        try:
            a = json.loads(an)
        except ValueError:
            a = {}
        reviewed.append(dict(ticker=a.get("ticker") or "?", outcome=out, title=title or "",
                             why=(a.get("thesis") or a.get("abstention_reason") or "no reason recorded").strip().replace("\n", " ")[:220],
                             url=url if url and str(url).startswith("http") else ""))
    ticks = c.execute("SELECT ok FROM tick_log WHERE at>=?", (since,)).fetchall()
    last_tick = _one(c, "SELECT at FROM tick_log ORDER BY id DESC LIMIT 1")
    return dict(
        period=period, generated=now.isoformat(), simulated=simulated,
        equity=str(equity), cash=str(cash), start=str(first),
        pnl=str(D(str(equity)) - D(str(first))),
        flags=dict(daily_stop=_one(c, "SELECT v FROM kv WHERE k='daily_stop'", "0") == "1",
                   pilot_stop=_one(c, "SELECT v FROM kv WHERE k='pilot_stop'", "0") == "1",
                   recon_block=_one(c, "SELECT v FROM kv WHERE k='recon_block'", "0") == "1"),
        policy=_one(c, "SELECT version FROM policy_versions ORDER BY id DESC LIMIT 1", "base"),
        mail=dict(q("SELECT outcome,COUNT(*) FROM mail_log GROUP BY 1")),
        positions=[(t, str(v), dl.get(t, "")) for t, v in q("SELECT ticker,signed_value FROM positions ORDER BY ticker")],
        orders=[tuple(r) for r in q("SELECT side,ticker,qty,filled_qty,state FROM orders ORDER BY client_id DESC LIMIT 10")],
        n_orders=_one(c, "SELECT COUNT(*) FROM orders", 0), round_trips=_one(c, "SELECT COUNT(*) FROM closes WHERE status='closed'", 0),
        n_total=_one(c, "SELECT COUNT(*) FROM analyses", 0),
        outcomes24=dict(Counter(o.split(":")[0] for (o,) in c.execute("SELECT outcome FROM analyses WHERE at>=?", (since,)).fetchall())),
        reviewed=reviewed, runs_ok=sum(1 for (o,) in ticks if o), runs_bad=sum(1 for (o,) in ticks if not o), last_tick=last_tick or "",
        spend=str(sum(D(str(r[0])) for r in q("SELECT cost FROM usage"))), cap=os.environ.get("MAX_MODEL_SPEND", ""))


def _outcomes(d):
    return ", ".join(f"{k}: {v}" for k, v in sorted(d["outcomes24"].items(), key=lambda kv: -kv[1])) or "none"


def _headline(d):
    n24 = sum(d["outcomes24"].values())
    if d["n_orders"]:
        return f"{d['n_orders']} order(s) on record, {len(d['positions'])} open position(s), {d['round_trips']} round trip(s) completed."
    return (f"No trades yet. {n24} news item(s) reviewed in the last 24 hours; none cleared the evidence, risk and link checks. "
            "A trade without a verified, supported reason is worse than no trade.")


def render_text(d) -> str:
    L = [f"ANCHORLINE CAPITAL - PRE-OPEN REPORT {d['period']}" + ("   [SIMULATED DATA - not assessed activity]" if d["simulated"] else ""),
         f"Generated {d['generated']} UTC | paper account only | dashboard {SITE}/head", "", "SUMMARY", "  " + _headline(d),
         f"  Outcomes, last 24h: {_outcomes(d)}", "", "ACCOUNT",
         f"  Equity        {_money(d['equity'])}   (P&L {_money(d['pnl'])} since start {_money(d['start'])})",
         f"  Cash          {_money(d['cash'])}",
         f"  Round trips   {d['round_trips']} of 20 target (only completed entry+exit pairs count)", "", "OPEN POSITIONS"]
    L += [f"  {t:<6} {_money(v)}  exit by {dl[:16].replace('T', ' ')} UTC" if dl else f"  {t:<6} {_money(v)}" for t, v, dl in d["positions"]] or ["  none"]
    L += ["", "RECENT ORDERS"] + ([f"  {s} {t} x{qty}  filled {fq}  ({st})" for s, t, qty, fq, st in d["orders"]] or ["  none"])
    L += ["", "NEWS REVIEWED (most recent, with the model's stated reason and source)"]
    for r in d["reviewed"] or []:
        L.append(f"  - {r['ticker']} [{r['outcome']}] {r['why']}" + (f"\n    {r['url']}" if r["url"] else ""))
    if not d["reviewed"]:
        L.append("  none yet")
    f = d["flags"]
    L += ["", "CONTROLS AND HEALTH",
          f"  Daily -1% stop: {'TRIPPED' if f['daily_stop'] else 'clear'} | Pilot -3% stop: {'TRIPPED' if f['pilot_stop'] else 'clear'} | "
          f"Broker reconciliation: {'BLOCKING new risk' if f['recon_block'] else 'clean'}",
          f"  Policy version: {d['policy']} | Worker runs last 24h: {d['runs_ok']} ok, {d['runs_bad']} failed | last run {(d['last_tick'][:16].replace('T', ' ') + ' UTC') if d['last_tick'] else 'never'}",
          f"  Model spend (estimate): {_money(d['spend'])} of {('$' + d['cap']) if d['cap'] else 'unset'} cap | Hosting cost: $0",
          "", f"Dashboard: {SITE}/head   Repository: {REPO}", "Paper trading only. Not investment advice."]
    return "\n".join(L)


def render_html(d) -> str:
    e = lambda s: html.escape(str(s), quote=True)
    pos = d["pnl"].startswith("-")
    col = "#b42318" if pos else "#067647"
    td = "padding:7px 10px;border-bottom:1px solid #e5e9f0;font-size:14px;color:#1d2433;vertical-align:top"
    th = "padding:7px 10px;text-align:left;font-size:12px;color:#5b667a;text-transform:uppercase;letter-spacing:.06em;border-bottom:2px solid #d5dbe6"

    def card(title, inner):
        return (f'<tr><td style="padding:14px 24px 0"><div style="font-size:12px;font-weight:700;letter-spacing:.12em;color:#0a7d5a;'
                f'text-transform:uppercase;margin-bottom:6px">{e(title)}</div>{inner}</td></tr>')

    def table(head, rows, empty):
        if not rows:
            return f'<div style="font-size:14px;color:#5b667a;padding:4px 0 8px">{e(empty)}</div>'
        return ('<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="border-collapse:collapse"><tr>'
                + "".join(f'<th style="{th}">{e(h)}</th>' for h in head) + "</tr>"
                + "".join("<tr>" + "".join(f'<td style="{td}">{c}</td>' for c in r) + "</tr>" for r in rows) + "</table>")

    def kpi(label, val, sub="", color="#1d2433"):
        return (f'<td width="25%" style="padding:12px 10px;border:1px solid #e5e9f0;background:#fff"><div style="font-size:11px;color:#5b667a;'
                f'text-transform:uppercase;letter-spacing:.08em">{e(label)}</div><div style="font-size:20px;font-weight:700;color:{color};'
                f'margin-top:3px">{e(val)}</div><div style="font-size:12px;color:#5b667a">{e(sub)}</div></td>')

    f = d["flags"]
    news = [(f'<b>{e(r["ticker"])}</b>', e(r["outcome"].replace("_", " ")),
             e(r["why"]) + (f'<br><a href="{e(r["url"])}" style="color:#0b6bcb">source</a>' if r["url"] else "")) for r in d["reviewed"]]
    health = (f'Daily -1% stop: <b>{"TRIPPED" if f["daily_stop"] else "clear"}</b> &nbsp;|&nbsp; Pilot -3% stop: <b>{"TRIPPED" if f["pilot_stop"] else "clear"}</b>'
              f' &nbsp;|&nbsp; Broker reconciliation: <b>{"BLOCKING new risk" if f["recon_block"] else "clean"}</b><br>'
              f'Policy version {e(d["policy"])} &nbsp;|&nbsp; Worker runs (24h): {d["runs_ok"]} ok, {d["runs_bad"]} failed &nbsp;|&nbsp; '
              f'Model spend {e(_money(d["spend"]))} of {e("$" + d["cap"]) if d["cap"] else "unset"} cap &nbsp;|&nbsp; Hosting $0')
    sim = ('<div style="background:#fff4e5;color:#8a4b00;padding:8px 24px;font-size:13px">SIMULATED DATA - not assessed activity</div>' if d["simulated"] else "")
    return f"""<!doctype html><html><body style="margin:0;background:#f1f4f8;font-family:Segoe UI,Helvetica,Arial,sans-serif">
<div style="display:none;max-height:0;overflow:hidden">{e(_headline(d))}</div>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#f1f4f8"><tr><td align="center" style="padding:18px 8px">
<table role="presentation" width="640" cellspacing="0" cellpadding="0" style="max-width:640px;width:100%;background:#f9fafc;border:1px solid #dfe5ee;border-radius:10px;overflow:hidden">
<tr><td style="background:#0b1220;padding:20px 24px"><div style="font-size:12px;letter-spacing:.2em;color:#2ee6a6;text-transform:uppercase">Anchorline Capital</div>
<div style="font-size:22px;font-weight:700;color:#fff;margin-top:4px">Pre-open report &middot; {e(d["period"])}</div>
<div style="font-size:12px;color:#9fb0c8;margin-top:4px">Paper account only &middot; generated {e(d["generated"][:16].replace("T", " "))} UTC</div></td></tr>
<tr><td>{sim}</td></tr>
{card("Summary", f'<div style="font-size:15px;color:#1d2433;line-height:1.5;padding-bottom:4px">{e(_headline(d))}</div>'
          f'<div style="font-size:13px;color:#5b667a;padding-bottom:10px">Outcomes, last 24h: {e(_outcomes(d))}</div>')}
<tr><td style="padding:6px 24px 0"><table role="presentation" width="100%" cellspacing="6" cellpadding="0"><tr>
{kpi("Equity", _money(d["equity"]), f"start {_money(d['start'])}")}{kpi("P&L", _money(d["pnl"]), "since start", col)}
{kpi("Cash", _money(d["cash"]), "unreserved funding")}{kpi("Round trips", f"{d['round_trips']} / 20", "completed target")}</tr></table></td></tr>
{card("Open positions", table(["Ticker", "Value", "Exit by (UTC)"], [(f"<b>{e(t)}</b>", e(_money(v)), e(dl[:16].replace("T", " "))) for t, v, dl in d["positions"]], "No open positions."))}
{card("Recent orders", table(["Side", "Ticker", "Qty", "Filled", "State"], [(e(s), f"<b>{e(t)}</b>", e(q), e(fq), e(st)) for s, t, q, fq, st in d["orders"]], "No orders yet."))}
{card("News reviewed (latest, with the model's stated reason)", table(["Ticker", "Outcome", "Why"], news, "No news analyzed yet."))}
{card("Controls and health", f'<div style="font-size:13px;color:#1d2433;line-height:1.7;padding-bottom:12px">{health}</div>')}
<tr><td style="padding:14px 24px 20px;font-size:12px;color:#5b667a;border-top:1px solid #e5e9f0">
<a href="{SITE}/head" style="color:#0b6bcb">Live dashboard</a> &middot; <a href="{REPO}" style="color:#0b6bcb">Repository</a><br>
Paper trading only. Not investment advice. Figures come from the system's own ledger; model-written reasons are shown as written.</td></tr>
</table></td></tr></table></body></html>"""


def build(c, period: str, now: datetime, simulated=False) -> str:
    return render_text(data(c, period, now, simulated))


def build_json(c, period: str, now: datetime, simulated=False) -> str:
    return json.dumps(data(c, period, now, simulated))


def save(c, period, body, now):
    c.execute("INSERT INTO reports(period,body,status,created_at) VALUES(?,?,'preview',?) ON CONFLICT DO NOTHING",
              (period, body, now.isoformat()))


def _message(period, body, recipient, sender):
    m = EmailMessage(); m["Subject"] = f"Anchorline pre-open report {period}"; m["From"] = sender; m["To"] = recipient
    try:
        d = json.loads(body)
        assert isinstance(d, dict)
    except (ValueError, AssertionError):
        m.set_content(body)                    # legacy / plain body
        return m
    m.set_content(render_text(d)); m.add_alternative(render_html(d), subtype="html")
    return m


def deliver(c, period, cfg, smtp_factory, recipient, sender):
    """Send at most once per period. Returns the final status."""
    st, attempts = c.execute("SELECT status,attempts FROM reports WHERE period=?", (period,)).fetchone()
    if st in ("sent", "skipped"):          # skipped = deliberately never sent (e.g. stale preview from before sending was authorized)
        return st
    if not cfg.email_send:
        return "preview"                      # sending not authorized: never contact a server
    if attempts >= MAX_ATTEMPTS:
        return "failed"
    c.execute("UPDATE reports SET attempts=attempts+1 WHERE period=?", (period,))
    body = c.execute("SELECT body FROM reports WHERE period=?", (period,)).fetchone()[0]
    try:
        with smtp_factory() as s:
            s.send_message(_message(period, body, recipient, sender))
        c.execute("UPDATE reports SET status='sent',error=NULL WHERE period=?", (period,))
    except (smtplib.SMTPException, OSError) as e:
        c.execute("UPDATE reports SET status='retry',error=? WHERE period=?", (type(e).__name__, period))
    return c.execute("SELECT status FROM reports WHERE period=?", (period,)).fetchone()[0]
