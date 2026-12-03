import unittest

from tool import run_json


def lint(caption, keywords=None):
    args = ["--keywords", keywords] if keywords else []
    return run_json("ig-caption/caption.py", "-", *args, stdin=caption)


def statuses(result):
    return {c["check"]: c["status"] for c in result["checks"]}


class EnglishCaptions(unittest.TestCase):

    def test_a_clean_caption_passes_every_check(self):
        r = lint("I lost $18,000 because of one missing clause in a client contract.\n\n"
                 "Here is the clause I add now, word for word.\n\n"
                 "Save this for your next proposal.\n\n"
                 "#freelance #contracts\n", keywords="client contract,proposal")
        self.assertEqual(statuses(r), {
            "LENGTH": "PASS", "FIRST LINE": "PASS", "HOOK IS CONCRETE": "PASS",
            "HASHTAGS": "PASS", "TAG PLACEMENT": "PASS", "LINKS": "PASS", "ONE ASK": "PASS",
            "EMOJI": "PASS", "SEARCH TERMS": "PASS",
        })
        self.assertEqual(r["asks"], ["save this"])
        self.assertEqual(r["visible"], "I lost $18,000 because of one missing clause in a client "
                                       "contract.\n\nHere is the clause I add now, word for "
                                       "word.\n\nSave this f")
        self.assertTrue(r["truncated"])
        self.assertEqual(r["verdict"], "READY")

    def test_a_hashtag_opener_seven_tags_and_no_keywords_fail(self):
        r = lint("#viral Hey everyone, so today I want to talk about something that has been on "
                 "my mind for a really long time and I think you will like it.\n"
                 "DM me, link in bio https://example.com/x 🔥🔥🔥🔥🔥\n"
                 "#fyp #viral #reels #love #instagood #business\n",
                 keywords="pricing,client contract")
        self.assertEqual(statuses(r), {
            "LENGTH": "PASS", "FIRST LINE": "FAIL", "HOOK IS CONCRETE": "PASS",
            "HASHTAGS": "FAIL", "TAG PLACEMENT": "WARN", "LINKS": "WARN", "ONE ASK": "WARN",
            "EMOJI": "PASS", "SEARCH TERMS": "FAIL",
        })
        self.assertEqual(r["asks"], ["DM me", "link in bio"])
        self.assertEqual(r["links"], ["https://example.com/x"])
        self.assertEqual(r["verdict"], "FIX")

    def test_an_overlong_caption_with_a_cut_first_line_fails(self):
        caption = ("My first client paid me in exposure and a sandwich, and it took me three more "
                   "years and one lawyer to stop saying yes to that deal.\n"
                   + "More words here. " * 130 + "\n"
                   "Tell me which one you took. #freelance #fyp #contracts\n")
        r = lint(caption, keywords="lawyer,client fees")
        self.assertEqual(statuses(r), {
            "LENGTH": "FAIL", "FIRST LINE": "WARN", "HOOK IS CONCRETE": "WARN",
            "HASHTAGS": "WARN", "TAG PLACEMENT": "PASS", "LINKS": "PASS", "ONE ASK": "PASS",
            "EMOJI": "PASS", "SEARCH TERMS": "WARN",
        })
        self.assertEqual(r["characters"], 2397)
        self.assertEqual(r["first_line_chars"], 131)
        self.assertEqual(r["asks"], ["answer a question"])
        self.assertEqual(r["verdict"], "FIX")

    def test_emoji_and_five_tags_with_a_generic_one_ask_for_review(self):
        r = lint("Pricing 🔥🔥🔥 is 😀😀 hard 💸💸\nSave this.\n"
                 "#pricing #freelance #money #design #viral\n")
        self.assertEqual(statuses(r), {
            "LENGTH": "PASS", "FIRST LINE": "PASS", "HOOK IS CONCRETE": "WARN",
            "HASHTAGS": "WARN", "TAG PLACEMENT": "WARN", "LINKS": "PASS", "ONE ASK": "PASS",
            "EMOJI": "WARN",
        })
        self.assertEqual(r["emoji"], 7)
        self.assertFalse(r["truncated"])
        self.assertEqual(r["verdict"], "REVIEW")

    def test_no_ask_and_nothing_concrete_ask_for_review(self):
        r = lint("nice day out\n")
        self.assertEqual(statuses(r), {
            "LENGTH": "PASS", "FIRST LINE": "PASS", "HOOK IS CONCRETE": "WARN",
            "HASHTAGS": "PASS", "TAG PLACEMENT": "PASS", "LINKS": "PASS", "ONE ASK": "WARN",
            "EMOJI": "PASS",
        })
        self.assertEqual(r["asks"], [])
        self.assertEqual(r["verdict"], "REVIEW")


if __name__ == "__main__":
    unittest.main()
