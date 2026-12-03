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

    def test_an_italian_connective_left_after_an_em_dash_starts_a_new_sentence(self):
        cases = {
            "Il prezzo conta — inoltre, dice quanto vale il tuo lavoro.\n":
                "Il prezzo conta. Inoltre, dice quanto vale il tuo lavoro.\n",
            "Il prezzo conta — pertanto, alzalo a gennaio.\n":
                "Il prezzo conta. Quindi, alzalo a gennaio.\n",
            "Il cliente è sparito — comunque, il contratto mi ha protetto.\n":
                "Il cliente è sparito. Comunque, il contratto mi ha protetto.\n",
        }
        for draft, clean in cases.items():
            with self.subTest(draft):
                self.assertEqual(humanize(draft)["text"], clean)

    def test_lang_overrides_the_language_worked_out_from_the_text(self):
        draft = "Nell'era digitale, ogni brand ha bisogno di un piano per i contenuti.\n"
        r = run_json("ig-human/humanize.py", "-", "--lang", "en", stdin=draft)
        self.assertEqual(r["lang"], "en")
        self.assertEqual(r["text"], draft)


def flags(draft, *args):
    r = run_json("ig-human/humanize.py", "-", *args, stdin=draft)
    return [(f["name"], f["count"]) for f in r["report"]["structures"]]


class ItalianStructuralTells(unittest.TestCase):

    def test_not_just_x_its_y_is_flagged_with_its_fix_and_left_as_written(self):
        draft = ("Il mio studio non è solo un posto dove lavoro, è il posto dove ho imparato "
                 "a dire di no.\n")
        r = humanize(draft)
        self.assertEqual(r["text"], draft)
        self.assertEqual(r["report"]["structures"], [
            {"name": "\"Non è solo X, è Y\"", "count": 1,
             "fix": "Say the one thing you actually mean. Delete the setup half."}])

    def test_each_italian_form_is_flagged_once(self):
        lines = {
            "Non si tratta solo di soldi, ma di tempo che non torna indietro.":
                "\"Non è solo X, è Y\"",
            "Questo metodo non solo fa risparmiare tempo ma anche soldi ogni mese.":
                "\"Non solo X ma anche Y\"",
            "Non si tratta di prezzo. Si tratta di fiducia tra te e il cliente.":
                "\"Non si tratta di X. Si tratta di Y.\"",
            "Ho alzato i prezzi a marzo.\nIl risultato?\nHo perso un cliente su dieci.":
                "One-word rhetorical question line",
            "Ho girato cento reel in un anno, ed ecco cos'ho imparato sui primi secondi.":
                "\"Ecco cosa ho imparato\"",
            "Il mio metodo per scrivere i reel è semplice, veloce e gratuito.":
                "Rule-of-three triad",
            "In quanto intelligenza artificiale, non posso avere preferenze sui tuoi reel.":
                "Model self-reference",
            "In sintesi: i reel brevi hanno funzionato meglio di quelli lunghi.":
                "Essay-closer opener",
            "Ho smesso di pubblicare ogni giorno e i numeri sono saliti. Che ne pensate?":
                "Reflex engagement bait",
            "Aspetta, non scorrere: questo errore ti costa clienti ogni settimana.":
                "\"Smetti di scrollare\" opener",
            "Oggi ti faccio vedere come scrivo un gancio in dieci minuti.":
                "Video preamble (\"in questo video ti mostro\")",
            "Tagga qualcuno che rimanda sempre il primo reel.":
                "Reflex follow or tag bait",
            "Doppio tap se anche tu scrivi i caption alle due di notte.":
                "Reflex follow or tag bait",
        }
        for line, name in lines.items():
            with self.subTest(line):
                self.assertEqual(flags(line + "\n"), [(name, 1)])

    def test_non_solo_in_passing_and_a_real_question_are_not_flagged(self):
        self.assertEqual(flags("Non solo io la penso così: lo dice anche il mio commercialista.\n"
                               "Ma quanto deve costare un reel girato in studio, secondo te?\n"
                               "Qual è il risultato che vuoi ottenere entro giugno?\n"), [])

    def test_italian_forms_apply_only_to_text_scored_as_italian(self):
        draft = "Non si tratta di prezzo. Si tratta di fiducia.\nTagga qualcuno che lo deve sentire.\n"
        self.assertEqual(len(flags(draft)), 2)
        self.assertEqual(flags(draft, "--lang", "en"), [])

    def test_tells_that_match_no_words_are_flagged_on_italian_text(self):
        draft = ("Quest'anno ho cambiato tre cose nel mio lavoro da freelance:\n"
                 "✅ prezzi più alti\n"
                 "✅ meno clienti\n"
                 "✅ contratti di due pagine\n"
                 "Il mio consiglio per il prossimo anno? VENDI PIÙ CARO 🔥\n"
                 "#reel #instagram #creator #consigli #crescita\n")
        self.assertEqual(flags(draft), [
            ("Rocket / fire / bulb / sparkle / dart emoji", 1),
            ("Hashtag wall (5+)", 1),
            ("Emoji bullet list", 3),
            ("Three or more shouted words in a row", 1),
        ])

    def test_even_italian_sentence_lengths_are_flagged(self):
        # 6, 6, 7 and 7 words.
        self.assertEqual(flags("Ho scritto quattro caption nuove oggi. Ho pubblicato ognuna "
                               "prima di pranzo. Ho contato i salvataggi di ogni post. Ho "
                               "tenuto le due che andavano meglio.\n"),
                         [("Uniform sentence length (variation 0.08)", 4)])


if __name__ == "__main__":
    unittest.main()
