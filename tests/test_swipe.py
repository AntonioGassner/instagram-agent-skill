import json
import os
import tempfile
import unittest

from tool import ROOT, run_json

BATCH = (
    "account\tfollowers\tmedian\tviews\thook\n"
    "@big\t2,000,000\t500000\t400,000\tthe fastest way to grow on Instagram\n"
    "@small\t4000\t1200\t400000\tnobody tells you your first 30 reels flop\n"
    "@mid\t48000\t11000\t66000\tI lost $18,000 on one missing contract\n"
    "@mid\t48000\t11000\t22000\tmy morning routine\n"
    "@nobase\t\t\t9000\tsteal this caption template\n"
)

def swipe(tsv):
    return run_json("ig-viral/swipe.py", "-", stdin=tsv)


def hooks_batch(hooks):
    """A batch of hooks with views and nothing else, kept in the order given."""
    return swipe("views\thook\n" + "".join(f"1000\t{h}\n" for h in hooks))


def ranking(result):
    return [(r["account"], r["outlier"], r["formula_id"], r["formula"]) for r in result["reels"]]


class EnglishBatches(unittest.TestCase):

    def test_reels_rank_by_multiple_over_the_account_median(self):
        a = swipe(BATCH + "@noviews\t1000\t500\t\tstop posting at 9am\n")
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
        a = swipe(BATCH)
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

    def test_every_example_in_hooks_json_is_named_as_before(self):
        with open(os.path.join(ROOT, "skills", "ig-reel", "hooks.json"), encoding="utf-8") as f:
            examples = [h["example"] for h in json.load(f)["hooks"]]
        a = hooks_batch(examples)
        self.assertEqual([r["formula_id"] for r in a["reels"]], [
            1, 2, 3, 4, 5, 6, None, None, 9, 10, None, None, 13,
            None, 15, 16, 17, 18, None, 20, 21, 22, 23, 24, 25, 26])


# Two hooks per formula, phrased the way an Italian creator says that shape.
ITALIAN_HOOKS = {
    1: ["18.000 € è quello che mi è costata una clausola mancante.",
        "Ho perso 3.000 euro con un solo cliente."],
    23: ["Il 33% dei diplomati non legge più un libro.",
         "L'80% dei creator smette entro sei mesi."],
    5: ["Per un preventivo ci mettevo cinque ore. Ora ci metto venti minuti.",
        "Prima mi servivano tre giorni per montare un reel. Adesso bastano due ore."],
    4: ["Questo tool da 12 € ha sostituito il montatore che pagavo 2.000 € al mese.",
        "Invece di pagare un montatore, uso un'app da 9 euro."],
    3: ["Nessuno ti dice che i primi 30 reel devono fare flop.",
        "Quello che nessuno ti ha mai detto sul lavoro da freelance."],
    15: ["I miei primi 47 reel facevano 300 visualizzazioni.",
         "Le mie prime 20 dirette non le ha guardate nessuno."],
    20: ["Non ti serve una nicchia. Ti serve una persona a cui pensare.",
         "Non hai bisogno di una telecamera da mille euro."],
    7: ["Stai sbagliando le caption, e non è colpa tua.",
        "Il più grande errore che fanno i nuovi creator."],
    9: ["Ruba questo follow-up in quattro righe.",
        "Copiate questo messaggio, mi ha portato tre clienti."],
    26: ["Il modo più veloce per sentirti sicuro è costruire prove che non puoi contestare.",
         "L'unico modo per crescere quest'anno è rispondere a ogni commento."],
    25: ["C'era un creator che ha fatto un milione di iscritti in un mese.",
         "Una mia cliente ha raddoppiato il fatturato in tre mesi."],
    24: ["Questa è la nuova Sony compatta, e sistema l'unica cosa che odiavo.",
         "Ecco il mio nuovo microfono."],
    18: ["Guarda cosa succede quando incollo la caption di un concorrente qui dentro.",
         "Fammi vedere cosa fa questo prompt."],
    17: ["Caroselli contro reel: li ho provati entrambi per 90 giorni e non c'è partita.",
         "La differenza tra chi cresce e chi resta fermo è una sola."],
    8: ["Ho passato sei anni a vendere contratti in agenzia. Ecco cosa non dicevamo mai.",
        "Ho lavorato 10 anni in banca, e questo ai clienti non lo dicevamo."],
    6: ["Ho pubblicato un reel al giorno per 60 giorni. Ecco i numeri veri.",
        "Ho provato a postare alle 7 per 30 giorni."],
    16: ["Come faccio a postare con costanza senza odiarlo?",
         "«Quanto devo far pagare un reel?» Me lo chiedono ogni settimana."],
    12: ["«Non voglio metterci la faccia.» Va bene. Ecco la versione senza volto che vende lo stesso.",
         "\"Non ho tempo per i reel.\" D'accordo, ecco la versione da dieci minuti."],
    10: ["Se i tuoi reel fanno visualizzazioni ma zero follower, i prossimi 40 secondi lo risolvono.",
         "Se hai meno di mille follower, guarda questo prima di postare."],
    2: ["Smetti di postare tre volte al giorno. Pubblica due volte e rispondi a ogni commento.",
        "Non comprare un'altra luce finché non hai sistemato l'audio."],
    13: ["Questo era il mio profilo a marzo. Questo è adesso.",
         "Il mio feed prima e dopo aver cambiato una sola cosa."],
    19: ["Il ritaglio della griglia cambia dal 15 gennaio. Sistema le copertine adesso.",
         "Sistema le copertine prima che Instagram cambi la griglia."],
    21: ["Ed è lì che il cliente ha chiesto i soldi indietro.",
         "E a quel punto mi ha chiesto il rimborso."],
    22: ["I bravi ragazzi arrivano primi.",
         "Postare tutti i giorni è sopravvalutato."],
    11: ["5 modifiche alla caption che raddoppiano i salvataggi. La numero 4 la usano in pochi.",
         "Cinque abitudini che ti fanno perdere follower."],
    14: ["Fotografi, questa è la pagina prezzi che state evitando.",
         "Tutti i freelance che fanno pagare a ore: questo è per voi."],
}


