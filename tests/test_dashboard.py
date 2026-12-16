import http.client, os, sys, threading, unittest
from http.server import HTTPServer
from urllib.parse import urlencode

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "api"))
os.environ.update(SESSION_SECRET="s" * 32, HEAD_TOKEN="head-tok", OWNER_TOKEN="owner-tok", FAMILY_TOKENS="FAM-01:fam1-tok,FAM-02:fam2-tok")
import index as dash  # noqa: E402

FIX = {"ok": True, "kv": {"mode": "shadow", "orders_enabled": "false", "last_tick": "2026-12-16T12:00:00"},
       "equity": [("t", "100000", "100000"), ("t", "100500", "100000")], "positions": [("AAPL", "5000")],
       "orders": [("e1", "AAPL", "buy", 50, 50, "filled")],
       "analyses": [("2026-12-16T12:00:00", "n1", "r", '{"ticker":"AAPL","direction":"long","thesis":"<script>alert(1)</script>","evidence":[{"quote":"q"}]}',
                     "[]", "would_trade", "<img src=x onerror=alert(2)>", "javascript:alert(3)")],
       "counts": {"would_trade": 1}, "why": [("abstain", "[]")], "per_day": {"2026-12-16": 1}, "n_fills": 0, "policy": [("v1", "default", "2026-12-16T00:00", "{}")], "mail": [], "reports": [],  "n_docs": 1, "usage": [("2026-12-16", 0.01, 3)], "closed": 0, "reports": []}
dash.data.load = lambda: FIX
os.environ["DASHBOARD_DATABASE_URL"] = "x"


def serve():
    s = HTTPServer(("127.0.0.1", 0), dash.handler); threading.Thread(target=s.serve_forever, daemon=True).start(); return s


class Dash(unittest.TestCase):
    @classmethod
    def setUpClass(cls): os.environ["DASHBOARD_REQUIRE_LOGIN"] = "1"; cls.s = serve(); cls.p = cls.s.server_address[1]
    @classmethod
    def tearDownClass(cls): cls.s.shutdown(); os.environ.pop("DASHBOARD_REQUIRE_LOGIN", None)

    def req(self, method, path, body=None, cookie=None):
        c = http.client.HTTPConnection("127.0.0.1", self.p); h = {"Cookie": cookie} if cookie else {}
        if body: h["Content-Type"] = "application/x-www-form-urlencoded"
        c.request(method, path, body, h); r = c.getresponse(); t = r.read().decode(); return r.status, r.getheader("Set-Cookie"), t, r

    def login(self, tok):
        st, ck, _, _ = self.req("POST", "/login", urlencode({"token": tok}))
        return st, (ck.split(";")[0] if ck else None)

    def test_public_page_has_no_money(self):
        st, _, t, _ = self.req("GET", "/"); self.assertEqual(st, 200)
        self.assertNotIn("100,500", t); self.assertIn("not production-ready", t)

    def test_public_assessment_and_trades_need_no_login_and_leak_nothing(self):
        for path in ("/assessment", "/trades"):
            st, _, t, _ = self.req("GET", path); self.assertEqual(st, 200)
            self.assertNotIn("<script>alert", t); self.assertNotIn("FAM-01", t)
        self.assertIn("Requirement scorecard", self.req("GET", "/assessment")[2])
        self.assertNotIn('href="javascript:', self.req("GET", "/trades")[2])

    def test_unauthenticated_redirects_and_bad_token(self):
        self.assertEqual(self.req("GET", "/head")[0], 303)
        st, ck, t, _ = self.req("POST", "/login", urlencode({"token": "nope"})); self.assertEqual((st, ck), (200, None)); self.assertIn("not recognized", t)

    def test_head_sees_everything_and_untrusted_text_is_escaped(self):
        st, ck = self.login("head-tok"); self.assertEqual(st, 303)
        s, _, t, r = self.req("GET", "/head", cookie=ck); self.assertEqual(s, 200)
        self.assertIn("100,500", t); self.assertNotIn("<script>alert(1)", t); self.assertNotIn("<img src=x", t)
        self.assertNotIn('href="javascript:', t)                                  # non-http(s) URLs never become links
        self.assertIn("default-src 'none'", r.getheader("Content-Security-Policy"))

    def test_P07_family_cannot_reach_other_data(self):
        _, ck = self.login("fam1-tok")
        s, _, t, _ = self.req("GET", "/family?family=FAM-02&fid=FAM-02", cookie=ck)
        self.assertEqual(s, 200); self.assertIn("FAM-01", t); self.assertNotIn("FAM-02", t)
        self.assertIn("DEMO ALLOCATION", t); self.assertNotIn("Orders ledger", t)
        self.assertEqual(self.req("GET", "/head", cookie=ck)[0], 403)
        self.assertEqual(self.req("GET", "/owner", cookie=ck)[0], 403)

    def test_family_without_allocation_gets_nothing(self):
        _, ck = self.login("fam2-tok"); _, _, t, _ = self.req("GET", "/family", cookie=ck)
        self.assertIn("No allocation is configured", t); self.assertNotIn("100,500", t)

    def test_owner_scope(self):
        _, ck = self.login("owner-tok")
        self.assertEqual(self.req("GET", "/owner", cookie=ck)[0], 200); self.assertEqual(self.req("GET", "/head", cookie=ck)[0], 403)
        self.assertNotIn("Orders ledger", self.req("GET", "/owner", cookie=ck)[2])

    def test_tampered_cookie_rejected(self):
        _, ck = self.login("owner-tok"); forged = ck.replace("owner|", "head|", 1)
        self.assertEqual(self.req("GET", "/head", cookie=forged)[0], 303)

    def test_db_down_shows_nothing_not_stale(self):
        _, ck = self.login("head-tok"); orig = dash.data.load; dash.data.load = lambda: {"ok": False}
        try: self.assertEqual(self.req("GET", "/head", cookie=ck)[0], 503)
        finally: dash.data.load = orig


