"""Authenticated, typed, versioned policy changes by email. Email text is untrusted: only a strict set of
fields can change, every value is bounded by the ACCEPTED limits (an email can tighten, never loosen past them),
the whole message is rejected if anything is invalid, and no model is in this path.
Fixed rules (paper-only, 10% ceiling, 3-day hold, short gate) are not fields, so they cannot be addressed."""
import email.utils
import hashlib
import json
import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D, InvalidOperation

from .risk import Policy

SCHEMA = """CREATE TABLE IF NOT EXISTS policy_versions(id INTEGER PRIMARY KEY, version TEXT UNIQUE NOT NULL, settings TEXT NOT NULL,
  source TEXT NOT NULL, msg_fp TEXT UNIQUE, msg_date TEXT, received_at TEXT NOT NULL, effective_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS mail_log(fp TEXT PRIMARY KEY, received_at TEXT NOT NULL, outcome TEXT NOT NULL, reason TEXT);"""
BASE = {"max_position_pct": "7.5", "max_gross_pct": "80", "risk_per_trade_pct": "0.25", "stop_pct": "4", "paused": False, "excluded": []}
BOUNDS = {"max_position_pct": (D("0.5"), D("7.5")), "max_gross_pct": (D("10"), D("80")),
          "risk_per_trade_pct": (D("0.05"), D("0.25")), "stop_pct": (D("1"), D("8"))}
ALIASES = {"max_position_pct": ("max position", "position cap", "single stock cap", "single stock limit", "max position size", "max_position_pct"),
           "max_gross_pct": ("gross exposure", "max gross", "gross cap", "max_gross_pct"),
           "risk_per_trade_pct": ("risk per trade", "planned risk", "risk_per_trade_pct"),
           "stop_pct": ("stop loss", "stop", "stop_pct")}
TICKER = re.compile(r"^[A-Z]{1,5}$")


class Reject(Exception):
    pass


def init(c):
    c.executescript(SCHEMA)
    if not c.execute("SELECT 1 FROM policy_versions").fetchone():
        now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
        c.execute("INSERT INTO policy_versions(version,settings,source,received_at,effective_at) VALUES('v1',?,'default',?,?) ON CONFLICT DO NOTHING",
                  (json.dumps(BASE), now, now))


def current(c):
    r = c.execute("SELECT version,settings FROM policy_versions ORDER BY id DESC LIMIT 1").fetchone()
    return r[0], json.loads(r[1])


def active_policy(c) -> Policy:
    v, s = current(c)
    return replace(Policy(), version=v, long_cap=D(s["max_position_pct"]) / 100, gross_cap=D(s["max_gross_pct"]) / 100,
                   risk_per_trade=D(s["risk_per_trade_pct"]) / 100, stop_pct=D(s["stop_pct"]) / 100, paused=bool(s["paused"]),
                   excluded=frozenset(s["excluded"]))


def parse_body(text: str) -> dict:
    """Strict directive grammar. Prose is ignored; a directive-looking line with an unknown field rejects."""
    ch, seen = {}, set()

    def put(k, v):
        if k in seen:
            raise Reject(f"field given twice: {k}")
        seen.add(k); ch[k] = v
    for raw in text.splitlines():
        line = raw.strip().lstrip("-*• ").strip()
        low = re.sub(r"\s+", " ", line.lower().rstrip("."))
        if not line:
            continue
        if re.fullmatch(r"(pause|halt)( new)?( entries| trading)?", low):
            put("paused", True); continue
        if re.fullmatch(r"(resume|unpause)( new)?( entries| trading)?", low):
            put("paused", False); continue
        m = re.fullmatch(r"(exclude|avoid|block|include|allow)\s+(.+)", line, re.I)
        if m and re.search(r"[A-Z]{1,5}", m.group(2)) and all(TICKER.match(t) for t in re.split(r"[,\s]+", m.group(2).strip()) if t):
            put("exclude_add" if m.group(1).lower() in ("exclude", "avoid", "block") else "exclude_remove",
                [t for t in re.split(r"[,\s]+", m.group(2).strip()) if t]); continue
        m = re.fullmatch(r"(?:set\s+)?([a-z_ ]+?)\s*(?:=|:|\bto\b)\s*([0-9.]+)\s*%?", low)
        if m:
            name = m.group(1).strip()
            field = next((f for f, al in ALIASES.items() if name in al), None)
            if not field:
                raise Reject(f"unknown field: {name}")
            try:
                put(field, D(m.group(2)))
            except InvalidOperation:
                raise Reject(f"bad number for {name}")
            continue
        if re.search(r"[:=]", line) and len(line) < 80:
            raise Reject(f"unrecognized directive: {line[:40]}")
    if not ch:
        raise Reject("no recognized directive")
    return ch