class ItalianBatches(unittest.TestCase):

    def test_each_italian_hook_is_named_after_its_formula(self):
        hooks = [(fid, h) for fid, pair in ITALIAN_HOOKS.items() for h in pair]
        a = hooks_batch([h for _, h in hooks])
        for (fid, hook), reel in zip(hooks, a["reels"]):
            with self.subTest(hook=hook):
                self.assertEqual(reel["formula_id"], fid)

    def test_an_italian_hook_with_no_formula_stays_unclassified(self):
        a = hooks_batch(["La mia routine del mattino.",
                         "Una giornata in studio con me.",
                         "Oggi vi porto con me al mercato di Porta Palazzo.",
                         "Il mio setup per montare i video.",
                         "Mai avrei pensato di arrivare a diecimila follower.",
                         "C'è un motivo se i tuoi reel non funzionano."])
        self.assertEqual([r["formula"] for r in a["reels"]], ["unclassified"] * 6)
        self.assertEqual(a["unclassified"], 6)

    def test_an_italian_file_is_named_counted_whole_and_written_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            tsv, md = os.path.join(tmp, "raccolti.tsv"), os.path.join(tmp, "swipe.md")
            with open(tsv, "w", encoding="utf-8") as f:
                f.write("account\tfollowers\tmedian\tviews\thook\n"
                        "@caffè.niccolò\t9000\t2000\t50000\tPerché è così difficile restare costanti?\n"
                        "@città\t30000\t10000\t20000\tNessuno ti dice che l'ansia è normale.\n")
            a = run_json("ig-viral/swipe.py", tsv, "--out", md)
            with open(md, encoding="utf-8") as f:
                written = f.read()
        self.assertEqual([(r["account"], r["formula_id"], r["words"]) for r in a["reels"]], [
            ("@caffè.niccolò", 16, 6), ("@città", 3, 7)])
        self.assertIn("## 25.0x  The Verbatim Question  (@caffè.niccolò)\n", written)
        self.assertIn('- hook: "Perché è così difficile restare costanti?"\n', written)
        self.assertIn("- hook: \"Nessuno ti dice che l'ansia è normale.\"\n", written)


if __name__ == "__main__":
    unittest.main()
