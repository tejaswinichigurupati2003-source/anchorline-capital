"""One tiny seam over SQLite (offline replay/tests) and Postgres (Neon, deployment).
Code uses '?' placeholders, explicit BEGIN IMMEDIATE/COMMIT/ROLLBACK and RETURNING id.
Postgres: autocommit connection; BEGIN IMMEDIATE = BEGIN + global advisory lock, so
concurrent reservation/reconcile transactions serialize like SQLite's write lock."""
import sqlite3


class _PG:
    def __init__(self, conn):
        self.conn = conn

    def execute(self, sql, params=()):
        if sql == "BEGIN IMMEDIATE":
            self.conn.execute("BEGIN")
            return self.conn.execute("SELECT pg_advisory_xact_lock(7001)")
        return self.conn.execute(sql.replace("?", "%s"), params)

    def executescript(self, script):
        self.conn.execute(script.replace("INTEGER PRIMARY KEY", "SERIAL PRIMARY KEY"))


def connect(target, schema=None):
    """target: sqlite path, or a postgres URL. schema: optional PG schema (tests)."""
    if str(target).startswith("postgres"):
        import psycopg
        # Neon's pooled endpoint (transaction pooling) can't hold session state; use the direct host.
        url = str(target).replace("-pooler", "")
        c = psycopg.connect(url, autocommit=True, connect_timeout=20)
        if schema:
            c.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
            c.execute(f'SET search_path TO "{schema}"')
        return _PG(c)
    return sqlite3.connect(target, timeout=30, isolation_level=None)