def apply_changes(settings: dict, ch: dict) -> dict:
    s = json.loads(json.dumps(settings))
    for k, v in ch.items():
        if k in BOUNDS:
            lo, hi = BOUNDS[k]
            if not lo <= v <= hi:
                raise Reject(f"{k}={v} outside permitted range {lo}-{hi}")
            s[k] = str(v)
        elif k == "paused":
            s["paused"] = v
        elif k == "exclude_add":
            s["excluded"] = sorted(set(s["excluded"]) | set(v))
        elif k == "exclude_remove":
            s["excluded"] = sorted(set(s["excluded"]) - set(v))
    return s


def authenticated(msg, domain: str) -> bool:
    """Provider-supported evidence only: the FIRST Authentication-Results header (added by the receiving Gmail
    server on top) must come from mx.google.com and show dmarc=pass or an aligned dkim=pass for `domain`."""
    ar = msg.get_all("Authentication-Results") or []
    if not ar:
        return False
    h = re.sub(r"\s+", " ", ar[0]).lower()
    if not h.startswith("mx.google.com"):
        return False
    d = domain.lower()
    dmarc = re.search(r"dmarc=pass[^;]*header\.from=" + re.escape(d), h) is not None
    dkim = re.search(r"dkim=pass[^;]*header\.(?:i=@|d=)(?:[a-z0-9.-]*\.)?" + re.escape(d) + r"\b", h) is not None
    return dmarc or dkim


def body_text(msg) -> str:
    if msg.is_multipart():
        raise Reject("multipart message (plain text only)")
    if msg.get_content_type() != "text/plain":
        raise Reject("not plain text")
    p = msg.get_payload(decode=True) or b""
    return p.decode(msg.get_content_charset() or "utf-8", "replace")[:8000]


def process(c, msg, sender: str, now: datetime, max_age=timedelta(hours=36)) -> str:
    """Returns 'applied vN' | 'rejected: reason' | 'duplicate' | 'ignored: reason'. Everything is audited in mail_log."""
    def one(h):
        v = msg.get_all(h) or []
        return v[0] if len(v) == 1 else None
    frm, mid, date_h, subj = one("From"), one("Message-ID"), one("Date"), one("Subject") or ""
    addr = email.utils.parseaddr(frm or "")[1].lower()
    if addr != sender.lower():
        return "ignored: sender mismatch"                      # not logged: unrelated mail is not our business
    fp = hashlib.sha256(f"{sender.lower()}|{mid}".encode()).hexdigest()
    if c.execute("SELECT 1 FROM mail_log WHERE fp=?", (fp,)).fetchone():
        return "duplicate"

    def done(outcome, reason=""):
        c.execute("INSERT INTO mail_log VALUES(?,?,?,?) ON CONFLICT DO NOTHING", (fp, now.isoformat(), outcome, reason[:200]))
        return outcome if not reason else f"{outcome}: {reason}"
    try:
        if not mid or not date_h or any(msg.get(h) for h in ("Resent-From", "List-Id")):
            raise Reject("missing/duplicate headers or forwarded/list mail")
        if re.match(r"\s*(re|fw|fwd):", subj, re.I):
            raise Reject("reply or forward")
        if not authenticated(msg, sender.split("@", 1)[1]):
            raise Reject("sender authentication not verified")  # P01: visible From alone is never enough
        sent = email.utils.parsedate_to_datetime(date_h).astimezone(timezone.utc).replace(tzinfo=None)
        if now - sent > max_age or sent - now > timedelta(minutes=10):
            raise Reject("message date outside the accepted window")
        last = c.execute("SELECT MAX(msg_date) FROM policy_versions WHERE source='email'").fetchone()[0]
        if last and sent.isoformat() <= last:
            raise Reject("older than the latest applied instruction (resend if intended)")
        text = body_text(msg)
        if re.search(r"(?m)^>|-----Original Message|Forwarded message", text):
            raise Reject("quoted or forwarded text")
        ch = parse_body(text)
        ver, cur = current(c)
        new = apply_changes(cur, ch)
        n = c.execute("SELECT COUNT(*) FROM policy_versions").fetchone()[0] + 1
        c.execute("INSERT INTO policy_versions(version,settings,source,msg_fp,msg_date,received_at,effective_at) VALUES(?,?,?,?,?,?,?)",
                  (f"v{n}", json.dumps(new), "email", fp, sent.isoformat(), now.isoformat(), now.isoformat()))
        return done("applied", f"v{n}")
    except Reject as e:
        return done("rejected", str(e))
