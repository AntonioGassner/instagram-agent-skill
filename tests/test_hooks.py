import hashlib
import json
import os
import re
import unittest

from tool import ROOT, run_json

with open(os.path.join(ROOT, "skills", "ig-reel", "hooks.json"), encoding="utf-8") as f:
    FORMULAS = json.load(f)["hooks"]


class ItalianFields(unittest.TestCase):

    def test_every_formula_carries_an_italian_template_example_and_on_screen_line(self):
        self.assertEqual(len(FORMULAS), 26)
        for h in FORMULAS:
            for key in ("template_it", "example_it", "on_screen_it"):
                with self.subTest(formula=h["id"], field=key):
                    self.assertTrue(h.get(key, "").strip())
                    self.assertNotEqual(h[key], h[key[:-3]])

    def test_every_italian_on_screen_line_is_six_words_or_fewer(self):
        # A word holds a letter or a digit: "->", "/" and "€" are not words.
        for h in FORMULAS:
            with self.subTest(on_screen_it=h["on_screen_it"]):
                words = [w for w in h["on_screen_it"].split() if re.search(r"\w", w)]
                self.assertLessEqual(len(words), 6)

    def test_every_italian_example_is_classified_as_its_own_formula(self):
        batch = "views\thook\n" + "".join(f"1000\t{h['example_it']}\n" for h in FORMULAS)
        reels = run_json("ig-viral/swipe.py", "-", stdin=batch)["reels"]
        self.assertEqual([(r["hook"], r["formula_id"]) for r in reels],
                         [(h["example_it"], h["id"]) for h in FORMULAS])

    def test_no_italian_example_trips_a_dealbreaker(self):
        rows = run_json("ig-reel/hookscore.py", "-",
                        stdin="".join(h["example_it"] + "\n" for h in FORMULAS))
        self.assertEqual([(r["hook"], r["flags"]) for r in rows],
                         [(h["example_it"], []) for h in FORMULAS])


class EnglishFields(unittest.TestCase):

    def test_the_english_template_example_and_on_screen_line_are_unchanged(self):
        # The digest of the 26 [template, example, on_screen] triples as they stood
        # before the Italian fields were added beside them (commit aed31da).
        english = [[h["template"], h["example"], h["on_screen"]] for h in FORMULAS]
        digest = hashlib.sha256(json.dumps(english, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(digest, "2c1eba7c8ab1f7453e1f6d8722d67726d40b8c8563478134d1cde72226c8081d")


if __name__ == "__main__":
    unittest.main()
