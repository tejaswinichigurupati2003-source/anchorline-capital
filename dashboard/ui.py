"""Presentation helpers. All dynamic text goes through esc(): news/model text is untrusted."""
import html
import os
from decimal import Decimal as D

esc = lambda s: html.escape(str(s), quote=True)

CSS = """
:root{--bg:#060a13;--surface:#0a0f1c;--glass:rgba(20,27,45,.6);--line:rgba(255,255,255,.08);--text:#e6edf7;--muted:#93a1b8;
--green:#00ff9d;--cyan:#00d2ff;--red:#ff5d73;--amber:#ffc857;--mono:'JetBrains Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
--sans:Inter,'SF Pro Display',system-ui,'Segoe UI',Roboto,sans-serif;--ease:cubic-bezier(.4,0,.2,1)}
*{box-sizing:border-box}html{background:var(--bg)}
body{margin:0;color:var(--text);font:16px/1.55 var(--sans);background:radial-gradient(circle at 50% -10%,rgba(0,255,157,.12),transparent 55%),
radial-gradient(circle at 90% 20%,rgba(0,210,255,.09),transparent 50%),var(--bg);min-height:100vh}
a{color:var(--cyan);text-decoration:none}a:hover{text-decoration:underline}
:focus-visible{outline:2px solid var(--cyan);outline-offset:3px;border-radius:6px}
.wrap{max-width:1180px;margin:0 auto;padding:0 24px}
header.top{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:18px 0;flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:10px;font-weight:600;letter-spacing:.18em;font-size:14px;color:var(--text)}
.brand svg{filter:drop-shadow(0 0 8px rgba(0,255,157,.5))}
nav{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
nav a{color:var(--muted);padding:8px 14px;border-radius:99px;font-size:14px}
nav a:hover,nav a[aria-current]{color:var(--text);background:var(--glass);text-decoration:none}
.tick{border-block:1px solid rgba(255,255,255,.05);overflow:hidden;background:rgba(10,15,28,.6)}
.tick .rail{display:flex;gap:44px;width:max-content;padding:11px 0;animation:marq 40s linear infinite;font:12px var(--mono);letter-spacing:.08em;color:var(--muted);text-transform:uppercase}
.tick span::before{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;margin-right:12px;background:var(--green);box-shadow:0 0 8px var(--green)}
.tick span:nth-child(even)::before{background:var(--cyan);box-shadow:0 0 8px var(--cyan)}
@keyframes marq{to{transform:translateX(-50%)}}
@media (prefers-reduced-motion:reduce){.tick .rail{animation:none}.btn,.glass{transition:none!important}}
.badge{display:inline-flex;align-items:center;gap:8px;padding:7px 14px;border:1px solid var(--line);border-radius:99px;background:var(--glass);
font:600 11px var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--green)}
.badge.warn{color:var(--amber)}
h1{font-size:clamp(44px,7vw,92px);line-height:.98;letter-spacing:-.045em;margin:22px 0 18px;font-weight:650}
h1 em{font-style:normal;color:var(--green);text-shadow:0 0 30px rgba(0,255,157,.35)}
h2{font-size:clamp(26px,3.4vw,44px);letter-spacing:-.03em;margin:0 0 6px;font-weight:620}
h3{margin:0 0 10px;font:600 12px var(--mono);letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}
.lead{color:var(--muted);font-size:18px;max-width:58ch}
.hero{display:grid;grid-template-columns:1.1fr .9fr;gap:40px;align-items:center;padding:48px 0 36px}
@media(max-width:900px){.hero{grid-template-columns:1fr}}
.btn{display:inline-flex;align-items:center;gap:12px;height:58px;padding:4px 8px 4px 28px;border-radius:300px;font-weight:550;border:1px solid var(--green);
color:var(--green);background:transparent;transition:transform .3s var(--ease),box-shadow .3s var(--ease);cursor:pointer;font-size:16px;font-family:var(--sans)}
.btn.solid{background:var(--green);color:var(--bg)}.btn:hover{transform:translateY(-3px);box-shadow:0 0 30px rgba(0,255,157,.45);text-decoration:none}
.btn .ar{width:42px;height:42px;border-radius:50%;display:grid;place-items:center;background:var(--bg);color:var(--green)}
.btn.ghost{padding-right:28px}
.cta{display:flex;gap:14px;flex-wrap:wrap;margin-top:28px}
.persp{perspective:1500px}.tilt{transform:rotateX(10deg) rotateY(-5deg) rotateZ(-2deg);transition:transform .5s var(--ease)}.tilt:hover{transform:none}
.glass{background:var(--glass);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);border:1px solid var(--line);border-radius:20px;padding:22px}
.sid{font:11px var(--mono);letter-spacing:.14em;color:var(--cyan);text-transform:uppercase;display:flex;justify-content:space-between;margin-bottom:14px}
.big{font:600 clamp(30px,4vw,48px)/1.05 var(--sans);letter-spacing:-.04em}
.big small{font:12px var(--mono);letter-spacing:.1em;color:var(--muted);display:block;margin-top:8px;text-transform:uppercase}
.bars{display:flex;align-items:flex-end;gap:6px;height:84px;margin-top:16px}
.bars i{flex:1;min-width:6px;border-radius:3px 3px 0 0;background:var(--green);box-shadow:0 0 12px rgba(0,255,157,.25)}.bars i:nth-child(even){background:var(--cyan);box-shadow:0 0 12px rgba(0,210,255,.25)}
.grid{display:grid;grid-template-columns:repeat(12,1fr);gap:16px;margin:16px 0}
.c3{grid-column:span 3}.c4{grid-column:span 4}.c6{grid-column:span 6}.c8{grid-column:span 8}.c12{grid-column:span 12}
@media(max-width:900px){.c3,.c4,.c6,.c8{grid-column:span 12}}
@media(min-width:901px) and (max-width:1100px){.c3{grid-column:span 6}}
section{padding:22px 0}
table{width:100%;border-collapse:collapse;font:13px var(--mono)}
th{font-weight:500;text-align:left;color:var(--muted);letter-spacing:.1em;text-transform:uppercase;font-size:11px;padding:8px 10px;border-bottom:1px solid var(--line)}
td{padding:10px;border-bottom:1px dashed rgba(255,255,255,.06);vertical-align:top}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
tr:hover td{background:rgba(255,255,255,.02)}
.scroll{overflow-x:auto}
.chip{display:inline-block;padding:2px 9px;border-radius:99px;font:600 11px var(--mono);letter-spacing:.08em;text-transform:uppercase;border:1px solid currentColor}
.ok{color:var(--green)}.info{color:var(--cyan)}.bad{color:var(--red)}.warn{color:var(--amber)}.mut{color:var(--muted)}
.kv{display:grid;grid-template-columns:auto 1fr;gap:6px 18px;font:13px var(--mono)}.kv dt{color:var(--muted)}.kv dd{margin:0;text-align:right}
.note{border-left:2px solid var(--amber);padding:10px 14px;background:rgba(255,200,87,.06);border-radius:0 10px 10px 0;color:var(--text);font-size:14px;margin:14px 0}
.note.demo{border-color:var(--cyan);background:rgba(0,210,255,.06)}
form.login{display:grid;gap:14px;max-width:420px}
input[type=password]{height:54px;border-radius:14px;border:1px solid var(--line);background:rgba(6,10,19,.8);color:var(--text);padding:0 16px;font:15px var(--mono)}
footer{padding:36px 0 56px;color:var(--muted);font-size:13px;border-top:1px solid var(--line);margin-top:30px}
.mono{font-family:var(--mono)}.q{color:var(--muted);font-size:13px;margin:4px 0 0}
svg.spark{width:100%;height:90px}
.shell{display:grid;grid-template-columns:272px minmax(0,1fr);min-height:100vh}
.content{min-width:0}
.shell.bare{grid-template-columns:1fr}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:14px 28px;border-bottom:1px solid var(--line);background:rgba(8,12,22,.82);flex-wrap:wrap}
.topbar .brand{gap:12px;letter-spacing:normal;font-size:17px}
.topbar .brand .mark{width:40px;height:40px;border-radius:12px;border:1px solid var(--line);background:var(--glass);display:grid;place-items:center}
.topbar .brand .bt{display:flex;flex-direction:column;line-height:1.15;font-weight:650}
.topbar .brand small{font:600 10px var(--mono);letter-spacing:.22em;color:var(--green);text-transform:uppercase}
.topbar nav{display:flex;gap:6px;flex-wrap:wrap}
.topbar nav a{padding:8px 14px;border-radius:10px;color:var(--muted);font-size:14px}
.topbar nav a:hover{color:var(--text);background:rgba(255,255,255,.05);text-decoration:none}
.side{position:sticky;top:0;height:100vh;overflow-y:auto;padding:18px 14px 14px;border-right:1px solid var(--line);background:rgba(8,12,22,.82);display:flex;flex-direction:column;gap:4px}
.side .brand{display:flex;align-items:center;gap:12px;padding:6px 8px 18px;border-bottom:1px solid var(--line);margin-bottom:10px;letter-spacing:normal;font-size:17px}
.side .brand .mark{width:46px;height:46px;border-radius:14px;border:1px solid var(--line);background:var(--glass);display:grid;place-items:center}
.side .brand .bt{display:flex;flex-direction:column;line-height:1.15;font-weight:650;color:var(--text)}
.side .brand small{font:600 11px var(--mono);letter-spacing:.22em;color:var(--green);text-transform:uppercase;margin-top:3px}
.side nav{display:flex;flex-direction:column;gap:3px;align-items:stretch}
.side .grp{font:600 11px var(--mono);letter-spacing:.14em;color:var(--muted);text-transform:uppercase;padding:14px 12px 6px}
.side nav a{display:flex;align-items:center;gap:13px;padding:11px 12px;border-radius:12px;color:var(--muted);font-size:15px;background:none;border:1px solid transparent}
.side nav a svg{flex:none;color:var(--cyan)}
.side nav a:hover{color:var(--text);background:rgba(255,255,255,.04);text-decoration:none}
.side nav a[aria-current]{color:var(--text);background:rgba(0,255,157,.07);border-color:rgba(0,255,157,.45);box-shadow:0 0 18px rgba(0,255,157,.12)}
.side nav a[aria-current] svg{color:var(--green)}
.side .foot{margin-top:auto;padding-top:14px;border-top:1px solid var(--line)}
@media(max-width:900px){.shell{grid-template-columns:1fr}.side{position:static;height:auto;border-right:0;border-bottom:1px solid var(--line)}
.side nav{flex-direction:row;flex-wrap:wrap}.side .grp{width:100%;padding:8px 6px 2px}.side nav a{padding:8px 12px;font-size:14px}.side .foot{margin-top:6px}}

.seg{display:inline-flex;gap:4px;padding:5px;border:1px solid var(--line);border-radius:99px;background:var(--glass);margin:0 0 18px;flex-wrap:wrap}
.seg a{padding:9px 20px;border-radius:99px;color:var(--muted);font:600 13px var(--mono);letter-spacing:.06em;text-transform:uppercase}
.seg a:hover{color:var(--text);text-decoration:none}.seg a[aria-current]{background:var(--green);color:var(--bg);box-shadow:0 0 18px rgba(0,255,157,.35)}
"""

