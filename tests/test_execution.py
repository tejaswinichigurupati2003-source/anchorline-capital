import os, tempfile, unittest
from datetime import datetime
from decimal import Decimal as D
from anchorline import risk, execution as ex

NOW = datetime(2026, 12, 16, 15, 0)


def setup():
    c = risk.connect(os.path.join(tempfile.mkdtemp(), "t.db")); ex.init(c)
    risk.record_equity(c, NOW, D(100000), D(100000)); risk.start_session(c, D(100000))
    r = risk.reserve(c, risk.Proposal("k", "AAA", "long", D(100), D(95), D("0.1"), 10**6), risk.Policy(), NOW)
    ex.create_intent(c, r["id"], "coid1")
    return c, ex.SimBroker(), r["qty"]


class Exec(unittest.TestCase):
    def test_disabled_by_default_sends_nothing(self):
        c, b, _ = setup()
        with self.assertRaises(ex.SubmissionDisabled): ex.submit(c, b, "coid1", False)
        self.assertEqual(b.orders, {})

    def test_no_intent_no_send(self):                       # X11 analogue
        c, b, _ = setup()
        with self.assertRaises(ValueError): ex.submit(c, b, "nope", True)
        self.assertEqual(b.orders, {})

    def test_X01_timeout_then_reconcile_no_duplicate(self):
        c, b, _ = setup(); b.timeout_next_submit = True
        ex.submit(c, b, "coid1", True)                      # times out, reconcile adopts broker order
        ex.submit(c, b, "coid1", True)                      # retry must not create a second order
        self.assertEqual(len(b.orders), 1)
        self.assertEqual(c.execute("SELECT state FROM orders").fetchone()[0], "submitted")

    def test_X02_crash_after_send_adopts_order(self):
        c, b, _ = setup()
        c.execute("UPDATE orders SET state='submitting'"); b.submit("coid1", "AAA", "buy", 49)   # sent, local ack lost
        ex.submit(c, b, "coid1", True)
        self.assertEqual(len(b.orders), 1)

    def test_X03_fills_applied_once_out_of_order(self):
        c, b, q = setup(); ex.submit(c, b, "coid1", True)
        b.fill("coid1", "f2", 20, D("100")); b.fill("coid1", "f1", 29, D("101"))
        for _ in range(3): ex.reconcile(c, b, "coid1")      # repeated delivery
        self.assertEqual(c.execute("SELECT COUNT(*) FROM fills").fetchone()[0], 2)
        self.assertEqual(c.execute("SELECT filled_qty,state FROM orders").fetchone(), (49, "filled"))
        self.assertEqual(D(c.execute("SELECT signed_value FROM positions").fetchone()[0]), D("4929"))
        self.assertEqual(c.execute("SELECT status FROM reservations").fetchone()[0], "closed")

    def test_X05_cancel_races_late_fill(self):
        c, b, _ = setup(); ex.submit(c, b, "coid1", True)
        b.fill("coid1", "f1", 10, D("100")); b.cancel("coid1")   # partial then cancelled
        ex.reconcile(c, b, "coid1")
        self.assertEqual(c.execute("SELECT filled_qty,state FROM orders").fetchone(), (10, "cancelled"))
        self.assertEqual(D(c.execute("SELECT signed_value FROM positions").fetchone()[0]), D("1000"))


if __name__ == "__main__":
    unittest.main()
