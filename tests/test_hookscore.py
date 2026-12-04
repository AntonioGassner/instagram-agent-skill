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


class NamesInTheHook(unittest.TestCase):

    def test_a_capital_that_opens_a_sentence_is_not_a_name(self):
        r = score("Da 2 settimane ti fa male il ginocchio? Non sta passando.")
        self.assertEqual(r["checks"]["SPECIFICITY"],
                         {"score": 75, "detail": "1 concrete marker(s): 2 settimane"})

    def test_an_english_second_sentence_adds_no_name(self):
        # The hooks.json example for "contrarian". It counted the second "You" as a
        # name and scored 76.5 STRONG before the fix.
        r = score("You do not need a niche. You need one person you can name.")
        self.assertEqual(check_scores(r), {"LENGTH": 89, "SPECIFICITY": 15, "STAKES": 70,
                                           "FRONTLOAD": 70, "ADDRESS": 100})
        self.assertEqual(r["score"], 47.3)
        self.assertEqual(r["verdict"], "WEAK")

    def test_a_capital_after_a_closing_quote_is_not_a_name(self):
        # The hooks.json example for "objection": "Fine" and "Here" open sentences.
        # It counted "Fine" as a name and scored 64.3 OK before this fix.
        r = score("\"I don't want to be on camera.\" Fine. Here is the faceless version "
                  "that still sells.")
        self.assertEqual(r["checks"]["SPECIFICITY"],
                         {"score": 15, "detail": "0 concrete marker(s) - no number, no name, "
                                                 "nothing checkable"})
        self.assertEqual(r["score"], 45.5)
        self.assertEqual(r["verdict"], "WEAK")

    def test_a_capital_after_a_sentence_end_and_two_spaces_is_not_a_name(self):
        r = score("Ho visto Marco ieri.  Poi Luca.")
        self.assertEqual(r["checks"]["SPECIFICITY"],
                         {"score": 100, "detail": "2 concrete marker(s): Luca, Marco"})

    def test_a_capital_in_the_middle_of_a_sentence_is_a_name(self):
        r = score("My knee hurts. I sent Sarah the wrong scan.")
        self.assertEqual(r["checks"]["SPECIFICITY"],
                         {"score": 75, "detail": "1 concrete marker(s): Sarah"})


class LanguageOfTheHook(unittest.TestCase):

    def test_an_italian_number_word_is_not_a_number_in_english(self):
        r = score("The rent is due")
        self.assertEqual(r["checks"]["SPECIFICITY"],
                         {"score": 75, "detail": "1 concrete marker(s): rent"})

    def test_an_italian_number_word_is_a_number_in_italian(self):
        r = score("Due errori che fai")
        self.assertEqual(r["checks"]["SPECIFICITY"],
                         {"score": 75, "detail": "1 concrete marker(s): due"})

    def test_an_english_word_is_not_a_stake_in_italian(self):
        # "free" puts something on the line in English only; "gratis" is the Italian.
        r = score("Il corso free che uso da un anno")
        self.assertEqual(r["checks"]["STAKES"],
                         {"score": 20, "detail": "0 tension marker(s) - nothing is at stake "
                                                 "in this line"})

    def test_lang_overrides_the_language_worked_out_from_the_hook(self):
        r = run_json("ig-reel/hookscore.py", "--hook", "Fermati.", "--lang", "en")
        self.assertEqual(r["checks"]["ADDRESS"],
                         {"score": 35, "detail": "third person, nobody in the room"})


class ItalianImperatives(unittest.TestCase):

    def test_an_imperative_with_an_attached_pronoun_speaks_to_the_viewer(self):
        r = score("Salvalo prima di girare.")
        self.assertEqual(r["checks"]["ADDRESS"],
                         {"score": 90, "detail": "imperative opener (\"salvalo\")"})

    def test_the_hooks_named_in_the_issue_speak_to_the_viewer(self):
        for hook, verb in [("Fermati.", "fermati"),
                           ("Scendi le scale di lato.", "scendi"),
                           ("Mandalo a chi corre ogni mattina.", "mandalo")]:
            with self.subTest(hook=hook):
                self.assertEqual(score(hook)["checks"]["ADDRESS"],
                                 {"score": 90, "detail": f"imperative opener (\"{verb}\")"})

    def test_an_imperative_opening_a_later_sentence_speaks_to_the_viewer(self):
        r = score("La rampa sembra facile. Guardala bene.")
        self.assertEqual(r["checks"]["ADDRESS"],
                         {"score": 90, "detail": "imperative opener (\"guardala\")"})

    def test_a_negation_before_a_finite_verb_is_not_an_imperative(self):
        for hook in ["Il ginocchio fa male da due settimane. Non passa.",
                     "Il ginocchio fa male. Mai successo prima.",
                     "Non sta passando."]:
            with self.subTest(hook=hook):
                self.assertEqual(score(hook)["checks"]["ADDRESS"],
                                 {"score": 35, "detail": "third person, nobody in the room"})

    def test_a_negation_before_an_infinitive_speaks_to_the_viewer(self):
        for hook, word in [("Il ginocchio fa male. Mai usare il ghiaccio.", "mai"),
                           ("Non lo fare.", "non"),
                           ("Non farlo prima di girare.", "non")]:
            with self.subTest(hook=hook):
                self.assertEqual(score(hook)["checks"]["ADDRESS"],
                                 {"score": 90, "detail": f"imperative opener (\"{word}\")"})

    def test_an_italian_hook_in_the_third_person_speaks_to_nobody(self):
        r = score("Il ginocchio fa male da due settimane. Il medico dice di aspettare.")
        self.assertEqual(r["checks"]["ADDRESS"],
                         {"score": 35, "detail": "third person, nobody in the room"})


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
