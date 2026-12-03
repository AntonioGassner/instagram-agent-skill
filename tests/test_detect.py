import os
import tempfile
import unittest

from tool import run_json

HUMAN = (
    "I lost $18,000 in March. Ouch.\n"
    "One client, one missing clause, and I didn't see it coming until Dana at Northwind "
    "signed off on the work on the 14th and then went completely quiet on me for three weeks "
    "while I sent four emails.\n"
    "I'm pretty sure she read every one.\n"
    "So I rewrote my contract. It's two pages now, not nine, and the first line says payment "
    "on delivery.\n"
    "You can steal it.\n"
)

MACHINE = (
    "In today's fast-paced world, it is crucial to leverage robust strategies that unlock "
    "growth.\n"
    "It is not just a tool, it is a transformative approach — one that empowers creators to "
    "elevate their content.\n"
    "By harnessing seamless workflows, businesses can foster meaningful connections and "
    "streamline their processes.\n"
    "This comprehensive framework offers invaluable insights, pivotal guidance, and "
    "cutting-edge solutions for everyone.\n"
    "Ultimately, the journey requires dedication, consistency, and a commitment to excellence "
    "in every endeavour.\n"
)


def panel(draft):
    return run_json("ig-human/detect.py", "-", stdin=draft)


def check_scores(result):
    return {name: c["score"] for name, c in result["checks"].items()}


class EnglishDrafts(unittest.TestCase):

    def test_a_varied_concrete_first_person_draft_passes(self):
        r = panel(HUMAN)
        self.assertEqual(check_scores(r), {"BURSTINESS": 100, "SPECIFICITY": 100,
                                           "SLOP DENSITY": 100, "FINGERPRINT": 100,
                                           "VOICE": 100})
        self.assertEqual(r["human_score"], 100)
        self.assertEqual(r["verdict"], "PASS")

    def test_stock_words_even_sentences_and_no_person_are_flagged(self):
        r = panel(MACHINE)
        self.assertEqual(check_scores(r), {"BURSTINESS": 0, "SPECIFICITY": 0,
                                           "SLOP DENSITY": 0, "FINGERPRINT": 69.1,
                                           "VOICE": 45.6})
        self.assertEqual(r["checks"]["SLOP DENSITY"]["detail"],
                         "16 stock terms, 21.3 per 100 words "
                         "(comprehensive, crucial, cutting-edge, elevate, ...)")
        self.assertEqual(r["human_score"], 13.8)
        self.assertEqual(r["verdict"], "FLAGGED")

    def test_one_weak_check_holds_a_good_draft_at_review(self):
        r = panel("I lost $18,000 in March. One client, one missing clause, and I didn't see "
                  "it coming.\n"
                  "Here's what happened. Dana at Northwind signed off on the work on the 14th. "
                  "Then she went quiet. Three weeks. I sent four emails and I'm pretty sure she "
                  "read every one.\n"
                  "So I rewrote my contract. It's two pages now, not nine.\n"
                  "Payment on delivery. That's the whole fix, and you can steal it.\n")
        self.assertEqual(check_scores(r), {"BURSTINESS": 54.7, "SPECIFICITY": 94.8,
                                           "SLOP DENSITY": 100, "FINGERPRINT": 100,
                                           "VOICE": 100})
        self.assertEqual(r["human_score"], 75.8)
        self.assertEqual(r["verdict"], "REVIEW")

    def test_a_short_draft_is_too_short_to_judge(self):
        r = panel("Too short.\n")
        self.assertEqual(check_scores(r), {"BURSTINESS": 50, "SPECIFICITY": 50,
                                           "SLOP DENSITY": 100, "FINGERPRINT": 100,
                                           "VOICE": 50})
        self.assertEqual(r["checks"]["VOICE"]["detail"], "too short to judge")
        self.assertEqual(r["human_score"], 62.0)
        self.assertEqual(r["verdict"], "REVIEW")

    def test_two_drafts_are_scored_side_by_side(self):
        with tempfile.TemporaryDirectory() as tmp:
            before, after = os.path.join(tmp, "before.txt"), os.path.join(tmp, "after.txt")
            for path, text in ((before, MACHINE), (after, HUMAN)):
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(text)
            rows = run_json("ig-human/detect.py", before, after)
        self.assertEqual([(r["source"], r["human_score"], r["verdict"]) for r in rows],
                         [(before, 13.8, "FLAGGED"), (after, 100, "PASS")])


if __name__ == "__main__":
    unittest.main()
