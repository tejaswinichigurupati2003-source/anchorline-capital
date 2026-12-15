"""Broker vs ledger reconciliation. Any mismatch (or open broker orders the ledger
doesn't know) sets kv recon_block=1, which makes risk.reserve reject new risk (X12)."""
import json
from datetime import datetime
from decimal import Decimal as D
from . import execution as ex, risk
from .alpaca import signed_qty, funding_from


def reconcile(c, broker_positions, broker_open_orders=()):
    ledger = {t: ex.held_qty(c, t) for (t,) in c.execute("SELECT DISTINCT ticker FROM orders").fetchall()}
    broker = {p["symbol"]: signed_qty(p) for p in broker_positions}
    issues = [f"{t}: ledger {ledger.get(t, 0)} vs broker {broker.get(t, 0)}"
              for t in sorted(set(ledger) | set(broker)) if ledger.get(t, 0) != broker.get(t, 0)]
    known = {r[0] for r in c.execute("SELECT client_id FROM orders").fetchall()}
    issues += [f"unknown open broker order {o.get('client_order_id')}" for o in broker_open_orders
               if o.get("client_order_id") not in known]
    c.execute("INSERT INTO kv VALUES('recon_block',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", ("1" if issues else "0",))
    c.execute("INSERT INTO kv VALUES('recon_issues',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (json.dumps(issues),))
    return issues


def snapshot(c, acct: dict, now: datetime):
    risk.record_equity(c, now, D(acct["equity"]), funding_from(acct))
