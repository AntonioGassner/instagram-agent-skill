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


UMANO = (
    "Ho perso 18.000 euro a marzo. Ahi.\n"
    "Un cliente, una clausola mancante, e io non l'ho vista arrivare finché Dana della "
    "Northwind ha firmato il lavoro il 14 e poi è sparita per tre settimane, mentre le "
    "mandavo quattro email.\n"
    "Sono quasi sicuro che le abbia lette tutte.\n"
    "Così ho riscritto il mio contratto. Ora sono due pagine, non nove, e la prima riga dice "
    "pagamento alla consegna.\n"
    "Se vuoi, te lo mando: scrivimi e ti giro il mio modello.\n"
)


class ItalianDrafts(unittest.TestCase):

    def test_a_direct_concrete_italian_draft_passes(self):
        r = panel(UMANO)
        self.assertEqual(check_scores(r), {"BURSTINESS": 100, "SPECIFICITY": 84.1,
                                           "SLOP DENSITY": 100, "FINGERPRINT": 100,
                                           "VOICE": 87.8})
        self.assertEqual(r["human_score"], 90.3)
        self.assertEqual(r["verdict"], "PASS")

    def test_an_abstract_third_person_italian_draft_with_even_sentences_is_flagged(self):
        r = panel("La crescita di un progetto richiede una strategia chiara e una visione "
                  "condivisa da tutto il gruppo.\n"
                  "Ogni creatore deve trovare un equilibrio tra la qualità dei contenuti e la "
                  "costanza nella pubblicazione.\n"
                  "Il pubblico apprezza la coerenza del messaggio e la cura per i dettagli di "
                  "ogni singolo contenuto.\n"
                  "Una comunicazione efficace costruisce nel tempo relazioni durature con le "
                  "persone giuste per il progetto.\n"
                  "Il successo nasce dalla dedizione quotidiana e dalla capacità di adattarsi a "
                  "ogni cambiamento del mercato.\n")
        self.assertEqual(check_scores(r), {"BURSTINESS": 0, "SPECIFICITY": 0,
                                           "SLOP DENSITY": 100, "FINGERPRINT": 100,
                                           "VOICE": 46.2})
        self.assertEqual(r["checks"]["VOICE"]["detail"],
                         "0.0 personal pronouns per 100 words, 0 structural tell(s)")
        self.assertEqual(r["human_score"], 29.5)
        self.assertEqual(r["verdict"], "FLAGGED")

    def test_slop_density_counts_italian_stock_terms_and_not_english_ones(self):
        # 23 words; "hack" is an English stock word, and a loanword here.
        r = panel("Nell'era digitale, ogni dettaglio del profilo è cruciale. Una strategia a "
                  "360 gradi è fondamentale per crescere davvero. Il mio hack? Lo scrivo prima.\n")
        self.assertEqual(r["checks"]["SLOP DENSITY"],
                         {"score": 0, "detail": "4 stock terms, 17.4 per 100 words (a 360 gradi, "
                                                "cruciale, fondamentale, nell'era digitale)"})

    def test_slop_density_counts_italian_stock_terms_typed_with_a_curly_apostrophe(self):
        # A phone keyboard turns the elision apostrophe into ’; the term is the same.
        r = panel("Nell’era digitale, ogni dettaglio del profilo conta. Una strategia "
                  "all’avanguardia serve per crescere davvero. Lo scrivo prima di girare.\n")
        self.assertEqual(r["checks"]["SLOP DENSITY"]["detail"],
                         "2 stock terms, 9.5 per 100 words (all'avanguardia, nell'era digitale)")

    def test_the_panel_says_which_language_it_scored(self):
        self.assertEqual(panel(UMANO)["lang"], "it")
        self.assertEqual(panel(HUMAN)["lang"], "en")

    def test_lang_overrides_the_language_worked_out_from_the_text(self):
        as_english = run_json("ig-human/detect.py", "-", "--lang", "en", stdin=UMANO)
        self.assertEqual(as_english["lang"], "en")
        self.assertEqual(as_english["checks"]["VOICE"]["detail"],
                         "0.0 contractions, 0.0 personal pronouns per 100 words, "
                         "0 structural tell(s)")
        self.assertEqual(run_json("ig-human/detect.py", "-", "--lang", "it", stdin=HUMAN)["lang"],
                         "it")

    def test_words_with_accented_letters_are_counted_whole(self):
        # 25 words, "è" and "È" among them, and one number.
        r = panel("Perché è così difficile? Più clienti, più città, più lavoro. È già tardi. "
                  "Però c'è ancora un mese, e lunedì 12 riparto da capo con calma.\n")
        self.assertEqual(r["checks"]["SPECIFICITY"]["detail"],
                         "1 concrete markers, 4.0 per 100 words (want 4+)")

    def test_euros_italian_numbers_and_accented_names_are_concrete(self):
        # 30 words; "18.000", "€2.400", "2,5" and "Niccolò" are four markers.
        r = panel("A marzo ho perso 18.000 euro con un solo cliente. Il preventivo diceva "
                  "€2.400 al mese, la consegna era in 2,5 settimane e Niccolò aveva firmato "
                  "tutto senza leggere la clausola sul pagamento.\n")
        self.assertEqual(r["checks"]["SPECIFICITY"]["detail"],
                         "4 concrete markers, 13.3 per 100 words (want 4+)")

    def test_a_dot_inside_a_number_does_not_end_a_sentence(self):
        # Six sentences: "Ahi." is too short to count, and "18.000" is one number.
        self.assertEqual(panel(UMANO)["checks"]["BURSTINESS"]["detail"],
                         "variation 0.71 across 6 sentences (want 0.55+)")

    def test_italian_voice_counts_italian_person_and_no_contractions(self):
        # 78 words; "io", "mio", "te", "ti", "mio" are first and second person.
        voice = panel(UMANO)["checks"]["VOICE"]
        self.assertEqual(voice["detail"],
                         "6.4 personal pronouns per 100 words, 0 structural tell(s)")
        self.assertEqual(voice["score"], 87.8)

    def test_italian_voice_counts_italian_structural_tells(self):
        r = panel("In questo video ti mostro come ho alzato i prezzi del mio studio senza "
                  "perdere clienti.\n"
                  "Il risultato?\n"
                  "Ho chiuso marzo con 18.000 euro, il doppio dell'anno scorso.\n"
                  "Non si tratta di soldi. Si tratta di fiducia.\n"
                  "Seguimi per altri contenuti come questo.\n")
        # The preamble counts twice, "in questo video" and "ti mostro come", as the
        # English one does.
        self.assertTrue(r["checks"]["VOICE"]["detail"].endswith(
            "5 structural tell(s) [isnt-about, the-result, in-this-video, follow-bait]"),
            r["checks"]["VOICE"]["detail"])


if __name__ == "__main__":
    unittest.main()