LOGO = ('<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><path d="M13 3v14M5 13a8 8 0 0016 0" fill="none" stroke="#00ff9d" '
        'stroke-width="2" stroke-linecap="round"/><circle cx="13" cy="4" r="2.4" fill="#00d2ff"/></svg>')
ARROW = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 8h9M8 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>'


def money(v, sign=False):
    try:
        v = D(str(v))
    except Exception:
        return "n/a"
    s = f"{abs(v):,.2f}"
    return ("-" if v < 0 else "+" if sign and v > 0 else "") + "$" + s


def chip(text, cls="info"):
    return f'<span class="chip {cls}">{esc(text)}</span>'


def outcome_chip(o):
    k = o.split(":")[0]
    cls = {"approved": "ok", "would_trade": "ok", "abstain": "mut", "blocked_by_gate": "bad", "risk_rejected": "warn",
           "duplicate_event": "mut", "outside_entry_window": "warn", "budget_exhausted": "bad", "model_unavailable": "bad"}.get(k, "info")
    return chip(k.replace("_", " "), cls)


def sparkline(vals):
    vals = [float(v) for v in vals]
    if len(vals) < 2:
        return '<p class="q">Not enough snapshots yet for a curve.</p>'
    lo, hi = min(vals), max(vals); span = (hi - lo) or 1
    pts = " ".join(f"{i * 600 / (len(vals) - 1):.1f},{80 - (v - lo) / span * 70:.1f}" for i, v in enumerate(vals))
    return (f'<svg class="spark" viewBox="0 0 600 90" preserveAspectRatio="none" role="img" aria-label="Equity curve">'
            f'<polyline points="{pts}" fill="none" stroke="#00ff9d" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>')


