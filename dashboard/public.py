"""Public, read-only evaluator pages: no balances beyond what the paper account itself shows evaluators,
no emails/senders, no secrets. Every claim carries an evidence tag so tested != observed != awaiting."""
import json
from . import data
from .ui import chip, esc, money, outcome_chip

DAYS = [("Mon 14 Dec", "2026-12-14"), ("Tue 15 Dec", "2026-12-15"), ("Wed 16 Dec", "2026-12-16"), ("Thu 17 Dec", "2026-12-17"), ("Fri 18 Dec", "2026-12-18"), ("Mon 21 Dec", "2026-12-21"), ("Tue 22 Dec", "2026-12-22")]
TAG = {"observed": "ok", "tested": "info", "simulator": "warn", "awaiting": "warn", "missing": "bad"}


def tag(kind, text=None):
    return chip(text or kind, TAG[kind])


def scorecard(d):
    kv, orders = d["kv"], d["orders"]
    tick = data.age(kv.get("last_tick")); live = tick is not None and tick < 900
    mails = dict(d.get("mail", [])); reps = dict((p, st) for p, st, _ in d.get("reports", []))
    sent = [p for p, st in reps.items() if st == "sent"]
    rows = [
        ("Paper-only Alpaca account, never live", tag("observed", "observed every run") if live else tag("awaiting"), "Config guard + paper-account check each tick; live endpoint refused."),
        ("Runs on its own, no human", tag("observed", "scheduler observed") if live else tag("awaiting"), f"Last run {data.human_age(tick)}. GitHub Actions cron is best-effort and can start late."),
        ("Every trade from a specific news event, with reason + link", tag("awaiting", "awaiting first trade") if not orders else tag("observed"), "Evidence gate is code-tested; no order has been placed yet."),
        ("No stock above 10%; cash never negative", tag("simulator", "simulator-tested"), "Enforced by the risk engine (7.5% long cap). Never exercised against live fills."),
        ("Exit within three trading days", tag("simulator", "simulator-tested"), "Deadline worker uses a verified NYSE calendar. Not exercised live."),
        ("At least 20 completed trades", tag("missing", f"{d['closed']} / 20"), "Not on track: the window is mostly gone and trades are not manufactured to hit a quota."),
        ("Source reliability learning", tag("tested", "built; nothing learned yet"), "Closed trades credit or debit their news source; weak sources stop qualifying. Needs completed trades to mean anything."),
        ("Policy changes by authenticated email", tag("tested", "tested; no real mail yet"), f"Mail outcomes so far: {', '.join(f'{k} {v}' for k, v in mails.items()) or 'none'}."),
        ("Daily pre-open report, quiet days included", tag("observed", "preview built") if reps else tag("awaiting"), f"Sent: {len(sent)}. Sending is disabled until the owner authorizes it."),
        ("Dashboards for head / owner / family", tag("observed", "deployed, token-gated"), "Role views need a token; family view uses a labeled demo allocation."),
        ("Daily cost of running visible", tag("observed"), "Shown to the investment head: hosting $0, model spend estimated against a $5 cap."),
        ("News links open (a dead link scores zero)", tag("tested", "checked before every entry"), "A trade is blocked unless its link opens. Headlines shown in the decision feed are not all pre-checked; only candidate trades are."),
    ]
    return ('<div class="scroll"><table><tr><th>Requirement</th><th>Evidence</th><th>Detail</th></tr>'
            + "".join(f"<tr><td>{esc(a)}</td><td>{b}</td><td class=q>{esc(c)}</td></tr>" for a, b, c in rows) + "</table></div>")


def timeline(d):
    first = min(d["per_day"]) if d["per_day"] else None
    reps = {p: st for p, st, _ in d.get("reports", [])}
    rows = []
    for label, iso in DAYS:
        n = d["per_day"].get(iso, 0)
        state = tag("missing", "system not running") if (first is None or iso < first) else (tag("observed", "shadow run") if n else tag("awaiting"))
        rows.append(f"<tr><td>{esc(label)}</td><td>{state}</td><td class=n>{n}</td><td>{esc(reps.get(iso, '—'))}</td></tr>")
    return ('<table><tr><th>US session</th><th>System</th><th class=n>News items analyzed</th><th>Report</th></tr>' + "".join(rows)
            + "</table><p class=q>The assignment window was 14-18 Dec; the owner extended the pilot to 22 Dec. Neither range was confirmed by the organizers.</p>")


def why_no(d):
    c, g = {}, {}
    for out, gate in d.get("why", []):
        c[out] = c.get(out, 0) + 1
        for r in data.parse(gate, []):
            k = str(r)[:60]; g[k] = g.get(k, 0) + 1
    top = sorted(c.items(), key=lambda x: -x[1])
    rows = "".join(f"<tr><td>{outcome_chip(o)}</td><td class=n>{n}</td></tr>" for o, n in top) or "<tr><td colspan=2 class=q>Nothing analyzed yet.</td></tr>"
    gr = "".join(f"<tr><td>{esc(k)}</td><td class=n>{n}</td></tr>" for k, n in sorted(g.items(), key=lambda x: -x[1])[:6])
    return (f'<table><tr><th>Outcome</th><th class=n>Items</th></tr>{rows}</table>'
            + (f'<h3 style="margin-top:16px">Evidence-gate rejections</h3><table>{gr}</table>' if gr else ""))


