import unittest

from tool import run_json


def score(hook):
    return run_json("ig-reel/hookscore.py", "--hook", hook)


def check_scores(result):
    return {name: c["score"] for name, c in result["checks"].items()}


class EnglishHooks(unittest.TestCase):

    def test_a_price_lost_in_first_person_is_strong(self):
        r = score("I lost $18,000 because of one missing contract.")
        self.assertEqual(check_scores(r), {"LENGTH": 100, "SPECIFICITY": 75, "STAKES": 100,
                                           "FRONTLOAD": 100, "ADDRESS": 70})
        self.assertEqual(r["weakest"], "ADDRESS")
        self.assertEqual(r["flags"], [])
        self.assertEqual(r["score"], 81.4)
        self.assertEqual(r["verdict"], "STRONG")

    def test_a_greeting_is_a_dealbreaker(self):
        r = score("Hey guys, welcome back to my channel")
        self.assertEqual(check_scores(r), {"LENGTH": 100, "SPECIFICITY": 15, "STAKES": 20,
                                           "FRONTLOAD": 0, "ADDRESS": 70})
        self.assertEqual(r["flags"], ["Greeting. Nobody came to the feed to be greeted."])
        self.assertEqual(r["score"], 9.6)
        self.assertEqual(r["verdict"], "WEAK")

    def test_a_video_preamble_is_a_dealbreaker(self):
        r = score("In this video I'll show you how I write hooks")
        self.assertEqual(check_scores(r), {"LENGTH": 100, "SPECIFICITY": 15, "STAKES": 20,
                                           "FRONTLOAD": 0, "ADDRESS": 100})
        self.assertEqual(r["flags"], ["Video preamble. Delete it and open on the payoff."])
        self.assertEqual(r["score"], 13.2)
        self.assertEqual(r["verdict"], "WEAK")

    def test_a_hashtag_costs_a_strong_hook_its_verdict(self):
        r = score("Stop posting reels at 9am #growth")
        self.assertEqual(check_scores(r), {"LENGTH": 100, "SPECIFICITY": 75, "STAKES": 70,
                                           "FRONTLOAD": 100, "ADDRESS": 90})
        self.assertEqual(r["flags"], ["Hashtag in the hook. Hashtags belong at the bottom "
                                      "of the caption, if anywhere."])
        self.assertEqual(r["score"], 65.2)
        self.assertEqual(r["verdict"], "OK")

    def test_a_batch_scores_every_line_in_input_order(self):
        rows = run_json("ig-reel/hookscore.py", "-", stdin=(
            "Hey guys, welcome back to my channel\n"
            "\n"
            "Nobody tells you your first 30 reels flop.\n"
            "Today we talk about content\n"))
        self.assertEqual([(r["hook"], r["score"], r["verdict"], r["weakest"]) for r in rows], [
            ("Hey guys, welcome back to my channel", 9.6, "WEAK", "FRONTLOAD"),
            ("Nobody tells you your first 30 reels flop.", 87.0, "STRONG", "SPECIFICITY"),
            ("Today we talk about content", 24.6, "WEAK", "FRONTLOAD"),
        ])


class ItalianHooks(unittest.TestCase):

    def test_a_number_a_negation_and_ti_score_strong(self):
        r = score("Non ti dico quanto ho perso: 18.000 euro in 3 mesi.")
        self.assertEqual(r["checks"]["ADDRESS"]["score"], 100)
        self.assertEqual(r["flags"], [])
        self.assertEqual(r["verdict"], "STRONG")

    def test_a_greeting_is_a_dealbreaker(self):
        r = score("Ciao ragazzi, bentornati sul canale")
        self.assertEqual(r["flags"], ["Greeting. Nobody came to the feed to be greeted."])
        self.assertEqual(r["verdict"], "WEAK")

    def test_a_video_preamble_is_a_dealbreaker(self):
        r = score("In questo video ti spiego come scrivo i contratti")
        self.assertEqual(r["flags"], ["Video preamble. Delete it and open on the payoff."])
        self.assertEqual(r["verdict"], "WEAK")


if __name__ == "__main__":
    unittest.main()
