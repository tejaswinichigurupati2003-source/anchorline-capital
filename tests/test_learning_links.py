import json, unittest
from datetime import datetime
from decimal import Decimal as D

from anchorline import learning, links, pipeline as pl, risk, execution as ex
from tests.test_pipeline import A, DOC, NOW, run, setup


class Links(unittest.TestCase):
    def test_dead_link_blocks_the_trade_and_is_recorded(self):
        c = setup(A)
        out = pl.process(c, DOC, [("fake", "m")], D(5), NOW, __import__("tests.test_pipeline", fromlist=["x"]).FakeClient(), risk.Policy(),
                         __import__("datetime").date(2026, 12, 18), {"NWTL": ["Northwind Tools"]}, link_check=lambda u: (False, "HTTP 404"))
        self.assertTrue(out.startswith("blocked_by_link"), out)
        self.assertEqual(c.execute("SELECT ok,detail FROM link_checks").fetchone(), (0, "HTTP 404"))
        self.assertEqual(c.execute("SELECT COUNT(*) FROM reservations").fetchone()[0], 0)        # nothing reserved

    def test_good_link_lets_the_trade_proceed(self):
        self.assertEqual(run(setup(A)), "would_trade")

    def test_check_refuses_private_and_non_http(self):
        for u in ("http://127.0.0.1/x", "http://169.254.169.254/latest", "http://10.0.0.5/", "file:///etc/passwd", "ftp://example.com/x", ""):
            ok, why = links.check(u, timeout=2)
            self.assertFalse(ok, u)

    def test_result_is_cached_per_doc(self):
        c = setup(A); n = []
        chk = lambda u: (n.append(1) or (True, "HTTP 200"))
        for _ in range(3): links.verify_and_record(c, "d1", "https://x.test/a", NOW, chk)
        self.assertEqual(len(n), 1)


class Learning(unittest.TestCase):
    def mk(self):
        c = setup(A)
        c.execute("INSERT INTO docs VALUES('n1','t','https://www.good-news.test/a','x') ON CONFLICT DO NOTHING")
        return c

    def trade(self, c, n, buy, sell, src="https://www.good-news.test/a"):
        doc = f"n{n}"; tk = f"T{n}"
        c.execute("INSERT INTO docs VALUES(?,?,?,?) ON CONFLICT DO NOTHING", (doc, "t", src, "x"))
        did = c.execute("INSERT INTO decisions(idem_key,at,ticker,direction,approved,qty,reasons,policy_version) VALUES(?,?,?,?,1,'10','[]','p1') RETURNING id",
                        (f"{doc}:{tk}:long", NOW.isoformat(), tk, "long")).fetchone()[0]
        rid = c.execute("INSERT INTO reservations(decision_id,ticker,direction,qty,notional) VALUES(?,?,?,?,?) RETURNING id", (did, tk, "long", "10", "1000")).fetchone()[0]
        c.execute("INSERT INTO orders(client_id,reservation_id,ticker,side,qty,state,filled_qty) VALUES(?,?,?,?,10,'filled',10)", (f"e{n}", rid, tk, "buy"))
        c.execute("INSERT INTO orders(client_id,close_id,ticker,side,qty,state,filled_qty) VALUES(?,NULL,?,?,10,'filled',10)", (f"x{n}", tk, "sell"))
        c.execute("INSERT INTO fills VALUES(?,?,10,?)", (f"fe{n}", f"e{n}", buy)); c.execute("INSERT INTO fills VALUES(?,?,10,?)", (f"fx{n}", f"x{n}", sell))

    def test_win_and_loss_credit_the_source_and_update_is_idempotent(self):
        c = self.mk(); self.trade(c, 1, "100", "105"); self.trade(c, 2, "100", "95")
        out = learning.update(c); self.assertEqual(len(out), 2)
        self.assertEqual(c.execute("SELECT wins,losses,pnl FROM source_scores WHERE source='good-news.test'").fetchone(), (1, 1, "0"))
        self.assertEqual(learning.update(c), [])                                         # second run credits nothing
        self.assertEqual(c.execute("SELECT wins,losses FROM source_scores").fetchone(), (1, 1))

    def test_open_position_is_not_a_completed_trade(self):
        c = self.mk(); self.trade(c, 1, "100", "105"); risk.set_position(c, "T1", D("1000"))
        self.assertEqual(learning.update(c), [])

    def test_repeated_losses_block_a_source_but_few_samples_do_not(self):
        c = self.mk()
        for i in (1, 2): self.trade(c, i, "100", "90")
        learning.update(c); self.assertFalse(learning.blocked(c, "good-news.test"))      # n=2 < MIN_N: noise
        self.trade(c, 3, "100", "90"); learning.update(c)
        self.assertTrue(learning.blocked(c, "good-news.test"))                           # (0+1)/(0+3+2)=0.2 < 0.35

    def test_blocked_source_cannot_open_a_new_position(self):
        c = setup(A); c.execute("INSERT INTO docs VALUES('zz','t','u','x') ON CONFLICT DO NOTHING")
        c.execute("INSERT INTO source_scores VALUES('bad.test',0,4,'-100')")
        d = DOC.__class__(DOC.doc_id, DOC.title, DOC.text, DOC.published_at, "https://bad.test/story")
        out = pl.process(c, d, [("fake", "m")], D(5), NOW, __import__("tests.test_pipeline", fromlist=["x"]).FakeClient(), risk.Policy(),
                         __import__("datetime").date(2026, 12, 18), {"NWTL": ["Northwind Tools"]}, link_check=lambda u: (True, "ok"))
        self.assertEqual(out, "blocked_by_source_score")

    def test_gain_is_split_pro_rata_between_two_sources(self):
        c = self.mk(); self.trade(c, 1, "100", "110")
        # second entry on the same ticker from another source, same exit
        self.trade(c, 2, "100", "110"); c.execute("UPDATE orders SET ticker='T1' WHERE client_id IN ('e2','x2')")
        c.execute("UPDATE docs SET url='https://other.test/a' WHERE doc_id='n2'")
        learning.update(c)
        got = dict(c.execute("SELECT source,pnl FROM source_scores").fetchall()); self.assertEqual(sum(D(v) for v in got.values()), D("200"))


if __name__ == "__main__":
    unittest.main()
