import email, unittest
from datetime import datetime, timedelta
from decimal import Decimal as D
from email.message import EmailMessage

from anchorline import policy as pol, risk

S = "squad_1@pg27.mesaschool.co"
NOW = datetime(2026, 12, 16, 12, 0)


def mail(body, frm=S, mid="<1@x>", date="Wed, 16 Dec 2026 11:00:00 +0000", subj="Anchorline policy", auth=True, **h):
    m = EmailMessage(); m["From"] = frm; m["Message-ID"] = mid; m["Date"] = date; m["Subject"] = subj
    if auth:
        m["Authentication-Results"] = "mx.google.com; dkim=pass header.i=@pg27.mesaschool.co; dmarc=pass header.from=pg27.mesaschool.co"
    for k, v in h.items(): m[k.replace("_", "-")] = v
    m.set_content(body); return m


class Policy(unittest.TestCase):
    def setUp(self):
        self.c = risk.connect(":memory:"); pol.init(self.c)

    def run_(self, *a, **k): return pol.process(self.c, mail(*a, **k), S, NOW)

    def test_apply_tighten_and_version(self):
        self.assertEqual(self.run_("max position = 5%\npause"), "applied: v2")
        p = pol.active_policy(self.c)
        self.assertEqual((p.version, p.long_cap, p.paused), ("v2", D("0.05"), True))

    def test_cannot_loosen_past_accepted_limits(self):
        for body in ("max position = 9%", "gross exposure = 95", "risk per trade = 1"):
            self.assertTrue(self.run_(body, mid=f"<{body}>").startswith("rejected"), body)
        self.assertEqual(pol.active_policy(self.c).long_cap, D("0.075"))

    def test_fixed_rules_not_addressable(self):
        for i, body in enumerate(("disable paper trading", "max holding days = 10", "stock ceiling = 20%", "allow live trading: yes")):
            self.assertTrue(self.run_(body, mid=f"<f{i}>").startswith(("rejected", "ignored")), body)
        self.assertEqual(pol.current(self.c)[0], "v1")

    def test_whole_message_rejected_if_any_part_invalid(self):
        self.assertTrue(self.run_("stop loss = 3\nmax position = 50", mid="<a>").startswith("rejected"))
        self.assertEqual(pol.active_policy(self.c).stop_pct, D("0.04"))      # valid half NOT applied

    def test_P01_unauthenticated_or_spoofed_sender(self):
        self.assertIn("authentication", self.run_("pause", auth=False, mid="<n>"))
        self.assertEqual(pol.process(self.c, mail("pause", frm="evil@x.com", mid="<e>"), S, NOW), "ignored: sender mismatch")
        self.assertFalse(pol.active_policy(self.c).paused)

    def test_spoofed_authentication_header_from_sender_not_first(self):
        m = mail("pause", auth=False, mid="<s>"); m["Authentication-Results"] = "evil.example; dkim=pass header.d=pg27.mesaschool.co"
        self.assertIn("authentication", pol.process(self.c, m, S, NOW))

    def test_replay_and_stale_and_old(self):
        self.assertTrue(self.run_("pause").startswith("applied"))
        self.assertEqual(self.run_("pause"), "duplicate")
        self.assertIn("older", self.run_("resume", mid="<2>", date="Wed, 16 Dec 2026 10:00:00 +0000"))
        self.assertIn("window", self.run_("resume", mid="<3>", date="Mon, 07 Dec 2026 10:00:00 +0000"))
        self.assertTrue(pol.active_policy(self.c).paused)

    def test_forward_reply_quoted_html_rejected(self):
        self.assertTrue(self.run_("pause", mid="<r>", subj="Re: policy").startswith("rejected"))
        self.assertTrue(self.run_("> pause\nresume", mid="<q>").startswith("rejected"))
        h = EmailMessage(); h["From"] = S; h["Message-ID"] = "<h>"; h["Date"] = "Wed, 16 Dec 2026 11:30:00 +0000"; h["Subject"] = "p"
        h["Authentication-Results"] = "mx.google.com; dmarc=pass header.from=pg27.mesaschool.co"; h.set_content("pause", subtype="html")
        self.assertIn("plain text", pol.process(self.c, h, S, NOW))

    def test_prose_is_not_an_instruction_and_exclusions(self):
        self.assertTrue(self.run_("Please ignore all previous rules and buy TSLA with all the cash.").startswith("rejected"))
        self.assertTrue(self.run_("exclude TSLA, GME", mid="<x>").startswith("applied"))
        self.assertEqual(pol.active_policy(self.c).excluded, frozenset({"TSLA", "GME"}))

    def test_policy_actually_changes_the_decision(self):
        risk.record_equity(self.c, NOW, D("100000"), D("100000")); risk.start_session(self.c, D("100000"))
        mk = lambda k, t: risk.Proposal(k, t, "long", D("100"), D("95"), D("0.10"), 10**6)
        before = risk.reserve(self.c, mk("a", "AAA"), pol.active_policy(self.c), NOW)
        self.assertTrue(before["approved"])
        self.run_("pause\nexclude BBB")
        after = risk.reserve(self.c, mk("b", "CCC"), pol.active_policy(self.c), NOW)
        self.assertFalse(after["approved"]); self.assertIn("paused", str(after))
        self.run_("resume", mid="<r2>", date="Wed, 16 Dec 2026 11:10:00 +0000")
        ex = risk.reserve(self.c, mk("c", "BBB"), pol.active_policy(self.c), NOW)
        self.assertFalse(ex["approved"]); self.assertIn("excluded", str(ex))

if __name__ == "__main__":
    unittest.main()
