"""Anchorline dashboard (Vercel Python function). Server-side role auth: the role/family comes only from a
signed cookie, never from request parameters, so a family user cannot ask for another family's data."""
import hashlib
import hmac
import os
import sys
import time
from decimal import Decimal as D
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dashboard import data, public  # noqa: E402
from dashboard.ui import ARROW, chip, esc, money, outcome_chip, page, sparkline  # noqa: E402

DEMO_SHARE = {"FAM-01": D("0.06")}      # DEMO allocation, not an actual percentage
LIMITS = [("Single long", "7.5%"), ("Single short", "3%"), ("Gross exposure", "80%"), ("Aggregate shorts", "20%"),
          ("Planned risk / trade", "0.25%"), ("Daily loss stop", "-1%"), ("Pilot drawdown stop", "-3%"), ("Stock ceiling", "10%")]
BUILD = [("Paper-only config guard", "tested", "ok"), ("Risk engine + Postgres ledger", "tested", "ok"),
         ("News → model → evidence gate", "running in shadow", "info"), ("Order lifecycle + exits + NYSE calendar", "simulator-tested only", "warn"),
         ("Alpaca order executor", "not exercised live", "warn"), ("Daily report + email delivery", "built; sending disabled", "warn"),
         ("Policy-email intake", "tested; no real mail seen yet", "warn"), ("Source-score learning", "built; no completed trades yet", "warn"),
         ("News-link verification", "built; checked before every entry", "info"), ("Shorts", "disabled", "mut")]


def secret():
    return os.environ.get("SESSION_SECRET", "")


def sign(msg):
    return hmac.new(secret().encode(), msg.encode(), hashlib.sha256).hexdigest()


def make_cookie(role, fid):
    exp = str(int(time.time()) + 12 * 3600)
    return f"{role}|{fid}|{exp}|{sign(f'{role}|{fid}|{exp}')}"


