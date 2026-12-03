import unittest

from tool import run_json


def lint(caption, keywords=None):
    args = ["--keywords", keywords] if keywords else []
    return run_json("ig-caption/caption.py", "-", *args, stdin=caption)


def statuses(result):
    return {c["check"]: c["status"] for c in result["checks"]}


def detail(result, check):
    return next(c["detail"] for c in result["checks"] if c["check"] == check)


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


class ItalianCaptions(unittest.TestCase):

    def test_each_italian_ask_is_recognised_under_its_kind(self):
        examples = [
            ("Commenta GUIDA e te la mando.", "comment a keyword"),
            ("Commentate «GUIDA» qui sotto.", "comment a keyword"),
            ("Scrivi GUIDA nei commenti.", "comment a keyword"),
            ("Scrivete \"GUIDA\" nei commenti.", "comment a keyword"),
            ("Scrivimi in DM.", "DM me"),
            ("Mandami un messaggio.", "DM me"),
            ("Scrivetemi in privato.", "DM me"),
            ("Salva questo post.", "save this"),
            ("Salvalo per dopo.", "save this"),
            ("Salvatela.", "save this"),
            ("Condividilo con il tuo socio.", "share this"),
            ("Mandalo a chi ne ha bisogno.", "share this"),
            ("Mandatelo alla vostra commercialista.", "share this"),
            ("Seguimi per altri contratti.", "follow"),
            ("Seguitemi.", "follow"),
            ("Segui la pagina.", "follow"),
            ("Il modello è al link in bio.", "link in bio"),
            ("Il modello è al link nella bio.", "link in bio"),
            ("Scorri fino all'ultima slide.", "swipe or tap"),
            ("Scorrete.", "swipe or tap"),
            ("Dimmi quale hai firmato.", "answer a question"),
            ("Fammi sapere.", "answer a question"),
            ("Ditemi come lo gestite voi.", "answer a question"),
            ("Fatemi sapere.", "answer a question"),
        ]
        for ask, kind in examples:
            with self.subTest(ask=ask):
                self.assertEqual(lint("Ho perso un cliente per una clausola. " + ask)["asks"],
                                 [kind])

    def test_plural_and_reflexive_save_and_share_asks_are_recognised(self):
        examples = [
            ("Salva questi 5 errori.", "save this"),
            ("Salvate queste tre frasi.", "save this"),
            ("Salvati questo post per dopo.", "save this"),
            ("Salvatevi questa guida.", "save this"),
            ("Condividi queste idee con il tuo socio.", "share this"),
            ("Condividete questi consigli.", "share this"),
        ]
        for ask, kind in examples:
            with self.subTest(ask=ask):
                self.assertEqual(lint("Ho perso un cliente per una clausola. " + ask)["asks"],
                                 [kind])

    def test_a_past_participle_of_salvare_is_not_a_save_ask(self):
        self.assertEqual(lint("I file salvati nel cloud non bastano.")["asks"], [])

    def test_an_italian_caption_with_one_ask_passes_the_ask_check(self):
        r = lint("Ho perso 18.000 € per una clausola mancante nel contratto.\n\n"
                 "Ecco la clausola che aggiungo ora, parola per parola.\n\n"
                 "Salva questo post per il prossimo preventivo.\n")
        self.assertEqual(statuses(r)["ONE ASK"], "PASS")
        self.assertEqual(detail(r, "ONE ASK"), "one call to action: save this")

    def test_an_italian_caption_with_three_asks_is_warned(self):
        r = lint("Ho perso 18.000 € per una clausola mancante nel contratto.\n\n"
                 "Salva questo post, seguimi e scrivimi in DM.\n")
        self.assertEqual(statuses(r)["ONE ASK"], "WARN")
        self.assertEqual(detail(r, "ONE ASK"),
                         "3 asks (DM me, save this, follow). Two asks is the same as none")

    def test_a_hashtag_with_accented_letters_is_read_whole(self):
        r = lint("Il caffè che ordino da 10 anni.\n\n#caffè #città\n")
        self.assertEqual(r["hashtags"], ["#caffè", "#città"])
        self.assertEqual(detail(r, "TAG PLACEMENT"),
                         "a hashtag is inside the visible window, spending feed space on a label")

    def test_a_mention_next_to_accented_text_is_read_whole(self):
        r = lint("Il caffè più buono di Roma lo fa @giò.barista, perché tosta da sé.\n")
        self.assertEqual(r["mentions"], ["@giò.barista"])

    def test_generic_italian_hashtags_are_filler(self):
        r = lint("Ho perso 18.000 € per una clausola mancante.\n\n"
                 "#perte #neiperte #virale #tendenza #contratti\n")
        self.assertEqual(statuses(r)["HASHTAGS"], "WARN")
        self.assertEqual(detail(r, "HASHTAGS"),
                         "5 tags, at the cap, and 4 of them generic. Spend the five on topics")

    def test_a_link_on_an_italian_or_european_domain_is_a_dead_link(self):
        r = lint("Il modello è su miosito.it/contratto e il bando su progetto.eu/bando\n")
        self.assertEqual(r["links"], ["miosito.it/contratto", "progetto.eu/bando"])
        self.assertEqual(statuses(r)["LINKS"], "WARN")

    def test_a_euro_amount_or_an_italian_number_in_the_window_is_concrete(self):
        for hook in ["ho perso €50 per una clausola mancante",
                     "ho perso 50 € per una clausola mancante",
                     "ho perso 18.000 euro per una clausola mancante",
                     "ho perso 1.250,50 per una clausola mancante"]:
            with self.subTest(hook=hook):
                r = lint(hook + "\n")
                self.assertEqual(detail(r, "HOOK IS CONCRETE"),
                                 "1 number(s) or name(s) in the visible window")

    def test_a_name_with_accented_letters_in_the_window_is_concrete(self):
        r = lint("la clausola che mi ha salvato l'ha scritta Niccolò\n")
        self.assertEqual(detail(r, "HOOK IS CONCRETE"),
                         "1 number(s) or name(s) in the visible window")

    def test_keywords_with_accented_letters_are_found_whatever_their_case(self):
        r = lint("Il CAFFÈ più buono della città.\n", keywords="caffè,CITTÀ")
        self.assertEqual(statuses(r)["SEARCH TERMS"], "PASS")
        self.assertEqual(detail(r, "SEARCH TERMS"), "2/2 present, 2 in the visible window")


if __name__ == "__main__":
    unittest.main()
