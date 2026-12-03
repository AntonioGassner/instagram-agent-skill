import unittest

from tool import run_json


def swipe(tsv):
    return run_json("ig-viral/swipe.py", "-", stdin=tsv)


def ranking(result):
    return [(r["account"], r["outlier"], r["formula_id"], r["formula"]) for r in result["reels"]]


class EnglishBatches(unittest.TestCase):

    def test_reels_rank_by_multiple_over_the_account_median(self):
        a = swipe("account\tfollowers\tmedian\tviews\thook\n"
                  "@big\t2,000,000\t500000\t400,000\tthe fastest way to grow on Instagram\n"
                  "@small\t4000\t1200\t400000\tnobody tells you your first 30 reels flop\n"
                  "@mid\t48000\t11000\t66000\tI lost $18,000 on one missing contract\n"
                  "@mid\t48000\t11000\t22000\tmy morning routine\n"
                  "@nobase\t\t\t9000\tsteal this caption template\n"
                  "@noviews\t1000\t500\t\tstop posting at 9am\n")
        self.assertEqual(a["baseline"], "account median")
        self.assertEqual((a["n"], a["accounts"]), (5, 4))
        self.assertEqual(ranking(a), [
            ("@small", 333.33, 3, "Nobody Tells You"),
            ("@mid", 6.0, 1, "Cost Confession"),
            ("@mid", 2.0, None, "unclassified"),
            ("@big", 0.8, 26, "The Superlative"),
            ("@nobase", None, 9, "The Steal"),
        ])
        self.assertEqual([(r["hook_score"], r["hook_verdict"]) for r in a["reels"]], [
            (87.0, "STRONG"), (81.4, "STRONG"), (29.4, "WEAK"), (39.2, "WEAK"), (34.2, "WEAK")])

    def test_the_summary_compares_the_top_third_with_the_bottom_third(self):
        a = swipe("account\tfollowers\tmedian\tviews\thook\n"
                  "@big\t2,000,000\t500000\t400,000\tthe fastest way to grow on Instagram\n"
                  "@small\t4000\t1200\t400000\tnobody tells you your first 30 reels flop\n"
                  "@mid\t48000\t11000\t66000\tI lost $18,000 on one missing contract\n"
                  "@mid\t48000\t11000\t22000\tmy morning routine\n"
                  "@nobase\t\t\t9000\tsteal this caption template\n")
        self.assertEqual(a["top_formulas"], [["Nobody Tells You", 1]])
        self.assertEqual((a["top_hook_score"], a["bottom_hook_score"]), (87.0, 34.2))
        self.assertEqual((a["top_words"], a["bottom_words"]), (8, 4))
        self.assertEqual(a["unclassified"], 1)

    def test_without_a_header_the_follower_count_is_the_baseline(self):
        a = swipe("@a\t10000\t50000\tthe biggest mistake new creators make\n"
                  "@b\t200000\t100000\twatch what happens when I post daily\n"
                  "@c\t5000\t5000\tmy desk setup\n")
        self.assertEqual(a["baseline"], "follower count")
        self.assertEqual(ranking(a), [
            ("@a", 5.0, 7, "Wrong Way, Right Way"),
            ("@c", 1.0, None, "unclassified"),
            ("@b", 0.5, 18, "Cold Open Demo"),
        ])


if __name__ == "__main__":
    unittest.main()
