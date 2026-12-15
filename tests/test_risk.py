import os, tempfile, threading, unittest
from datetime import datetime, timedelta
from decimal import Decimal as D
from dataclasses import replace
from anchorline import config, risk

NOW = datetime(2026, 12, 16, 15, 0)
P = risk.Policy()


def mk(equity="100000", funding="100000"):
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    c = risk.connect(path)
    risk.record_equity(c, NOW, D(equity), D(funding))
    risk.start_session(c, D(equity))
    return path, c


def prop(key="k1", t="AAA", d="long", entry="100", stop="95", liq=10**6):
    return risk.Proposal(key, t, d, D(entry), D(stop), D("0.10"), liq)


class Risk(unittest.TestCase):
    def test_R01_long_cap_counts_existing(self):
        _, c = mk(); risk.set_position(c, "AAA", D(5000))
        r = risk.reserve(c, prop(stop="99"), P, NOW)          # tight stop so cap binds
        self.assertEqual(r["qty"], 25)                        # (7500-5000)/100

    def test_R03_planned_risk_binds_without_moving_stop(self):
        _, c = mk(); r = risk.reserve(c, prop(entry="100", stop="95"), P, NOW)
        self.assertEqual(r["qty"], 49)                        # 250/(5+0.10)=49.02

    def test_R02_short_and_shorts_gated(self):
        _, c = mk()
        self.assertFalse(risk.reserve(c, prop("s0", d="short", stop="105"), P, NOW)["approved"])  # S06
        ps = replace(P, shorts_enabled=True)
        r = risk.reserve(c, prop("s1", d="short", stop="101"), ps, NOW)
        self.assertEqual(r["qty"], 30)                        # 3% cap = $3000

    def test_R02_gross_cap_binds(self):
        _, c = mk()
        for i, t in enumerate("ABCDEFGHIJK"): risk.set_position(c, t, D(7000))  # 77k gross
        r = risk.reserve(c, prop(t="Z", stop="99.5"), P, NOW)
        self.assertEqual(r["qty"], 30)                        # (80000-77000)/100

    def test_R04_concurrent_requests_cannot_oversubscribe(self):
        path, _ = mk(funding="10000")                         # only $10k fundable
        out = []
        def go(i):
            c = risk.connect(path); out.append(risk.reserve(c, prop(f"c{i}", t=f"T{i}", stop="99"), P, NOW))
        ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]
        [t.start() for t in ts]; [t.join() for t in ts]
        total = sum(r["qty"] for r in out) * 100
        self.assertLessEqual(total, 10000)

    def test_R05_replay_is_one_effect(self):
        _, c = mk(); a = risk.reserve(c, prop(), P, NOW); b = risk.reserve(c, prop(), P, NOW)
        self.assertTrue(b["replay"]); self.assertEqual(a["id"], b["id"])
        self.assertEqual(c.execute("SELECT COUNT(*) FROM reservations").fetchone()[0], 1)

    def test_R06_daily_trigger_exact_and_cancels_pending(self):
        _, c = mk(); risk.reserve(c, prop(), P, NOW)
        risk.update_triggers(c, D("99001"), P)
        self.assertEqual(c.execute("SELECT status FROM reservations").fetchone()[0], "active")
        risk.update_triggers(c, D("99000"), P)                # exactly 99%
        self.assertEqual(c.execute("SELECT status FROM reservations").fetchone()[0], "cancelled")
        self.assertFalse(risk.reserve(c, prop("k2", t="B"), P, NOW)["approved"])

    def test_R07_R08_pilot_stop_survives_restart(self):
        path, c = mk(); risk.update_triggers(c, D("120000"), P)       # new HWM
        risk.update_triggers(c, D("116400"), P)                       # exactly 97% of 120k
        c2 = risk.connect(path)                                       # "restart"
        r = risk.reserve(c2, prop(), replace(P), NOW)
        self.assertIn("pilot drawdown stop active", r["reasons"])

    def test_R10_stale_snapshot_blocks(self):
        _, c = mk()
        self.assertFalse(risk.reserve(c, prop(), P, NOW + timedelta(minutes=5))["approved"])

    def test_wrong_side_stop_rejected(self):
        _, c = mk(); self.assertFalse(risk.reserve(c, prop(stop="105"), P, NOW)["approved"])

    def test_R09_concentration_monitor(self):
        _, c = mk(); risk.set_position(c, "AAA", D(10001)); risk.set_position(c, "BBB", D(-9000))
        self.assertEqual(risk.concentration_breaches(c, P), ["AAA"])


class Cfg(unittest.TestCase):
    def test_defaults_safe(self):
        c = config.load({}); self.assertFalse(c.submit_orders or c.shorts or c.email_send); self.assertEqual(c.mode, "replay")

    def test_live_endpoint_rejected(self):
        with self.assertRaises(config.ConfigError): config.load({"ALPACA_BASE_URL": "https://api.alpaca.markets"})

    def test_submit_outside_paper_rejected(self):
        with self.assertRaises(config.ConfigError): config.load({"ORDER_SUBMISSION_ENABLED": "true"})

    def test_paper_needs_keys(self):
        with self.assertRaises(config.ConfigError): config.load({"TRADING_MODE": "paper"})


if __name__ == "__main__":
    unittest.main()
