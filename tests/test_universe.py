import re, unittest
from anchorline.universe import UNIVERSE, VERSION


class Universe(unittest.TestCase):
    def test_size_and_shape(self):
        self.assertTrue(200 <= len(UNIVERSE) <= 320, len(UNIVERSE))
        for t, names in UNIVERSE.items():
            self.assertRegex(t, r"^[A-Z]{1,5}$"); self.assertTrue(names)

    def test_aliases_are_safe_to_match(self):
        seen = {}
        for t, names in UNIVERSE.items():
            for n in names:
                self.assertGreaterEqual(len(n), 3, (t, n)); self.assertNotRegex(n, r"[&]$|\$|\bDE\b|Delaware|Common Stock", (t, n))
                seen.setdefault(n.lower(), set()).add(t)
        self.assertEqual({a: v for a, v in seen.items() if len(v) > 1}, {})             # no alias shared by two tickers (ambiguity)

    def test_no_etfs_or_generic_words(self):
        for t in ("SQQQ", "TQQQ", "SPY", "QQQ"): self.assertNotIn(t, UNIVERSE)
        flat = {n.lower() for ns in UNIVERSE.values() for n in ns}
        for w in ("strategy", "progressive", "viking", "williams", "marsh", "visa", "target", "block"): self.assertNotIn(w, flat)

    def test_curated_names_survive(self):
        self.assertIn("Disney", UNIVERSE["DIS"]); self.assertIn("Visa Inc", UNIVERSE["V"]); self.assertIn("Johnson & Johnson", UNIVERSE["JNJ"])
        self.assertIn("v1" if False else "u1", VERSION)


if __name__ == "__main__":
    unittest.main()
