import os, tempfile, unittest
from datetime import datetime
from decimal import Decimal as D
from anchorline import alpaca, execution as ex, reconcile as rc, risk

NOW = datetime(2026, 12, 16, 15, 0)
GOOD = {"account_number": "PA123", "status": "ACTIVE", "currency": "USD"}


def held(shares=10):
    c = risk.connect(os.path.join(tempfile.mkdtemp(), "t.db")); ex.init(c)
    risk.record_equity(c, NOW, D(100000), D(100000)); risk.start_session(c, D(100000))
    b = ex.SimBroker(); c.execute("INSERT INTO orders(client_id,ticker,side,qty,state) VALUES('e1','AAA','buy',?, 'submitted')", (shares,))
    b.submit("e1", "AAA", "buy", shares); b.fill("e1", "f1", shares, D(100)); ex.reconcile(c, b, "e1")
    return c


def prop(): return risk.Proposal("k", "BBB", "long", D(100), D(95), D("0.1"), 10**6)


class Recon(unittest.TestCase):
    def test_match_is_clean_and_allows_risk(self):
        c = held(); self.assertEqual(rc.reconcile(c, [{"symbol": "AAA", "qty": "10", "side": "long"}]), [])
        self.assertTrue(risk.reserve(c, prop(), risk.Policy(), NOW)["approved"])

    def test_X12_mismatch_blocks_new_risk(self):
        c = held(); issues = rc.reconcile(c, [{"symbol": "AAA", "qty": "7", "side": "long"}])
        self.assertEqual(len(issues), 1)
        r = risk.reserve(c, prop(), risk.Policy(), NOW)
        self.assertFalse(r["approved"]); self.assertIn("broker/ledger reconciliation mismatch", r["reasons"])

    def test_unknown_broker_position_or_order_blocks(self):
        c = held()
        self.assertTrue(rc.reconcile(c, [{"symbol": "AAA", "qty": "10"}, {"symbol": "ZZZ", "qty": "5"}]))
        self.assertTrue(rc.reconcile(c, [{"symbol": "AAA", "qty": "10"}], [{"client_order_id": "mystery"}]))

    def test_block_clears_when_fixed(self):
        c = held(); rc.reconcile(c, []); self.assertEqual(rc.reconcile(c, [{"symbol": "AAA", "qty": "10"}]), [])

    def test_short_sign(self):
        self.assertEqual(alpaca.signed_qty({"qty": "-4", "side": "short"}), -4)
        self.assertEqual(alpaca.signed_qty({"qty": "4", "side": "short"}), -4)

    def test_paper_verification_fails_closed(self):
        alpaca.verify_paper(GOOD)
        for bad in ({**GOOD, "account_number": "123"}, {**GOOD, "status": "SUSPENDED"}, {**GOOD, "currency": "EUR"},
                    {**GOOD, "trading_blocked": True}):
            with self.assertRaises(alpaca.AlpacaError): alpaca.verify_paper(bad)

    def test_funding_never_exceeds_cash_or_buying_power(self):
        self.assertEqual(alpaca.funding_from({"cash": "100000", "buying_power": "200000"}), D(100000))
        self.assertEqual(alpaca.funding_from({"cash": "-5", "buying_power": "10"}), D(0))

    def test_client_has_no_order_methods(self):
        self.assertFalse([m for m in dir(alpaca.ReadOnlyClient) if any(w in m for w in ("submit", "order_", "cancel", "close"))])


if __name__ == "__main__":
    unittest.main()