def _ic(d):
    return (f'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{d}</svg>')


ICONS = {
    "grid": _ic('<rect x="4" y="4" width="6.5" height="6.5" rx="1.2"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.2"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.2"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.2"/>'),
    "bank": _ic('<path d="M3 9l9-5 9 5M5 9v9M9.5 9v9M14.5 9v9M19 9v9M3 20h18"/>'),
    "home": _ic('<path d="M4 11l8-7 8 7v9H4z"/><path d="M10 20v-6h4v6"/>'),
    "news": _ic('<path d="M5 5h11v14H7a2 2 0 01-2-2zM16 9h3v8a2 2 0 01-2 2"/><path d="M8 9h5M8 12h5M8 15h5"/>'),
    "checks": _ic('<path d="M4 7l2 2 3-3M4 14l2 2 3-3M12 8h8M12 15h8"/>'),
    "shield": _ic('<path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/>'),
    "pulse": _ic('<path d="M3 12h4l2.5-6 4 12 2.5-6H21"/>'),
    "mail": _ic('<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="M4 7l8 6 8-6"/>'),
    "clip": _ic('<rect x="6" y="4.5" width="12" height="16" rx="2"/><path d="M9.5 4.5h5v2h-5zM9 11h6M9 14.5h6"/>'),
    "git": _ic('<circle cx="7" cy="6" r="2"/><circle cx="7" cy="18" r="2"/><circle cx="17" cy="9" r="2"/><path d="M7 8v8M17 11c0 4-6 2-10 5"/>'),
    "key": _ic('<circle cx="8" cy="12" r="3.5"/><path d="M11.5 12H21M17 12v3M20 12v2"/>'),
}
SIDE = (("Dashboards", (("/head", "Investment head", "grid"), ("/owner", "Owner summary", "bank"), ("/family", "Family view", "home"))),
        ("Detail", (("/head#news", "News reviewed", "news"), ("/trades", "Orders and decisions", "checks"), ("/head#risk", "Risk limits", "shield"),
                    ("/head#ops", "Worker activity", "pulse"), ("/head#learning", "Sources and email", "mail"))),
        ("Pilot", (("/assessment", "Scorecard", "clip"),)))
