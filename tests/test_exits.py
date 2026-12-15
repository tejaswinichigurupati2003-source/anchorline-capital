import os, tempfile, unittest
from datetime import date, datetime, timezone
from decimal import Decimal as D
from anchorline import calendar as cal, execution as ex, exits, risk

UTC = timezone.utc


class Cal(unittest.TestCase):
    def test_holidays_and_weekend_skipped(self):
        self.assertEqual(cal.next_session(date(2026, 12, 24)), date(2026, 12, 28))   # Dec 25 + weekend
        self.assertEqual(cal.next_session(date(2026, 7, 2)), date(2026, 7, 6))       # Jul 3 observed

    def test_X09_early_close(self):
        self.assertEqual(cal.close_at(date(2026, 12, 24)), datetime(2026, 12, 24, 18, 0, tzinfo=UTC))  # 13:00 EST

    def test_X09_dst_changes_utc_close(self):
        self.assertEqual(cal.close_at(date(2026, 3, 6)), datetime(2026, 3, 6, 21, 0, tzinfo=UTC))   # EST
        self.assertEqual(cal.close_at(date(2026, 3, 10)), datetime(2026, 3, 10, 20, 0, tzinfo=UTC))  # EDT

    def test_deadline_third_session_entry_is_day_one(self):
        # Fri Dec 18 entry -> Mon 21, Tue 22 => third session is Tue Dec 22
        self.assertEqual(cal.exit_deadline(date(2026, 12, 18), date(2027, 1, 29)), cal.close_at(date(2026, 12, 22)))

    def test_deadline_capped_by_pilot_end(self):
        self.assertEqual(cal.exit_deadline(date(2026, 12, 17), date(2026, 12, 18)), cal.close_at(date(2026, 12, 18)))

    def test_no_window_rejected(self):
        with self.assertRaises(ValueError): cal.exit_deadline(date(2026, 12, 19), date(2026, 12, 30))  # Saturday
        with self.assertRaises(ValueError): cal.exit_deadline(date(2026, 12, 21), date(2026, 12, 18))

    def test_out_of_range_raises(self):
        with self.assertRaises(ValueError): cal.is_session(date(2028, 1, 3))


def held(shares=49):
    c = risk.connect(os.path.join(tempfile.mkdtemp(), "t.db")); ex.init(c)
    b = ex.SimBroker()
    c.execute("INSERT INTO orders(client_id,ticker,side,qty,state) VALUES('e1','AAA','buy',?, 'submitted')", (shares,))
    b.submit("e1", "AAA", "buy", shares); b.fill("e1", "f1", shares, D("100")); ex.reconcile(c, b, "e1")
    return c, b


class Exits(unittest.TestCase):
    def test_X06_stop_and_deadline_cannot_over_close(self):
        c, b = held()
        first = exits.request_close(c, "AAA", "stop")
        second = exits.request_close(c, "AAA", "deadline")
        self.assertIsNotNone(first); self.assertIsNone(second)
        self.assertEqual(c.execute("SELECT SUM(qty) FROM closes").fetchone()[0], 49)

    def test_close_fills_leave_flat_and_clear_state(self):
        c, b = held(); exits.set_deadline(c, "AAA", date(2026, 12, 16), date(2026, 12, 18))
        cid = exits.request_close(c, "AAA", "deadline"); ex.submit(c, b, cid, True)
        b.fill(cid, "f9", 49, D("101")); ex.reconcile(c, b, cid)
        self.assertEqual(ex.held_qty(c, "AAA"), 0)
        self.assertIsNone(c.execute("SELECT 1 FROM positions").fetchone())
        self.assertIsNone(c.execute("SELECT 1 FROM deadlines").fetchone())
        self.assertIsNone(exits.request_close(c, "AAA", "late dup"))   # no reversal into a short

    def test_X08_catch_up_after_missed_deadline(self):
        c, b = held(); exits.set_deadline(c, "AAA", date(2026, 12, 16), date(2026, 12, 16))
        late = datetime(2026, 12, 17, 15, 0, tzinfo=UTC)               # next session, open, deadline long passed
        self.assertEqual(len(exits.run_once(c, b, late, True)), 1)

    def test_no_close_before_lead_or_when_market_closed(self):
        c, b = held(); exits.set_deadline(c, "AAA", date(2026, 12, 16), date(2026, 12, 16))
        self.assertEqual(exits.run_once(c, b, datetime(2026, 12, 16, 15, 0, tzinfo=UTC), True), [])      # 10:00 ET, too early
        self.assertEqual(exits.run_once(c, b, datetime(2026, 12, 19, 15, 0, tzinfo=UTC), True), [])      # Saturday

    def test_exits_run_with_model_unavailable(self):                  # X07: exit path takes no model dependency
        c, b = held(); exits.set_deadline(c, "AAA", date(2026, 12, 16), date(2026, 12, 16))
        self.assertEqual(len(exits.run_once(c, b, datetime(2026, 12, 16, 20, 45, tzinfo=UTC), True)), 1)


if __name__ == "__main__":
    unittest.main()
