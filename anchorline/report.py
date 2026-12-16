"""Pre-open report built from the ledger only, plus guarded delivery. Previews are always available;
actual sending needs EMAIL_SEND_ENABLED=true AND a configured recipient/SMTP. One report per period key
(unique), bounded retries, visible state. Nothing here is ever sent while sending is disabled."""
import json
import smtplib
from datetime import datetime
from email.message import EmailMessage

SCHEMA = """CREATE TABLE IF NOT EXISTS reports(period TEXT PRIMARY KEY, body TEXT NOT NULL, status TEXT NOT NULL,
  attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL, error TEXT);"""
MAX_ATTEMPTS = 3


def init(c):
    c.executescript(SCHEMA)


def build(c, period: str, now: datetime, simulated=False) -> str:
    q = lambda sql: c.execute(sql).fetchall()
    an = q("SELECT outcome,COUNT(*) FROM analyses GROUP BY outcome")
    n_an = sum(r[1] for r in an)
    trades = q("SELECT o.side,o.ticker,o.qty,o.filled_qty,o.state FROM orders o ORDER BY o.client_id")
    pos = q("SELECT ticker,signed_value FROM positions")
    spend = sum(float(r[0]) for r in q("SELECT cost FROM usage"))
    lines = [f"Anchorline pre-open report for {period}" + ("  [SIMULATED DATA - not assessed activity]" if simulated else ""),
             f"Generated {now.isoformat()} UTC. Paper account only.", ""]
    if trades:
        lines += ["Orders:"] + [f"  {s} {t} x{qty} filled {fq} ({st})" for s, t, qty, fq, st in trades]
    else:
        why = ", ".join(f"{k}: {v}" for k, v in an) or "no qualifying news was analyzed"
        lines += [f"No trades. {n_an} item(s) analyzed; outcomes: {why}. A trade without a verified, supported reason is worse than no trade."]
    lines += ["", "Open positions (cost basis): " + (", ".join(f"{t} {v}" for t, v in pos) or "none"),
              f"Model spend to date (estimate): ${spend:.4f}"]
    seen = q("SELECT a.doc_id,a.outcome,a.analysis,d.title,d.url FROM analyses a LEFT JOIN docs d ON d.doc_id=a.doc_id ORDER BY a.id DESC LIMIT 6")
    if seen:
        lines += ["", "Reviewed news and why (most recent):"]
        for doc, out, an, title, url in seen:
            try:
                a = json.loads(an)
            except ValueError:
                a = {}
            why = (a.get("thesis") or a.get("abstention_reason") or "no reason recorded").strip().replace("\n", " ")[:200]
            lines.append(f"  - {a.get('ticker') or '?'} [{out}] {why}" + (f" | {url}" if url and str(url).startswith("http") else ""))
    rows = q("SELECT a.doc_id,a.outcome,a.analysis FROM analyses a WHERE a.outcome IN ('approved','would_trade') ORDER BY a.id DESC")
    if rows:
        lines += ["", "Decision basis (news doc ids): " + ", ".join(f"{d}:{o}" for d, o, _ in rows)]
    return "\n".join(lines)


def save(c, period, body, now):
    c.execute("INSERT INTO reports(period,body,status,created_at) VALUES(?,?,'preview',?) ON CONFLICT DO NOTHING",
              (period, body, now.isoformat()))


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
    m = EmailMessage(); m["Subject"] = f"Anchorline report {period}"; m["From"] = sender; m["To"] = recipient; m.set_content(body)
    try:
        with smtp_factory() as s:
            s.send_message(m)
        c.execute("UPDATE reports SET status='sent',error=NULL WHERE period=?", (period,))
    except (smtplib.SMTPException, OSError) as e:
        c.execute("UPDATE reports SET status='retry',error=? WHERE period=?", (type(e).__name__, period))
    return c.execute("SELECT status FROM reports WHERE period=?", (period,)).fetchone()[0]
