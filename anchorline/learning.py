"""Source-reliability learning. After a round trip closes flat, its realized P&L is credited to the news
source(s) that led to the entry. Score = (wins+1)/(wins+losses+2) (Laplace, so new sources start neutral);
a source with >= MIN_N closed trades and score < BLOCK_BELOW stops qualifying for new entries. Deterministic,
no model. Fixed-precision money. Honest limit: with few trades the score is noise, which is why MIN_N exists."""
from decimal import Decimal as D
from urllib.parse import urlsplit

SCHEMA = """CREATE TABLE IF NOT EXISTS source_scores(source TEXT PRIMARY KEY, wins INTEGER NOT NULL DEFAULT 0,
  losses INTEGER NOT NULL DEFAULT 0, pnl TEXT NOT NULL DEFAULT '0');
CREATE TABLE IF NOT EXISTS learned(client_id TEXT PRIMARY KEY);"""
MIN_N, BLOCK_BELOW = 3, D("0.35")


def source_of(url: str) -> str:
    h = (urlsplit(url or "").hostname or "unknown").lower()
    return h[4:] if h.startswith("www.") else h


def score(wins, losses) -> D:
    return D(wins + 1) / D(wins + losses + 2)


def blocked(c, source) -> bool:
    r = c.execute("SELECT wins,losses FROM source_scores WHERE source=?", (source,)).fetchone()
    return bool(r) and r[0] + r[1] >= MIN_N and score(r[0], r[1]) < BLOCK_BELOW


def _entry_source(c, client_id):
    r = c.execute("SELECT d.idem_key FROM orders o JOIN reservations r ON r.id=o.reservation_id JOIN decisions d ON d.id=r.decision_id "
                  "WHERE o.client_id=?", (client_id,)).fetchone()
    if not r:
        return "unknown"
    u = c.execute("SELECT url FROM docs WHERE doc_id=?", (r[0].split(":")[0],)).fetchone()
    return source_of(u[0] if u else "")


def update(c) -> list:
    """Credit every newly completed long round trip. Returns [(ticker, pnl, sources)]. Idempotent via `learned`."""
    out, held = [], {t for (t,) in c.execute("SELECT ticker FROM positions")}
    for (t,) in c.execute("SELECT DISTINCT ticker FROM orders WHERE filled_qty>0").fetchall():
        if t in held:
            continue                                         # still open: not a completed trade
        rows = c.execute("SELECT o.client_id,o.side,o.reservation_id,f.qty,f.price FROM orders o JOIN fills f ON f.client_id=o.client_id "
                         "WHERE o.ticker=? AND o.client_id NOT IN (SELECT client_id FROM learned)", (t,)).fetchall()
        buys = [(cid, D(q) * D(p)) for cid, s, rid, q, p in rows if s == "buy" and rid is not None]
        sells = sum(D(q) * D(p) for _, s, _, q, p in rows if s == "sell")
        if not buys or not sells:
            continue
        cost = sum(v for _, v in buys); pnl = sells - cost
        for cid in {r[0] for r in rows}:
            c.execute("INSERT INTO learned VALUES(?) ON CONFLICT DO NOTHING", (cid,))
        if pnl == 0:
            continue
        srcs = []
        for cid, v in buys:                                  # split pro rata by cost if several sources led in
            s_ = _entry_source(c, cid); share = pnl * v / cost; srcs.append(s_)
            c.execute("INSERT INTO source_scores(source) VALUES(?) ON CONFLICT DO NOTHING", (s_,))
            w, l, cur = c.execute("SELECT wins,losses,pnl FROM source_scores WHERE source=?", (s_,)).fetchone()
            c.execute("UPDATE source_scores SET wins=?,losses=?,pnl=? WHERE source=?",
                      (w + (pnl > 0), l + (pnl < 0), str(D(cur) + share), s_))
        out.append((t, pnl, srcs))
    return out
