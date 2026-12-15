import os, tempfile, unittest
from datetime import datetime
from anchorline import config, execution as ex, models, pipeline as pl, report, risk

NOW = datetime(2026, 12, 16, 12, 0)


class FakeSMTP:
    sent, fail = [], False
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def send_message(self, m):
        if FakeSMTP.fail: raise OSError("down")
        FakeSMTP.sent.append(m)


def db():
    c = risk.connect(os.path.join(tempfile.mkdtemp(), "t.db")); ex.init(c); pl.init(c); report.init(c); FakeSMTP.sent, FakeSMTP.fail = [], False
    return c


def cfg(on): return config.Config("paper", False, False, on, "https://paper-api.alpaca.markets", None)


class Report(unittest.TestCase):
    def test_P06_quiet_day_report_exists_and_explains(self):
        c = db(); c.execute("INSERT INTO analyses(doc_id,at,route,analysis,gate,outcome,universe_version) VALUES('d','t','r','{}','[]','abstain','u')")
        b = report.build(c, "2026-12-16", NOW); self.assertIn("No trades", b); self.assertIn("abstain: 1", b)

    def test_P09_disabled_sending_never_calls_smtp(self):
        c = db(); report.save(c, "p", "b", NOW)
        self.assertEqual(report.deliver(c, "p", cfg(False), FakeSMTP, "a@x", "b@x"), "preview"); self.assertEqual(FakeSMTP.sent, [])

    def test_sends_once_per_period(self):
        c = db(); report.save(c, "p", "b", NOW); report.save(c, "p", "other", NOW)
        for _ in range(3): report.deliver(c, "p", cfg(True), FakeSMTP, "a@x", "b@x")
        self.assertEqual(len(FakeSMTP.sent), 1)

    def test_P05_bounded_retries_then_failed(self):
        c = db(); report.save(c, "p", "b", NOW); FakeSMTP.fail = True
        r = [report.deliver(c, "p", cfg(True), FakeSMTP, "a@x", "b@x") for _ in range(5)]
        self.assertEqual((r[0], r[-1]), ("retry", "failed")); self.assertEqual(c.execute("SELECT attempts FROM reports").fetchone()[0], 3)

    def test_simulated_label(self):
        self.assertIn("SIMULATED", report.build(db(), "p", NOW, simulated=True))


if __name__ == "__main__":
    unittest.main()