def funnel(d):
    c = d.get("counts", {})
    steps = [("News items ingested", d["n_docs"]), ("Touched the stock universe + analyzed", sum(c.values())),
             ("Cleared the gate (would trade)", c.get("would_trade", 0) + c.get("approved", 0)), ("Orders placed", len(d["orders"])), ("Round trips completed", d["closed"])]
    mx = max([n for _, n in steps] + [1])
    return "".join(f'<div style="margin:10px 0"><div class="q">{esc(a)} · <b>{n}</b></div><div class="bars" style="height:10px;margin:4px 0">'
                   f'<i style="height:100%;flex:none;width:{max(2, n * 100 // mx)}%"></i></div></div>' for a, n in steps)


def risk_monitor(d):
    kv = d["kv"]
    rows = [("Largest position vs 10% ceiling", "none open" if not d["positions"] else f"{len(d['positions'])} open"),
            ("Daily loss stop (-1%)", "tripped" if kv.get("daily_stop") == "1" else "clear"), ("Pilot drawdown stop (-3%)", "tripped" if kv.get("pilot_stop") == "1" else "clear"),
            ("Broker vs ledger reconciliation", "MISMATCH, entries blocked" if kv.get("recon_block") == "1" else "clean"), ("Order submission", "enabled" if kv.get("orders_enabled") == "true" else "disabled (shadow mode)")]
    return "<table>" + "".join(f"<tr><td>{esc(a)}</td><td class=n>{esc(b)}</td></tr>" for a, b in rows) + "</table><p class=q>Limits are starting settings, not guaranteed loss bounds; gaps and halts can prevent exits.</p>"


def policy_history(d):
    rows = "".join(f"<tr><td>{esc(v)}</td><td>{esc(src)}</td><td>{esc(str(at)[:16])}</td></tr>" for v, src, at, _ in d.get("policy", [])) or "<tr><td colspan=3 class=q>No versions.</td></tr>"
    return f"<table><tr><th>Version</th><th>Origin</th><th>Effective (UTC)</th></tr>{rows}</table><p class=q>Email content and senders are never shown here.</p>"


def job_health(d):
    kv = d["kv"]; t = data.age(kv.get("last_tick"))
    rows = [("Scheduler / worker", chip("ok", "ok") if t is not None and t < 900 else chip("stale", "warn"), data.human_age(t)),
            ("Account reconcile", chip("ok", "ok") if kv.get("recon_block") != "1" else chip("blocked", "bad"), ""),
            ("News + model path", chip("ok", "ok") if d["n_docs"] else chip("idle", "warn"), f"{d['n_docs']} items seen")]
    return "<table>" + "".join(f"<tr><td>{esc(a)}</td><td>{b}</td><td class=q>{esc(c)}</td></tr>" for a, b, c in rows) + "</table>"


def assessment(d):
    if not d.get("ok"):
        return '<section><div class="note">Live data is not reachable right now.</div></section>'
    return f"""<section><span class="badge warn">Public · read-only · evidence-tagged</span><h2>Assessment view</h2>
<p class="q">Every row says how it is known. “Simulator-tested” and “tested” are not the same as “observed”, and nothing here claims returns.</p>
<div class="grid"><div class="glass c12"><h3>Requirement scorecard</h3>{scorecard(d)}</div>
<div class="glass c6"><h3>Pilot timeline</h3>{timeline(d)}</div><div class="glass c6"><h3>Discovery funnel</h3>{funnel(d)}</div>
<div class="glass c6"><h3>Why the agent said no</h3>{why_no(d)}</div><div class="glass c6"><h3>Risk monitor</h3>{risk_monitor(d)}</div>
<div class="glass c6"><h3>Policy history</h3>{policy_history(d)}</div><div class="glass c6"><h3>Job health</h3>{job_health(d)}</div></div></section>"""


def trades(d, filt="all"):
    if not d.get("ok"):
        return '<section><div class="note">Live data is not reachable right now.</div></section>'
    o = d["orders"]
    body = "".join(f"<tr><td>{esc(c)}</td><td>{esc(t)}</td><td>{esc(s)}</td><td class=n>{q}</td><td class=n>{fq}</td><td>{chip(st, 'info')}</td></tr>" for c, t, s, q, fq, st in o)
    if not o:
        body = '<tr><td colspan=6 class=q>No orders yet. Each fill will appear here with its written reason and source link. Orders are disabled in shadow mode.</td></tr>'
    dec = []
    for at, doc, route, an, gate, out, title, url in d["analyses"][:20]:
        a = data.parse(an, {}); head = esc(title or f"doc {doc}")
        if url and str(url).startswith(("http://", "https://")):
            head = f'<a href="{esc(url)}" rel="noopener noreferrer" target="_blank">{head}</a>'
        dec.append(f"<div class='glass c12' style='margin:8px 0'><div class='sid'><span>{esc(a.get('ticker', '?'))} · {esc(a.get('direction', ''))}</span><span>{outcome_chip(out)}</span></div>"
                   f"<div>{head}</div><div class=q>{esc((a.get('thesis') or a.get('abstention_reason') or '')[:260])}</div></div>")
    return f"""<section><span class="badge warn">Public · paper trading only</span><h2>Trades and decisions</h2>
<div class="glass"><h3>Orders ledger</h3><div class="scroll"><table><tr><th>Client ID</th><th>Ticker</th><th>Side</th><th class=n>Qty</th><th class=n>Filled</th><th>State</th></tr>{body}</table></div></div>
<h3 style="margin-top:24px">Every news item considered</h3>{''.join(dec) or '<p class=q>Nothing analyzed yet.</p>'}</section>"""
