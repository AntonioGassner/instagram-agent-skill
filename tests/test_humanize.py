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


class ItalianDrafts(unittest.TestCase):

    def test_an_italian_stock_opener_is_replaced_keeping_its_capital(self):
        r = humanize("Nell'era digitale, ogni brand ha bisogno di un piano per i contenuti.\n")
        self.assertEqual(r["text"], "Oggi, ogni brand ha bisogno di un piano per i contenuti.\n")
        self.assertEqual(r["lang"], "it")
        self.assertEqual(r["report"]["lexical"], [
            {"find": "nell'era digitale", "replace": "oggi", "count": 1, "family": "openers"}])

    def test_an_accented_word_after_a_deleted_opener_gets_its_capital(self):
        r = humanize("Senza ulteriori indugi, è il momento di alzare i prezzi. Io l'ho fatto a "
                     "marzo.\n")
        self.assertEqual(r["text"], "È il momento di alzare i prezzi. Io l'ho fatto a marzo.\n")

    def test_replacements_agree_in_gender_and_number(self):
        r = humanize("È stata una vera e propria svolta per il mio studio. I dati sono "
                     "fondamentali, il momento è cruciale e le scelte sono cruciali.\n"
                     "Abbiamo fatto dei veri e propri errori, e delle vere e proprie scoperte.\n")
        self.assertEqual(r["text"], "È stata una vera svolta per il mio studio. I dati sono "
                                    "importanti, il momento è importante e le scelte sono "
                                    "importanti.\n"
                                    "Abbiamo fatto dei veri errori, e delle vere scoperte.\n")

    def test_an_entry_that_cannot_agree_by_a_fixed_swap_is_flagged_not_replaced(self):
        # "completo" would have to agree with "strategia", and "fondamentale" inside the
        # flagged phrase is left alone too.
        draft = "Serve una strategia a 360 gradi. La costanza è di fondamentale importanza.\n"
        r = humanize(draft)
        self.assertEqual(r["text"], draft)
        self.assertEqual(r["report"]["lexical"], [])
        self.assertEqual(r["report"]["structures"], [
            {"name": "\"di fondamentale importanza\"", "count": 1,
             "fix": "Rewrite by hand: use importante or importanti to agree with the noun."},
            {"name": "\"a 360 gradi\"", "count": 1,
             "fix": "Rewrite by hand: say what it covers, or use completo, completa, completi "
                    "or complete to agree with the noun."},
        ])

    def test_an_entry_with_a_gap_keeps_the_words_in_the_gap(self):
        r = humanize("Porta il tuo profilo Instagram al livello successivo con tre abitudini. "
                     "Poi sblocca il potenziale del tuo brand.\n")
        self.assertEqual(r["text"], "Migliora il tuo profilo Instagram con tre abitudini. "
                                    "Poi sfrutta il potenziale del tuo brand.\n")
        self.assertEqual([(h["find"], h["replace"]) for h in r["report"]["lexical"]], [
            ("porta … al livello successivo", "migliora …"),
            ("sblocca … potenziale", "sfrutta … potenziale"),
        ])

    def test_links_and_email_addresses_are_left_alone(self):
        r = humanize("Il punto è cruciale: leggi https://studio.it/cruciale-fondamentale "
                     "o scrivi a fondamentale@studio.it per il modello.\n")
        self.assertEqual(r["text"], "Il punto è importante: leggi "
                                    "https://studio.it/cruciale-fondamentale "
                                    "o scrivi a fondamentale@studio.it per il modello.\n")

    def test_a_draft_built_from_stock_phrases_is_cleaned_and_scores_higher(self):
        draft = ("In un mondo sempre più digitale, ogni creator ha bisogno di una strategia a "
                 "360 gradi.\n"
                 "Nell'era digitale la costanza è fondamentale e il primo secondo è cruciale.\n"
                 "È importante sottolineare che un vero e proprio piano editoriale porta il tuo "
                 "profilo al livello successivo.\n"
                 "Senza ulteriori indugi, scopriamo insieme come sbloccare il potenziale dei "
                 "tuoi reel.\n")
        clean = humanize(draft)["text"]
        self.assertEqual(clean, "Oggi, ogni creator ha bisogno di una strategia a 360 gradi.\n"
                                "Oggi la costanza è importante e il primo secondo è importante.\n"
                                "Un vero piano editoriale migliora il tuo profilo.\n"
                                "Vediamo come sfruttare il potenziale dei tuoi reel.\n")
        before = run_json("ig-human/detect.py", "-", stdin=draft)
        after = run_json("ig-human/detect.py", "-", stdin=clean)
        self.assertGreater(after["checks"]["SLOP DENSITY"]["score"],
                           before["checks"]["SLOP DENSITY"]["score"])
        self.assertGreater(after["human_score"], before["human_score"])

    def test_a_plain_italian_draft_comes_back_unchanged(self):
        draft = ("Ho perso 18.000 euro a marzo per una clausola mancante.\n"
                 "Il cliente ha firmato il lavoro il 14 e poi è sparito per tre settimane.\n"
                 "Così ho riscritto il contratto: due pagine, pagamento alla consegna.\n")
        r = humanize(draft)
        self.assertEqual(r["text"], draft)
        self.assertEqual(r["report"]["lexical"], [])

    def test_english_entries_leave_an_italian_draft_alone(self):
        # "hack" and "journey" are English stock words, and loanwords in Italian.
        draft = ("Il mio hack per i reel: scrivo il gancio prima di girare. "
                 "Il journey conta poco.\n")
        r = humanize(draft)
        self.assertEqual(r["text"], draft)
        self.assertEqual(r["report"]["lexical"], [])

    def test_lang_overrides_the_language_worked_out_from_the_text(self):
        draft = "Nell'era digitale, ogni brand ha bisogno di un piano per i contenuti.\n"
        r = run_json("ig-human/humanize.py", "-", "--lang", "en", stdin=draft)
        self.assertEqual(r["lang"], "en")
        self.assertEqual(r["text"], draft)


if __name__ == "__main__":
    unittest.main()
