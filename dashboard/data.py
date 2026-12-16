"""Read-only data access for the dashboard (SELECT-only Postgres role). Any failure degrades to empty data,
never a crash, and never exposes the connection string."""
import json
import os
from datetime import datetime, timezone
from decimal import Decimal as D


def _conn():
    import psycopg
    return psycopg.connect(os.environ["DASHBOARD_DATABASE_URL"], autocommit=True, connect_timeout=8, prepare_threshold=None)


def _q(c, sql, default):
    try:
        return c.execute(sql).fetchall()
    except Exception:
        return default


def load():
    """Return a dict snapshot of everything the views need; 'ok': False if the DB is unreachable."""
    try:
        c = _conn()
    except Exception:
        return {"ok": False}
    kv = dict(_q(c, "SELECT k,v FROM kv WHERE k NOT LIKE 'event:%'", []))
    eq = _q(c, "SELECT at,equity,funding FROM equity ORDER BY id DESC LIMIT 400", [])
    an = _q(c, "SELECT a.at,a.doc_id,a.route,a.analysis,a.gate,a.outcome,d.title,d.url FROM analyses a "
               "LEFT JOIN docs d ON d.doc_id=a.doc_id ORDER BY a.id DESC LIMIT 40", None)
    if an is None:
        an = _q(c, "SELECT at,doc_id,route,analysis,gate,outcome,NULL,NULL FROM analyses ORDER BY id DESC LIMIT 40", [])
    d = dict(
        ok=True, kv=kv, equity=list(reversed(eq)),
        positions=_q(c, "SELECT ticker,signed_value FROM positions ORDER BY ticker", []),
        orders=_q(c, "SELECT client_id,ticker,side,qty,filled_qty,state FROM orders ORDER BY client_id DESC LIMIT 60", []),
        analyses=an,
        counts=dict(_q(c, "SELECT split_part(outcome,':',1),COUNT(*) FROM analyses GROUP BY 1", [])),
        n_docs=(_q(c, "SELECT COUNT(*) FROM seen_docs", [(0,)]) or [(0,)])[0][0],
        usage=_q(c, "SELECT substr(at,1,10),SUM(cost::numeric),COUNT(*) FROM usage GROUP BY 1 ORDER BY 1 DESC LIMIT 10", []),
        closed=(_q(c, "SELECT COUNT(*) FROM closes WHERE status='closed'", [(0,)]) or [(0,)])[0][0],
        policy=_q(c, "SELECT version,source,effective_at,settings FROM policy_versions ORDER BY id DESC LIMIT 8", []),
        mail=_q(c, "SELECT outcome,COUNT(*) FROM mail_log GROUP BY 1", []),
        sources=_q(c, "SELECT source,wins,losses,pnl FROM source_scores ORDER BY (wins+losses) DESC LIMIT 12", []),
        links=_q(c, "SELECT ok,COUNT(*) FROM link_checks GROUP BY 1", []),
        n_fetched=(_q(c, "SELECT COUNT(*) FROM fetched_ids", [(0,)]) or [(0,)])[0][0],
        ticks=_q(c, "SELECT at,ok,detail FROM tick_log ORDER BY id DESC LIMIT 200", []),
        deadlines=_q(c, "SELECT ticker,deadline_utc FROM deadlines", []),
        entries=(_q(c, "SELECT COUNT(*) FROM orders WHERE reservation_id IS NOT NULL AND filled_qty>0", [(0,)]) or [(0,)])[0][0],
        link_ok=dict(_q(c, "SELECT doc_id,ok FROM link_checks", [])),
        why=_q(c, "SELECT outcome,gate FROM analyses ORDER BY id DESC LIMIT 500", []),
        per_day=dict(_q(c, "SELECT substr(at,1,10),COUNT(*) FROM analyses GROUP BY 1", [])),
        n_fills=(_q(c, "SELECT COUNT(*) FROM fills", [(0,)]) or [(0,)])[0][0],
        reports=_q(c, "SELECT period,status,attempts FROM reports ORDER BY period DESC LIMIT 10", []),
    )
    c.close()
    return d


def age(iso):
    try:
        t = datetime.fromisoformat(iso).replace(tzinfo=timezone.utc)
    except Exception:
        return None
    return int((datetime.now(timezone.utc) - t).total_seconds())


def human_age(sec):
    if sec is None:
        return "never"
    return f"{sec}s ago" if sec < 90 else f"{sec // 60}m ago" if sec < 7200 else f"{sec // 3600}h ago"


def parse(s, default):
    try:
        return json.loads(s)
    except Exception:
        return default


def latest_equity(d):
    return D(d["equity"][-1][1]) if d.get("equity") else None