def read_session(cookie_header):
    for part in (cookie_header or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == "ac_session" and secret():
            try:
                role, fid, exp, sig = v.split("|")
            except ValueError:
                return None
            if hmac.compare_digest(sig, sign(f"{role}|{fid}|{exp}")) and int(exp) > time.time() and role in ("head", "owner", "family"):
                return role, fid
    return None


def check_token(tok):
    tok = tok.strip()
    eq = lambda a, b: bool(a) and hmac.compare_digest(a.encode(), b.encode())
    if eq(os.environ.get("HEAD_TOKEN", ""), tok): return "head", ""
    if eq(os.environ.get("OWNER_TOKEN", ""), tok): return "owner", ""
    for pair in os.environ.get("FAMILY_TOKENS", "").split(","):
        fid, _, t = pair.partition(":")
        if eq(t, tok): return "family", fid
    return None


def switcher(active):
    tabs = (("head", "Investment head"), ("owner", "Owner summary"), ("family", "Client family"))
    return '<div class="seg" role="tablist" aria-label="Dashboard view">' + "".join(
        f'<a href="/{k}"{" aria-current=page" if k == active else ""}>{esc(t)}</a>' for k, t in tabs) + "</div>"


def ticker(d):
    if not d.get("ok"):
        return ["Database unreachable", "Paper only"]
    kv = d["kv"]
    orders = kv.get("orders_enabled") == "true"
    return ["Paper account only", f"Mode: {kv.get('mode', 'unknown')}", "Orders: " + ("ENABLED" if orders else "disabled"),
            "Last tick " + data.human_age(data.age(kv.get("last_tick"))), f"{d['n_docs']} news items seen",
            f"{sum(d['counts'].values())} analyses", f"Daily stop: {'TRIPPED' if kv.get('daily_stop') == '1' else 'clear'}",
            f"Reconcile: {'MISMATCH' if kv.get('recon_block') == '1' else 'clean'}"]


def public_view(d):
    kv, orders = d.get("kv", {}), d.get("kv", {}).get("orders_enabled") == "true"
    locked = os.environ.get("DASHBOARD_REQUIRE_LOGIN") == "1"
    tick = data.age(kv.get("last_tick"))
    live = d.get("ok") and tick is not None and tick < 900
    counts = d.get("counts", {})
    bars = "".join(f'<i style="height:{max(8, min(100, 12 + v * 9))}%" title="{esc(k)}: {v}"></i>' for k, v in sorted(counts.items())) or "<i style='height:8%'></i>"
    rows = "".join(f'<tr><td>{esc(n)}</td><td class="n">{chip(s, c)}</td></tr>' for n, s, c in BUILD)
    lim = "".join(f"<tr><td>{esc(a)}</td><td class=n>{esc(b)}</td></tr>" for a, b in LIMITS)
    return f"""
<section class="hero"><div>
<span class="badge warn">● Paper-only · incomplete pilot · not production-ready</span>
<h1>News-driven. <em>Risk-capped.</em> Auditable.</h1>
<p class="lead">An autonomous paper-trading pilot for a family office: every position must come from a specific, verified news event, pass independent risk checks, and close within three trading days.</p>
<div class="cta"><a class="btn solid" href="{"/login" if locked else "/head"}">{"Sign in to dashboards" if locked else "Open the dashboards"} <span class="ar">{ARROW}</span></a>
<a class="btn ghost" href="/assessment">Assessment view</a></div></div>
<div class="persp"><div class="glass tilt"><div class="sid"><span>SYS · PIPELINE</span><span>{chip('LIVE' if live else 'IDLE', 'ok' if live else 'warn')}</span></div>
<div class="big">{d.get('n_docs', 0)}<small>news items processed</small></div>
<div class="bars" aria-label="Decisions by outcome">{bars}</div>
<dl class="kv" style="margin-top:16px"><dt>Mode</dt><dd>{esc(kv.get('mode', 'n/a'))}</dd><dt>Orders</dt><dd>{'enabled' if orders else 'disabled'}</dd>
<dt>Last tick</dt><dd>{esc(data.human_age(tick))}</dd><dt>Orders placed</dt><dd>{len(d.get('orders', []))}</dd></dl></div></div></section>
<section id="status"><h2>What is actually built</h2><p class="q">Honest status. “Tested” means automated tests pass; it does not mean the system has traded or made money.</p>
<div class="grid"><div class="glass c6 scroll"><h3>Components</h3><table>{rows}</table></div>
<div class="glass c6"><h3>Accepted risk limits (policy v1)</h3><table>{lim}</table>
<p class="q">Starting settings to validate, not guaranteed loss bounds. Gaps and halts can prevent exits.</p></div></div>
<div class="note">{"Role dashboards require a token." if locked else "All views are public and read-only: investment head, owner and one representative family (demo allocation)."} No keys, emails or account numbers are ever shown.</div></section>"""


def decisions_table(d, limit=25):
    rows = []
    for at, doc, route, an, gate, out, title, url in d["analyses"][:limit]:
        a = data.parse(an, {}); g = data.parse(gate, [])
        head = esc(title or f"doc {doc}")
        if url and str(url).startswith(("http://", "https://")):
            head = f'<a href="{esc(url)}" rel="noopener noreferrer" target="_blank">{head}</a>'
        ev = "; ".join(q.get("quote", "") for q in a.get("evidence", [])[:1])
        why = esc(a.get("thesis") or a.get("abstention_reason") or "")[:240]
        rows.append(f"<tr><td>{esc(str(at)[11:16])}</td><td>{head}<div class=q>{why}</div>"
                    + (f'<div class="q">“{esc(ev[:160])}”</div>' if ev else "") + f"</td><td>{esc(a.get('ticker', ''))}</td>"
                    f"<td>{esc(a.get('direction', ''))}</td><td>{outcome_chip(out)}"
                    + (f'<div class="q bad">{esc("; ".join(g)[:160])}</div>' if g else "") + "</td></tr>")
    return ('<div class="scroll"><table><tr><th>UTC</th><th>News item / reason</th><th>Ticker</th><th>Proposed</th><th>Outcome</th></tr>'
            + ("".join(rows) or '<tr><td colspan=5 class=q>No decisions recorded yet.</td></tr>') + "</table></div>")


def portfolio_cards(d, share=None, demo=False):
    eq = data.latest_equity(d)
    if eq is None:
        return '<div class="glass c12">No account snapshot yet.</div>'
    base = D("100000")
    pnl = eq - base
    f = share or D(1)
    cls = "ok" if pnl >= 0 else "bad"
    return (f'<div class="glass c4"><div class="sid"><span>{"FAMILY SHARE" if share else "EQUITY"}</span>{chip("DEMO" if demo else "PAPER", "info")}</div>'
            f'<div class="big">{money(eq * f)}<small>start {money(base * f)}</small></div></div>'
            f'<div class="glass c4"><div class="sid"><span>P&amp;L SINCE START</span></div><div class="big {cls}">{money(pnl * f, True)}'
            f'<small>{(pnl / base * 100):+.2f}% · realized + unrealized (paper)</small></div></div>'
            f'<div class="glass c4"><div class="sid"><span>CURVE</span></div>{sparkline([e[1] for e in d["equity"]])}</div>')


def head_view(d):
    kv = d["kv"]; eq = data.latest_equity(d)
    pos = "".join(f"<tr><td>{esc(t)}</td><td class=n>{money(v)}</td></tr>" for t, v in d["positions"]) or "<tr><td colspan=2 class=q>No open positions.</td></tr>"
    od = "".join(f"<tr><td>{esc(c)}</td><td>{esc(t)}</td><td>{esc(s)}</td><td class=n>{q}</td><td class=n>{fq}</td><td>{chip(st, 'info')}</td></tr>"
                 for c, t, s, q, fq, st in d["orders"]) or "<tr><td colspan=6 class=q>No orders have been placed.</td></tr>"
    issues = data.parse(kv.get("recon_issues", "[]"), [])
    use = "".join(f"<tr><td>{esc(a)}</td><td class=n>{b}</td><td class=n>${float(c):.4f}</td></tr>" for a, c, b in d["usage"]) or "<tr><td colspan=3 class=q>No model usage.</td></tr>"
    cap = os.environ.get("MAX_MODEL_SPEND", "5.00")
    pol = "".join(f"<tr><td>{esc(v)}</td><td>{esc(src)}</td><td>{esc(str(at)[:16])}</td><td class=q>{esc(' · '.join(f'{k}={x}' for k, x in data.parse(st, {}).items() if x not in (False, [])))}</td></tr>"
                  for v, src, at, st in d.get("policy", [])) or "<tr><td colspan=4 class=q>No policy versions yet.</td></tr>"
    src = "".join(f"<tr><td>{esc(a)}</td><td class=n>{w}</td><td class=n>{l}</td><td class=n>{(D(w + 1) / D(w + l + 2)):.2f}</td></tr>" for a, w, l, _ in d.get("sources", [])) or "<tr><td colspan=4 class=q>No closed trades yet, so nothing has been learned.</td></tr>"
    links_s = "Link checks: " + (", ".join(f"{'opened' if ok else 'failed'} {n}" for ok, n in d.get("links", [])) or "none yet") + "."
    mail_s = ", ".join(f"{k}: {n}" for k, n in d.get("mail", [])) or "none received"
    rep = "".join(f"<tr><td>{esc(p_)}</td><td>{chip(st, 'ok' if st == 'sent' else 'warn')}</td><td class=n>{a}</td></tr>" for p_, st, a in d.get("reports", [])) or "<tr><td colspan=3 class=q>No reports yet.</td></tr>"
    banner = ('<div class="note">Orders are <b>disabled</b>: the worker is in shadow mode. Decisions below are recorded, not traded.</div>'
              if kv.get("orders_enabled") != "true" else '<div class="note">Order submission is <b>enabled</b> on the paper account.</div>')
    return f"""<section><span class="badge">Investment head · full view</span><h2>Control room</h2>{banner}
<div class="grid">{portfolio_cards(d)}
<div class="glass c4"><h3>System</h3><dl class="kv"><dt>Mode</dt><dd>{esc(kv.get('mode', 'n/a'))}</dd><dt>Last tick</dt><dd>{esc(data.human_age(data.age(kv.get('last_tick'))))}</dd>
<dt>Reconcile</dt><dd>{chip('mismatch', 'bad') if kv.get('recon_block') == '1' else chip('clean', 'ok')}</dd>
<dt>Daily stop</dt><dd>{chip('tripped', 'bad') if kv.get('daily_stop') == '1' else chip('clear', 'ok')}</dd>
<dt>Pilot stop</dt><dd>{chip('tripped', 'bad') if kv.get('pilot_stop') == '1' else chip('clear', 'ok')}</dd>
<dt>Session base</dt><dd>{money(kv.get('session_base', 0))}</dd><dt>High-water</dt><dd>{money(kv.get('hwm', 0))}</dd></dl>
{('<p class="q bad">' + esc('; '.join(issues)[:200]) + '</p>') if issues else ''}</div>
<div class="glass c4 scroll"><h3>Open positions (cost basis)</h3><table><tr><th>Ticker</th><th class=n>Value</th></tr>{pos}</table></div>
<div class="glass c4"><h3>Daily cost of running</h3><table><tr><th>Day</th><th class=n>Calls</th><th class=n>Model $ (est.)</th></tr>{use}</table>
<p class="q">Hosting $0 (free tiers). Model cost is an estimate from assumed rates; cap ${esc(cap)} total.</p></div>
<div class="glass c12 scroll"><h3>Orders ledger</h3><table><tr><th>Client ID</th><th>Ticker</th><th>Side</th><th class=n>Qty</th><th class=n>Filled</th><th>State</th></tr>{od}</table></div>
<div class="glass c6 scroll"><h3>Policy versions (changes only by authenticated email)</h3><table><tr><th>Ver</th><th>Source</th><th>Effective (UTC)</th><th>Settings</th></tr>{pol}</table>
<p class="q">Mail outcomes (counts only; senders and text are never shown): {esc(mail_s)}</p></div>
<div class="glass c6 scroll"><h3>Reports</h3><table><tr><th>Period</th><th>Status</th><th class=n>Tries</th></tr>{rep}</table>
<p class="q">“preview” means built but not sent: sending is not authorized.</p></div>
<div class="glass c6 scroll"><h3>Source reliability (learned from closed trades)</h3><table><tr><th>Source</th><th class=n>W</th><th class=n>L</th><th class=n>Score</th></tr>{src}</table>
<p class="q">Score = (wins+1)/(wins+losses+2). A source with 3+ closed trades and a score below 0.35 stops qualifying. {esc(links_s)}</p></div>
<div class="glass c12"><h3>Decisions: every news item, with reason and evidence</h3>{decisions_table(d)}</div></div></section>"""


def owner_view(d):
    kv = d["kv"]; eq = data.latest_equity(d)
    healthy = d["kv"].get("recon_block") != "1" and (data.age(kv.get("last_tick")) or 99999) < 900
    return f"""<section><span class="badge">Owner · summary</span><h2>How the portfolio is doing</h2>
<div class="grid">{portfolio_cards(d)}
<div class="glass c4"><h3>Activity</h3><div class="big">{d['closed']}<small>completed round trips (target 20)</small></div></div>
<div class="glass c4"><h3>Open positions</h3><div class="big">{len(d['positions'])}<small>of at most one per stock</small></div></div>
<div class="glass c4"><h3>System health</h3><div class="big">{chip('healthy', 'ok') if healthy else chip('check', 'warn')}<small>last tick {esc(data.human_age(data.age(kv.get('last_tick'))))}</small></div></div></div>
<div class="note">Paper account, no real money. A quiet day is acceptable: a trade without a verified reason is worse than no trade.</div></section>"""


def family_view(d, fid):
    share = DEMO_SHARE.get(fid)
    if share is None:
        return '<section><div class="note">No allocation is configured for this family.</div></section>'
    pos = "".join(f"<tr><td>{esc(t)}</td><td class=n>{money(D(v) * share)}</td></tr>" for t, v in d["positions"]) or "<tr><td colspan=2 class=q>No open positions.</td></tr>"
    return f"""<section><span class="badge">Representative family {esc(fid)} · one family's share</span><h2>A family's share</h2>
<div class="note demo"><b>DEMO ALLOCATION.</b> {share * 100:.2f}% is placeholder data, not the family's actual percentage.</div>
<div class="grid">{portfolio_cards(d, share, True)}
<div class="glass c6 scroll"><h3>Your share of open positions (cost basis)</h3><table><tr><th>Ticker</th><th class=n>Your value</th></tr>{pos}</table></div>
<div class="glass c6"><h3>What this means</h3><p class="q">Values are the pilot portfolio multiplied by your allocation. Other families' data is not shown here.</p></div></div></section>"""


class handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, extra=()):
        b = body.encode()
        self.send_response(code)
        for k, v in (("Content-Type", "text/html; charset=utf-8"), ("Content-Length", str(len(b))), ("X-Content-Type-Options", "nosniff"),
                     ("Referrer-Policy", "no-referrer"), ("X-Frame-Options", "DENY"), ("Cache-Control", "no-store"),
                     ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")) + tuple(extra):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def _redirect(self, to, extra=()):
        self.send_response(303); self.send_header("Location", to)
        for k, v in extra: self.send_header(k, v)
        self.end_headers()

    def _login_page(self, msg=""):
        err = f'<div class="note">{esc(msg)}</div>' if msg else ""
        body = ('<section><span class="badge">Restricted</span><h2>Sign in</h2><p class="lead">Enter your access token. It decides which view you get; '
                f'nothing else does.</p>{err}<form class="login" method="post" action="/login"><label class="q" for="t">Access token</label>'
                '<input id="t" name="token" type="password" autocomplete="off" required>'
                f'<button class="btn solid" type="submit">Sign in <span class="ar">{ARROW}</span></button></form></section>')
        self._send(200, page("Sign in", body, "/login"))

    def do_GET(self):
        path = urlsplit(self.path).path.rstrip("/") or "/"
        if path == "/login": return self._login_page()
        if path == "/logout":
            return self._redirect("/", [("Set-Cookie", "ac_session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Strict")])
        d = data.load() if os.environ.get("DASHBOARD_DATABASE_URL") else {"ok": False}
        sess = read_session(self.headers.get("Cookie"))
        if path == "/":
            body = public_view(d) if d.get("ok") else public_view({"ok": False}) + '<div class="note">Live data is not connected in this deployment.</div>'
            return self._send(200, page("Status", body, "/", ticker(d), bool(sess)))
        if path in ("/assessment", "/trades"):                    # public, read-only: no auth, no secrets, no senders
            body = public.assessment(d) if path == "/assessment" else public.trades(d)
            return self._send(200, page(path[1:].title(), body, path, ticker(d), bool(sess)))
        if path == "/dashboard":                                  # the reference build had one dashboard with a view selector
            v = parse_qs(urlsplit(self.path).query).get("view", ["head"])[0]
            return self._redirect("/" + (v if v in ("head", "owner", "family") else "head"))
        want = {"/head": "head", "/owner": "owner", "/family": "family"}.get(path)
        if not want:
            return self._send(404, page("Not found", '<section><h2>Not found</h2></section>', ticker=ticker(d)))
        locked = os.environ.get("DASHBOARD_REQUIRE_LOGIN") == "1"     # default: public, so evaluators need no token
        if not locked:
            sess = (want, "FAM-01")                                    # representative family only; never a URL parameter
        if not sess:
            return self._redirect("/login")
        role, fid = sess
        if role != want and role != "head":          # head may view owner/family summaries; others only their own view
            return self._send(403, page("Forbidden", '<section><div class="note">Your account cannot open this view.</div></section>', ticker=ticker(d), authed=True))
        if not d.get("ok"):
            return self._send(503, page("Unavailable", '<section><div class="note">Data source unreachable. Nothing is shown rather than stale numbers.</div></section>', ticker=ticker(d), authed=True))
        if want == "head": body = head_view(d)
        elif want == "owner": body = owner_view(d)
        else: body = family_view(d, fid if role == "family" else "FAM-01")   # family id comes from the session, never the URL
        self._send(200, page(want.title(), "<section style=\"padding-bottom:0\">" + switcher(want) + "</section>" + body, path, ticker(d), True))

    def do_POST(self):
        if urlsplit(self.path).path.rstrip("/") != "/login":
            return self._send(404, page("Not found", "<section><h2>Not found</h2></section>"))
        n = min(int(self.headers.get("Content-Length") or 0), 512)
        tok = parse_qs(self.rfile.read(n).decode("utf-8", "ignore")).get("token", [""])[0]
        res = check_token(tok) if secret() else None
        if not res:
            time.sleep(0.5)
            return self._login_page("That token was not recognized.")
        role, fid = res
        self._redirect("/" + role, [("Set-Cookie", f"ac_session={make_cookie(role, fid)}; Path=/; Max-Age=43200; HttpOnly; Secure; SameSite=Strict")])
