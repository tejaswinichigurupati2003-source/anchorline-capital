import json, os, tempfile, unittest
from datetime import date, datetime, timedelta
from decimal import Decimal as D
from anchorline import config, execution as ex, models, pipeline as pl, risk, worker

NOW = datetime(2026, 12, 16, 16, 0)
A = {"ticker": "AAPL", "event_type": "guidance", "direction": "long", "materiality": "high", "horizon_days": 3, "thesis": "t",
     "evidence": [{"quote": "raised its full-year revenue guidance to $500 billion"}], "numeric_facts": [{"name": "g", "value": "500"}],
     "invalidation": "x", "missing_facts": "", "abstention_reason": ""}
NEWS = [{"id": "n1", "headline": "Apple raises guidance", "summary": "Apple raised its full-year revenue guidance to $500 billion.",
         "content": "", "created_at": (NOW - timedelta(minutes=30)).isoformat() + "Z", "symbols": ["AAPL"], "url": ""}]


class FakeClient:
    def __init__(self, sim): self.sim, self.mismatch = sim, False
    def account(self): return {"equity": "100000", "cash": "100000", "buying_power": "100000"}
    def open_orders(self): return []
    def quote(self, s): return {"quote": {"bp": 99.9, "ap": 100.0}}
    def _get(self, p, b=None): return {"bars": [{"v": 2_000_000}]}
    def positions(self):
        q = sum(f["qty"] for o in self.sim.orders.values() for f in o["fills"] if o["side"] == "buy") - \
            sum(f["qty"] for o in self.sim.orders.values() for f in o["fills"] if o["side"] == "sell")
        if self.mismatch: q += 3
        return [{"symbol": "AAPL", "qty": str(q), "side": "long", "unrealized_plpc": "0", "market_value": str(q * 100)}] if q else []


class SimBroker2(ex.SimBroker):
    def submit(self, cid, t, side, qty):
        super().submit(cid, t, side, qty); self.orders[cid]["side"] = side


def rig(submit=True):
    c = risk.connect(os.path.join(tempfile.mkdtemp(), "t.db")); ex.init(c); pl.init(c)
    models.CALLERS["fake"] = lambda m, p: (json.dumps(A), 10, 10, D("0.001"), "estimate")
    sim = SimBroker2()
    cfg = config.Config("paper" if submit else "shadow", submit, False, False, "https://paper-api.alpaca.markets", D(5))
    return c, cfg, FakeClient(sim), sim


def tick(c, cfg, cl, sim, now, news=NEWS):
    return worker.tick(c, cfg, cl, sim, now, routes=[("fake", "m")], news=news, pilot_end=date(2026, 12, 18), link_check=lambda u: (True, "HTTP 200"))


def fill_all(sim):
    for cid, o in sim.orders.items():
        if not o["fills"]: sim.fill(cid, "f-" + cid, o["qty"], D("100"))


class Worker(unittest.TestCase):
    def test_entry_fill_then_deadline_exit(self):
        c, cfg, cl, sim = rig()
        tick(c, cfg, cl, sim, NOW)
        self.assertEqual(len(sim.orders), 1)                      # one entry order sent
        fill_all(sim); log = tick(c, cfg, cl, sim, NOW + timedelta(minutes=5), news=[])
        self.assertIn("recon_issues=0", log)
        self.assertEqual(ex.held_qty(c, "AAPL"), 60)
        tick(c, cfg, cl, sim, datetime(2026, 12, 18, 20, 40), news=[])      # inside lead of Dec 18 close
        sells = [o for o in sim.orders.values() if o["side"] == "sell"]
        self.assertEqual((len(sells), sells[0]["qty"]), (1, 60))
        fill_all(sim); tick(c, cfg, cl, sim, datetime(2026, 12, 18, 20, 45), news=[])
        self.assertEqual(ex.held_qty(c, "AAPL"), 0)

    def test_repeat_ticks_do_not_duplicate_entry(self):
        c, cfg, cl, sim = rig()
        for i in range(3): tick(c, cfg, cl, sim, NOW + timedelta(minutes=i))
        self.assertEqual(len(sim.orders), 1)

    def test_shadow_mode_places_nothing(self):
        c, cfg, cl, sim = rig(submit=False)
        tick(c, cfg, cl, sim, NOW)
        self.assertEqual(sim.orders, {})
        self.assertEqual(c.execute("SELECT COUNT(*) FROM reservations WHERE status='active'").fetchone()[0], 0)

    def test_X12_mismatch_blocks_entries_but_exits_run(self):
        c, cfg, cl, sim = rig()
        tick(c, cfg, cl, sim, NOW); fill_all(sim)
        cl.mismatch = True
        log = tick(c, cfg, cl, sim, datetime(2026, 12, 18, 20, 40), news=NEWS)
        self.assertIn("entries_blocked", log)
        self.assertEqual(len([o for o in sim.orders.values() if o["side"] == "sell"]), 1)   # exit still sent

    def test_daily_loss_trigger_blocks_entries(self):
        c, cfg, cl, sim = rig()
        tick(c, cfg, cl, sim, NOW)
        cl.account = lambda: {"equity": "98900", "cash": "98900", "buying_power": "98900"}      # below 99% of 100000
        log = tick(c, cfg, cl, sim, NOW + timedelta(minutes=5))
        self.assertIn("entries_blocked", log)


if __name__ == "__main__":
    unittest.main()
