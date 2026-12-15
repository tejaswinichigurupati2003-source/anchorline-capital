"""Verify a news link actually opens before a trade may rest on it (an unopenable link scores zero).
The URL comes from untrusted news data, so: http(s) only, public addresses only (no SSRF), redirects capped,
short timeouts, nothing from the page is used beyond the status code."""
import ipaddress
import socket
import urllib.error
import urllib.request
from urllib.parse import urlsplit

SCHEMA = "CREATE TABLE IF NOT EXISTS link_checks(doc_id TEXT PRIMARY KEY, ok INTEGER NOT NULL, detail TEXT NOT NULL, checked_at TEXT NOT NULL);"


class _NoPrivateRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 4

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _public(url):
    u = urlsplit(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("not an http(s) URL")
    for info in socket.getaddrinfo(u.hostname, None):
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise ValueError("non-public address")


def check(url: str, timeout=8):
    """Returns (ok, detail). Never raises."""
    try:
        _public(url)
        op = urllib.request.build_opener(_NoPrivateRedirect)
        for method in ("HEAD", "GET"):                      # some publishers reject HEAD
            req = urllib.request.Request(url, method=method, headers={"User-Agent": "Mozilla/5.0 (link check)"})
            try:
                with op.open(req, timeout=timeout) as r:
                    return (200 <= r.status < 400), f"HTTP {r.status}"
            except urllib.error.HTTPError as e:
                if method == "HEAD" and e.code in (400, 403, 405, 501):
                    continue
                return False, f"HTTP {e.code}"
        return False, "no response"
    except Exception as e:                                  # DNS, TLS, timeout, blocked address, bad URL
        return False, type(e).__name__ + (": " + str(e)[:60] if isinstance(e, ValueError) else "")


def verify_and_record(c, doc_id, url, now, checker=check):
    r = c.execute("SELECT ok,detail FROM link_checks WHERE doc_id=?", (doc_id,)).fetchone()
    if r:
        return bool(r[0]), r[1]
    ok, detail = checker(url or "")
    c.execute("INSERT INTO link_checks VALUES(?,?,?,?) ON CONFLICT DO NOTHING", (doc_id, int(ok), detail, now.isoformat()))
    return ok, detail
