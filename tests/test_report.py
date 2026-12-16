import json, os, tempfile, unittest
from datetime import datetime
from anchorline import config, execution as ex, models, pipeline as pl, policy as pol, report, risk

NOW = datetime(2026, 12, 16, 12, 0)


class FakeSMTP:
    sent, fail = [], False
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def send_message(self, m):
        if FakeSMTP.fail: raise OSError("down")
        FakeSMTP.sent.append(m)


def db():
    c = risk.connect(os.path.join(tempfile.mkdtemp(), "t.db")); ex.init(c); pl.init(c); report.init(c); pol.init(c); FakeSMTP.sent, FakeSMTP.fail = [], False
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

    def test_html_report_is_multipart_and_escapes_model_text(self):
        c = db(); evil = '<script>alert(1)</script> & "x"'
        c.execute("INSERT INTO analyses(doc_id,at,route,analysis,gate,outcome,universe_version) VALUES('d','2026-12-16T11:00','r',?, '[]','abstain','u')",
                  (json.dumps({"ticker": "AAPL", "abstention_reason": evil}),))
        report.save(c, "p", report.build_json(c, "p", NOW), NOW)
        self.assertEqual(report.deliver(c, "p", cfg(True), FakeSMTP, "a@x", "b@x"), "sent")
        m = FakeSMTP.sent[0]; self.assertTrue(m.is_multipart())
        text, html_ = m.get_body(("plain",)).get_content(), m.get_body(("html",)).get_content()
        self.assertIn("AAPL", text); self.assertIn("abstain: 1", text)
        self.assertNotIn("<script>", html_); self.assertIn("&lt;script&gt;", html_)

    def test_html_has_the_sections_an_evaluator_needs(self):
        h = report.render_html(report.data(db(), "2026-12-16", NOW))
        for s in ("Pre-open report", "Open positions", "Recent orders", "News reviewed", "Controls and health", "Round trips", "Paper account only"):
            self.assertIn(s, h)

    def test_legacy_plain_body_still_sends_as_plain_text(self):
        c = db(); report.save(c, "p", "plain old body", NOW); report.deliver(c, "p", cfg(True), FakeSMTP, "a@x", "b@x")
        self.assertFalse(FakeSMTP.sent[0].is_multipart()); self.assertIn("plain old body", FakeSMTP.sent[0].get_content())

    def test_simulated_label(self):
        self.assertIn("SIMULATED", report.build(db(), "p", NOW, simulated=True))


if __name__ == "__main__":
    unittest.main()
