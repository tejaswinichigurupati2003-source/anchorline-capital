"""Tests of OUR request building and error mapping against Alpaca's documented behaviour (limit_price in cents, 422 for a
duplicate client_order_id, 429/5xx = outcome unknown). They do not prove the broker behaves this way; the first live order does."""
import io, json, unittest, urllib.error
from decimal import Decimal as D
from unittest import mock
from anchorline import alpaca_exec as ae
from anchorline.alpaca import AlpacaError
from anchorline.execution import BrokerRejected, BrokerTimeout


class FakeClient:
    base, _h = "https://paper-api.alpaca.markets", {}
    def __init__(self, bp="100.00", ap="100.10"): self.q = {"quote": {"bp": bp, "ap": ap}}
    def quote(self, t): return self.q


def broker(enabled=True, equity="100000", **q):
    b = ae.AlpacaBroker(FakeClient(**q), enabled, D(equity)); b.sent = []
    b._send = lambda m, p, body=None: b.sent.append((m, p, body))
    return b


def http_error(code, body=b"{}"):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(body))


class Orders(unittest.TestCase):
    def test_buy_is_a_day_limit_rounded_up_to_the_cent(self):
        b = broker(ap="100.10"); b.submit("e1", "AAPL", "buy", 10)
        body = b.sent[0][2]
        self.assertEqual((body["type"], body["time_in_force"], body["side"], body["qty"], body["client_order_id"]), ("limit", "day", "buy", "10", "e1"))
        self.assertEqual(body["limit_price"], "100.31")            # 100.10 * 1.002 = 100.3002 -> ceil to cent

    def test_sell_exit_uses_the_wider_buffer_rounded_down(self):
        b = broker(bp="100.00"); b.submit("c1", "AAPL", "sell", 10)
        self.assertEqual(b.sent[0][2]["limit_price"], "99.00")     # 1% below the bid

    def test_every_price_has_at_most_two_decimals(self):
        for bp, ap in (("33.333", "33.337"), ("5.01", "5.02"), ("1234.567", "1234.987")):
            for side in ("buy", "sell"):
                b = broker(bp=bp, ap=ap); b.submit("x", "T", side, 1)
                self.assertLessEqual(-D(b.sent[0][2]["limit_price"]).as_tuple().exponent, 2)

    def test_disabled_never_sends(self):
        b = broker(enabled=False)
        with self.assertRaises(AlpacaError): b.submit("e1", "AAPL", "buy", 1)
        self.assertEqual(b.sent, [])

    def test_buy_over_ten_percent_of_equity_is_refused(self):
        b = broker(equity="100000", bp="100", ap="100")
        with self.assertRaises(BrokerRejected): b.submit("e1", "AAPL", "buy", 101)        # ~$10,120 > $10,000
        self.assertEqual(b.sent, []); b.submit("e2", "AAPL", "buy", 90); self.assertEqual(len(b.sent), 1)

    def test_crossed_or_empty_quote_is_refused(self):
        for bp, ap in (("0", "10"), ("10", "0"), ("11", "10")):
            with self.assertRaises(BrokerRejected): broker(bp=bp, ap=ap).submit("e1", "AAPL", "buy", 1)


class Transport(unittest.TestCase):
    def send(self, code, body=b"{}", method="POST"):
        b = ae.AlpacaBroker(FakeClient(), True, D(1))
        with mock.patch("urllib.request.urlopen", side_effect=http_error(code, body)):
            return b._send(method, "/v2/orders", {})

    def test_5xx_and_429_mean_outcome_unknown(self):
        for code in (500, 502, 429):
            with self.assertRaises(BrokerTimeout): self.send(code)

    def test_network_failure_means_outcome_unknown(self):
        b = ae.AlpacaBroker(FakeClient(), True, D(1))
        with mock.patch("urllib.request.urlopen", side_effect=TimeoutError()):
            with self.assertRaises(BrokerTimeout): b._send("POST", "/v2/orders", {})

    def test_duplicate_client_order_id_is_adopted_not_rejected(self):
        self.assertEqual(self.send(422, b'{"message":"client_order_id must be unique"}'), {"duplicate": True})

    def test_other_422_and_403_are_definitive_rejections(self):
        for code, body in ((422, b'{"message":"invalid limit_price"}'), (403, b'{"message":"insufficient buying power"}')):
            with self.assertRaises(BrokerRejected): self.send(code, body)

    def test_get_404_is_none(self):
        self.assertIsNone(self.send(404, method="GET"))


class Lookup(unittest.TestCase):
    def lookup(self, status, filled, fills):
        b = broker(); order = {"id": "B1", "status": status, "qty": "10", "filled_qty": str(filled)}
        acts = [{"id": f"f{i}", "order_id": "B1", "qty": str(q), "price": "100.00"} for i, q in enumerate(fills)]
        b._send = lambda m, p, body=None: order if "by_client_order_id" in p else acts
        return b.get_by_client_id("e1")

    def test_filled_with_visible_fills_is_filled(self):
        r = self.lookup("filled", 10, [10]); self.assertEqual((r["status"], sum(f["qty"] for f in r["fills"])), ("filled", 10))

    def test_filled_but_fill_records_not_visible_yet_stays_open(self):
        self.assertEqual(self.lookup("filled", 10, [4])["status"], "submitted")       # never close on partial knowledge

    def test_partial_and_new_stay_open_and_expired_is_cancelled(self):
        self.assertEqual(self.lookup("partially_filled", 4, [4])["status"], "submitted")
        self.assertEqual(self.lookup("new", 0, [])["status"], "submitted")
        self.assertEqual(self.lookup("expired", 0, [])["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