class PublicMode(Dash):
    """Default deployment: every view opens without a token, still read-only, escaped, and family-scoped to one demo family."""
    @classmethod
    def setUpClass(cls): os.environ.pop("DASHBOARD_REQUIRE_LOGIN", None); cls.s = serve(); cls.p = cls.s.server_address[1]
    @classmethod
    def tearDownClass(cls): cls.s.shutdown()

    def test_all_role_views_open_without_login(self):
        for path in ("/head", "/owner", "/family"):
            st, _, t, _ = self.req("GET", path); self.assertEqual(st, 200, path)
        self.assertIn("DEMO ALLOCATION", self.req("GET", "/family")[2])
        self.assertNotIn("Sign in", self.req("GET", "/")[2])
        self.assertNotIn("<script>alert", self.req("GET", "/head")[2])

    def test_view_switcher_links_the_three_views(self):
        for path in ("/head", "/owner", "/family"):
            t = self.req("GET", path)[2]
            for k in ("/head", "/owner", "/family"): self.assertIn(f'href="{k}"', t)
            self.assertGreaterEqual(t.count("aria-current=page"), 2)   # nav "Dashboard" + the selected tab (+ range tab on /head)
        st, _, _, r = self.req("GET", "/dashboard?view=owner"); self.assertEqual((st, r.getheader("Location")), (303, "/owner"))
        self.assertEqual(self.req("GET", "/dashboard?view=../../x")[3].getheader("Location"), "/head")      # whitelist, never reflected

    def test_head_range_tabs_are_whitelisted(self):
        for q in ("4h", "24h", "pilot", "<script>alert(1)</script>", "../../etc"):
            st, _, t, _ = self.req("GET", "/head?range=" + q); self.assertEqual(st, 200)
            self.assertNotIn("<script>alert(1)</script>", t)
        t = self.req("GET", "/head?range=4h")[2]
        for w in ("Risk checks", "From news to orders", "Worker activity", "Why we passed", "Daily operating cost", "News we reviewed"): self.assertIn(w, t)

    def test_family_view_ignores_url_parameters(self):
        self.assertNotIn("FAM-02", self.req("GET", "/family?fid=FAM-02&family=FAM-02")[2])

    # the locked-mode tests above do not apply in public mode
    for _n in [n for n in dir(Dash) if n.startswith("test_") and n not in ("test_public_page_has_no_money", "test_db_down_shows_nothing_not_stale")]:
        locals()[_n] = lambda self: None


class Shell(unittest.TestCase):
    def test_sidebar_only_on_dashboard_pages(self):
        from dashboard import ui
        self.assertIn('class="side"', ui.page("Head", "<p>x</p>", "/head"))
        bare = ui.page("Home", "<p>x</p>", "/", side=False)
        self.assertNotIn('class="side"', bare); self.assertIn('class="topbar"', bare); self.assertIn('/head', bare)


if __name__ == "__main__":
    unittest.main()
