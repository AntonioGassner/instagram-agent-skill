import unittest

from tool import run_json


def humanize(draft):
    return run_json("ig-human/humanize.py", "-", stdin=draft)


class EnglishDrafts(unittest.TestCase):

    def test_the_three_passes_clean_a_draft_and_leave_links_alone(self):
        r = humanize("In today’s video — let us delve into the robust landscape of pricing.\n"
                     "It’s not just a tool, it’s a game-changer… "
                     "Visit https://example.com/delve-robust now.\n"
                     "We charged $40 for it​ and kept 5–10 clients.\n")
        self.assertEqual(r["text"], "Let us look at the solid market of pricing.\n"
                                    "It's not just a tool, it's a big deal... "
                                    "Visit https://example.com/delve-robust now.\n"
                                    "We charged $40 for it and kept 5-10 clients.\n")
        report = r["report"]
        self.assertEqual(report["invisible"], [
            {"name": "U+200B ZERO WIDTH SPACE", "count": 1, "action": "delete"}])
        self.assertEqual(report["typographic"], [
            {"name": "— EM DASH", "count": 1, "to": ","},
            {"name": "– EN DASH", "count": 1, "to": "-"},
            {"name": "’ RIGHT SINGLE QUOTE", "count": 3, "to": "'"},
            {"name": "… HORIZONTAL ELLIPSIS", "count": 1, "to": "..."},
        ])
        self.assertEqual(report["lexical"], [
            {"find": "in today's video", "replace": "(deleted)", "count": 1, "family": "openers"},
            {"find": "game-changer", "replace": "big deal", "count": 1, "family": "nouns"},
            {"find": "delve into", "replace": "look at", "count": 1, "family": "verbs"},
            {"find": "landscape", "replace": "market", "count": 1, "family": "nouns"},
            {"find": "robust", "replace": "solid", "count": 1, "family": "adjectives"},
        ])
        self.assertEqual(report["structures"], [
            {"name": "\"It's not just X, it's Y\"", "count": 1,
             "fix": "Say the one thing you actually mean. Delete the setup half."}])

    def test_a_lower_case_voice_stays_lower_case_after_a_deleted_opener(self):
        r = humanize("in today's video we look at rates. i raised mine twice this year. "
                     "most clients stayed anyway.\n")
        self.assertEqual(r["text"], "we look at rates. i raised mine twice this year. "
                                    "most clients stayed anyway.\n")

    def test_even_sentence_lengths_are_reported_not_rewritten(self):
        draft = ("I wrote four new captions today. I posted each one before noon. "
                 "I tracked the saves on every post. I kept the two that worked best.\n")
        r = humanize(draft)
        self.assertEqual(r["text"], draft)
        self.assertEqual(r["report"]["structures"], [
            {"name": "Uniform sentence length (variation 0.08)", "count": 4,
             "fix": "Break one sentence in half. Let another run long. Machines write even."}])

    def test_a_clean_draft_comes_back_unchanged_with_an_empty_report(self):
        r = humanize("Short one, nothing to fix.\n")
        self.assertEqual(r["text"], "Short one, nothing to fix.\n")
        self.assertEqual(r["report"], {"invisible": [], "typographic": [], "lexical": [],
                                       "structures": []})


if __name__ == "__main__":
    unittest.main()
