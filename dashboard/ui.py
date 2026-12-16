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


def page(title, body, active="", ticker=(), authed=None):
    nav = [("/", "Status"), ("/assessment", "Assessment"), ("/trades", "Trades"), ("/head", "Dashboard")]
    if active in ("/owner", "/family"):
        active = "/head"
    links = "".join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{esc(t)}</a>' for h, t in nav)
    if authed or os.environ.get("DASHBOARD_REQUIRE_LOGIN") == "1":
        links += ('<a href="/logout">Sign out</a>' if authed else '<a href="/login">Sign in</a>')
    rail = "".join(f"<span>{esc(t)}</span>" for t in list(ticker) * 2)
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="color-scheme" content="dark"><title>{esc(title)} · Anchorline Capital</title><style>{CSS}</style>'
            f'<body><div class="wrap"><header class="top"><a class="brand" href="/">{LOGO}ANCHORLINE</a><nav aria-label="Primary">{links}</nav></header></div>'
            f'<div class="tick" role="marquee" aria-label="System ticker"><div class="rail">{rail}</div></div>'
            f'<main class="wrap">{body}</main><div class="wrap"><footer>Anchorline Capital pilot · paper account only · no real money · '
            f'not investment advice · built as a learning exercise.</footer></div></body></html>')
