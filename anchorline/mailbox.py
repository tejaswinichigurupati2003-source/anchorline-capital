"""Mailbox transport (Gmail over IMAP/SMTP with an app password). READ-ONLY fetch of the authorized sender's
policy mail; SMTP is used only by report.deliver, which refuses unless EMAIL_SEND_ENABLED. No credentials are
logged; the connection is TLS-only."""
import email
import imaplib
import smtplib
from email import policy as emailpolicy

IMAP_HOST, SMTP_HOST = "imap.gmail.com", "smtp.gmail.com"


def _pw(password):
    return "".join(password.split())          # Google shows app passwords as 4 groups separated by spaces


def fetch_from(user, password, sender, limit=20):
    """Return parsed messages from `sender` in the last days; marks nothing read or deleted (BODY.PEEK)."""
    m = imaplib.IMAP4_SSL(IMAP_HOST)
    try:
        m.login(user, _pw(password))
        m.select("INBOX", readonly=True)
        typ, ids = m.search(None, "FROM", f'"{sender}"', "SINCE", _since())
        out = []
        for i in (ids[0].split() if typ == "OK" else [])[-limit:]:
            typ, d = m.fetch(i, "(BODY.PEEK[])")
            if typ == "OK" and d and isinstance(d[0], tuple):
                out.append(email.message_from_bytes(d[0][1], policy=emailpolicy.default))
        return out
    finally:
        try:
            m.logout()
        except Exception:
            pass


def _since():
    from datetime import date, timedelta
    return (date.today() - timedelta(days=3)).strftime("%d-%b-%Y")


def smtp_factory(user, password):
    def make():
        s = smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=20)
        s.login(user, _pw(password))
        return s
    return make