REPO = "https://github.com/tejaswinichigurupati2003-source/anchorline-capital"


def page(title, body, active="", ticker=(), authed=None, side=True):
    def item(h, t, ic):
        cur = " aria-current=page" if h == active else ""
        return f'<a href="{h}"{cur}>{ICONS[ic]}<span>{esc(t)}</span></a>'
    groups = "".join(f'<div class="grp">{esc(g)}</div>' + "".join(item(*i) for i in items) for g, items in SIDE)
    foot = f'<a href="{REPO}" rel="noopener noreferrer" target="_blank">{ICONS["git"]}<span>GitHub repository</span></a>'
    if authed or os.environ.get("DASHBOARD_REQUIRE_LOGIN") == "1":
        foot += (f'<a href="/logout">{ICONS["key"]}<span>Sign out</span></a>' if authed else f'<a href="/login">{ICONS["key"]}<span>Sign in</span></a>')
    rail = "".join(f"<span>{esc(t)}</span>" for t in list(ticker) * 2)
    brand = f'<a class="brand" href="/"><span class="mark">{LOGO}</span><span class="bt">Anchorline<small>Capital</small></span></a>'
    if side:
        nav = f'<aside class="side">{brand}<nav aria-label="Primary">{groups}</nav><nav class="foot" aria-label="Links">{foot}</nav></aside>'
    else:  # landing/login: no sidebar, just a slim top bar
        nav = (f'<header class="topbar">{brand}<nav aria-label="Primary"><a href="/head">Dashboards</a><a href="/assessment">Scorecard</a>'
               f'<a href="/trades">Orders</a><a href="{REPO}" rel="noopener noreferrer" target="_blank">GitHub</a></nav></header>')
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="color-scheme" content="dark"><title>{esc(title)} · Anchorline Capital</title><style>{CSS}</style>'
            f'<body><div class="shell{"" if side else " bare"}">{nav}'
            f'<div class="content"><div class="tick" role="marquee" aria-label="System ticker"><div class="rail">{rail}</div></div>'
            f'<main class="wrap">{body}</main><div class="wrap"><footer>Anchorline Capital pilot · paper account only · no real money · '
            f'not investment advice · built as a learning exercise.</footer></div></div></div></body></html>')
