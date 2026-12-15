"""Public status page. Static and honest: no secrets, no account data, no DB access.
Shows build state only; it is NOT the dashboard and proves nothing about trading."""
from http.server import BaseHTTPRequestHandler

ROWS = [
    ("Paper-only config guard", "built, unit-tested"),
    ("Risk engine + ledger (SQLite)", "built, unit-tested; Postgres port pending"),
    ("Order lifecycle + exits + NYSE calendar", "built, tested on a simulated broker only"),
    ("Alpaca paper adapter", "read-only account/calendar checks done; no orders placed"),
    ("News/evidence + model analysis", "not built"),
    ("Daily email reports / policy email", "not built; sending disabled"),
    ("Role dashboards", "not built"),
    ("Shorts", "disabled"),
]
HTML = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
        "<title>Anchorline Capital: build status</title>"
        "<body style='font:16px system-ui;max-width:42rem;margin:2rem auto;padding:0 1rem'>"
        "<h1>Anchorline Capital</h1><p><b>Paper-only pilot. Incomplete: not production-ready.</b> "
        "No trades have been placed. This page is a build-status notice, not the dashboard.</p><table>"
        + "".join(f"<tr><td style='padding:.2rem 1rem .2rem 0'>{a}</td><td>{b}</td></tr>" for a, b in ROWS)
        + "</table></body>")


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = HTML.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
