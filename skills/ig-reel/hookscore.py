#!/usr/bin/env python3
"""
hookscore.py - score the first line of a Reel on the five things strong hooks
have in common, and rank a batch of them against each other.

What this is:  five local heuristics, computed on your machine from the text
alone. They measure properties that hooks which hold attention tend to share -
a length you can say in under three seconds, a concrete marker, something at stake,
the payload at the front rather than the back, and a viewer to aim it at.

What this is NOT:  a view predictor. It was tested against 74 real short-form
hooks, transcribed from the first three seconds of the top eight and bottom
eight performers on five channels. Separating a real hook from a deliberately
bad one it does well: AUC 0.83, and 9 of 10 written-to-be-bad hooks scored
below the real median. Separating a good creator's hits from that same
creator's misses it barely does at all: AUC 0.56, where 0.50 is a coin flip.

So use it for what it measured well. It catches greetings, preambles, hooks
with nothing concrete in them and hooks that take five seconds to say. It will
not tell you which of two decent hooks will travel, and nothing that reads text
can, because that is decided by your face, your edit, your audio and who
Instagram shows it to. Trust the retention graph over this script.

Each check returns 0 to 100. Higher is better.

Usage
  python3 hookscore.py hooks.txt              # one hook per line, ranked
  python3 hookscore.py --hook "I lost $18,000 on one missing contract."
  pbpaste | python3 hookscore.py -
  python3 hookscore.py hooks.txt --json
  python3 hookscore.py hooks.txt --lang it    # read as Italian, not worked out
"""

import argparse
import json
import re
import statistics
import sys

# Italian port: every list below holds Italian next to English, and accented
# letters and the euro sign count as part of a word.
WORD_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9$€%'’-]+")
NUMBER_RE = re.compile(
    r"[$€]\s?\d[\d,]*(?:\.\d+)?"                     # money, whole
    r"|\b\d[\d,]*(?:\.\d+)?\s?"                      # a figure, with or
    r"(?:%|k\b|x\b|hrs?\b|hours?\b|mins?\b|minutes?\b"  # without a unit
    r"|days?\b|weeks?\b|months?\b|years?\b"
    r"|€|euro\b|or[ae]\b|minut[oi]\b|giorn[oi]\b"    # Italian units
    r"|settiman[ae]\b|mes[ei]\b|ann[oi]\b)?",
    re.IGNORECASE)
PRICE_RE = re.compile(r"[$€]\s?\d|\d\s?(?:€|euro\b)", re.IGNORECASE)
# A capital that opens a sentence is only grammar, not a name.
PROPER_RE = re.compile(r"(?<![.!?…]\s)(?<!^)\b[A-ZÀ-Þ][a-zà-ÿ]{2,}\b")
# What stands before a word that opens a sentence inside the hook: the end of the
# last one, a closing quote, any spaces, an opening quote ('on camera." Fine.').
AFTER_SENTENCE_END_RE = re.compile(r"[.!?…][\"'’”»)\]]*\s+[\"'‘“«(\[]*$")
# Italian elides articles and prepositions onto the next word: "l'errore",
# "dell'anno", "un'ora". The word to look up is the part after the apostrophe.
ELISION_RE = re.compile(r"^[a-zà-ÿ]{1,6}['’](?=[a-zà-ÿ0-9])")
SENTENCE_END_RE = re.compile(r"(?<=[.!?…])\s+")
HASHTAG_RE = re.compile(r"(?:^|\s)#\w+")
EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")

# Spoken hooks say their numbers out loud. "Zero dollars" and "twenty grand"
# are as concrete as "$0" and "$20,000", and counting only digits missed them.
# "one" and "first" are deliberately absent: they are filler far more often
# than they are a quantity.
SPOKEN_NUMBERS = {
    "en": {
        "zero", "two", "three", "four", "five", "six", "seven", "eight", "nine",
        "ten", "eleven", "twelve", "fifteen", "twenty", "thirty", "forty", "fifty",
        "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "million",
        "billion", "dozen", "half", "twice", "triple",
    },
    # "un/uno/una" are absent for the same reason as "one", and "sei" because it
    # is "you are" far more often than it is six.
    "it": {
        "due", "tre", "quattro", "cinque", "sette", "otto", "nove", "dieci",
        "undici", "dodici", "quindici", "venti", "trenta", "quaranta",
        "cinquanta", "sessanta", "settanta", "ottanta", "novanta", "cento",
        "mille", "mila", "milione", "milioni", "miliardo", "miliardi", "dozzina",
        "metà", "mezzo", "mezza", "doppio", "triplo",
    },
}
MONEY_WORDS = {
    "en": {
        "dollars", "dollar", "bucks", "grand", "percent", "cents",
        "millionaire", "billionaire", "revenue", "profit", "salary", "rent",
        "euro",
    },
    "it": {
        "euro", "dollari", "dollaro", "centesimi", "centesimo", "percento",
        "milionario", "miliardario", "fatturato", "ricavi", "profitto",
        "guadagno", "stipendio", "affitto",
    },
}

# Words that put something on the line. A hook with none of these is a
# statement; a hook with one is a reason to keep watching.
STAKES = {
    "en": {
        "stop", "never", "wrong", "mistake", "mistakes", "lost", "lose", "losing",
        "cost", "costs", "broke", "broken", "failed", "failure", "fail", "nobody",
        "no", "not", "don't", "dont", "doesn't", "didn't", "can't", "won't",
        "quit", "quitting", "fired", "deleted", "delete", "killed", "kills", "kill",
        "replaced", "replaces", "cut", "beat", "free", "paid", "charged", "hired",
        "saved", "first",
        "banned", "illegal", "worst", "hate", "hated", "wasted", "waste", "scam",
        "lie", "lied", "lying", "truth", "secret", "hidden", "stole", "stolen",
        "before", "until", "instead", "but", "except", "unless", "problem",
        "risk", "danger", "warning", "regret", "wish", "should", "shouldn't",
        "still", "already", "only", "without", "versus", "vs", "actually", "flop",
    },
    # In the same order as the English above. "stop", "no" and "vs" are said in
    # Italian too.
    "it": {
        "stop", "no", "vs",
        "smetti", "smettila", "smettete", "smettere", "smesso", "basta",
        "fermati", "mai",
        "sbagliato", "sbagliata", "sbagliati", "sbagli", "sbaglia", "sbagliando",
        "errore", "errori", "sbaglio",
        "perso", "persa", "persi", "perdi", "perde", "perdere", "perdendo",
        "costa", "costano", "costato", "costata", "costo",
        "rotto", "rotta", "rotti",
        "fallito", "fallita", "fallimento", "fallire", "fallisce", "flop",
        "nessuno", "non", "niente", "nulla",
        "mollare", "mollato", "mollo",
        "licenziato", "licenziata",
        "cancellato", "cancella", "eliminato", "elimina",
        "ucciso", "uccide", "uccidono",
        "sostituito", "sostituisce",
        "tagliato", "tagliati", "tagliare", "batte", "battuto",
        "gratis", "gratuito", "gratuita", "pagato", "pagata", "addebitato",
        "assunto", "assunta", "risparmiato", "risparmiati", "salvato",
        "primo", "prima",
        "bannato", "vietato", "vietata", "illegale", "peggiore", "peggio",
        "odio", "odiavo", "odiato",
        "sprecato", "sprecati", "spreco", "sprechi", "buttato", "buttati",
        "truffa", "fregatura",
        "bugia", "bugie", "mentito", "mentono", "verità",
        "segreto", "segreti", "nascosto", "nascosta", "nascosti",
        "rubato", "rubata",
        "finché", "fino", "invece", "anziché", "ma", "però", "tranne", "eccetto",
        "problema", "problemi",
        "rischio", "rischi", "rischia", "pericolo", "pericoloso",
        "attenzione", "occhio", "avviso",
        "rimpianto", "pentito", "pentirai", "rimpiango",
        "vorrei", "magari", "dovresti", "dovrei", "dovrebbe", "dovreste",
        "ancora", "già", "solo", "soltanto", "unico", "unica", "senza",
        "contro", "davvero", "veramente", "realmente", "realtà",
    },
}

# Openers that spend the first second saying nothing.
WEAK_OPENERS = {
    "en": [
        "so", "ok", "okay", "hey", "hi", "hello", "guys", "yo", "alright",
        "welcome", "today", "basically", "honestly", "look", "listen", "um",
        "just", "let", "lets", "let's", "i wanted", "i want", "one of",
        "have you", "did you", "do you", "are you", "in this", "in today",
        "the thing", "a lot", "there is", "there are", "this is", "it is",
        "as a", "when it", "if you've", "you know",
    ],
    # These are matched as prefixes of the first two words, so each one is long
    # enough not to be the start of an unrelated word.
    "it": [
        "ok", "okay", "hey",
        "allora", "dunque", "insomma", "ehi", "ciao", "salve",
        "buongiorno", "buonasera", "ragazzi", "va bene", "benvenut",
        "bentornat", "oggi", "praticamente", "in pratica", "onestamente",
        "sinceramente", "ascolta", "sentite", "ehm", "cioè", "semplicemente",
        "lasciami", "lasciate", "vi faccio", "ti faccio", "vi mostro",
        "ti mostro", "volevo", "voglio", "uno dei", "una delle",
        "hai mai", "avete mai", "sai che", "sapevi che", "lo sai", "sapete",
        "in questo", "in questa", "nel video", "nel reel", "la cosa",
        "un sacco", "c'è", "c’è", "ci sono", "questo è", "questa è", "è",
        "in quanto", "come un", "quando si",
    ],
}

# Imperatives that earn the front position.
IMPERATIVES = {
    "en": {
        "stop", "steal", "copy", "delete", "try", "watch", "read", "save",
        "use", "build", "make", "write", "send", "take", "start", "quit",
        "never", "always", "don't", "dont", "do", "put", "run", "check",
    },
    # "tu" and "voi" forms
    "it": {
        "stop",
        "smetti", "smettila", "smettete", "basta", "ruba", "rubate", "copia",
        "copiate", "cancella", "elimina", "prova", "provate", "guarda",
        "guardate", "leggi", "leggete", "salva", "salvate", "usa", "usate",
        "costruisci", "crea", "fai", "fate", "scrivi", "scrivete", "manda",
        "mandate", "invia", "prendi", "prendete", "inizia", "iniziate",
        "comincia", "molla", "mai", "sempre", "non", "metti", "mettete",
        "esegui", "controlla", "controllate", "verifica", "ferma", "fermate",
        "scendi", "scendete",
    },
}
# Italian attaches pronouns to the imperative: "salvalo", "fermati", "mandamelo".
CLITICS = ["mi", "ti", "ci", "vi", "lo", "la", "li", "le", "ne", "gli"] + [
    a + b for a in ("me", "te", "ce", "ve", "glie") for b in ("lo", "la", "li", "le", "ne")]
IMPERATIVE_FORMS = {
    "en": IMPERATIVES["en"],
    "it": IMPERATIVES["it"] | {v + c for v in IMPERATIVES["it"] for c in CLITICS},
}
# "non", "mai" and "sempre" give an order only before an infinitive ("Non farlo",
# "Mai usare il ghiaccio"). Before any other verb they describe someone else
# ("Non passa", "Mai successo"), and the hook stays in the third person.
BEFORE_INFINITIVE = {"non", "mai", "sempre"}
INFINITIVE_RE = re.compile(r"(?:are|ere|ire|rre|(?:ar|er|ir|rr)(?:%s))$" % "|".join(CLITICS))

# Who the line is aimed at: pronouns and possessives. Italian drops the subject
# pronoun, so an Italian line may speak to the viewer through its verb alone,
# which check_address reads from the imperative opening each sentence.
YOU_RE = {
    "en": re.compile(r"\b(you|your|you're|youre|yourself)\b"),
    "it": re.compile(r"\b(tu|te|ti|tuo|tua|tuoi|tue|voi|vi|vostro|vostra|vostri|vostre)\b"),
}
ME_RE = {
    "en": re.compile(r"\b(i|my|me|we|our)\b"),
    "it": re.compile(r"\b(io|mi|mio|mia|miei|mie|noi|nostro|nostra|nostri|nostre"
                     r"|ho|abbiamo)\b"),
}

# The language of a hook is worked out from its commonest function words, the
# same list as ig-human/detect.py, and each list above applies only to hooks in
# its own language. Words both languages use ("a", "in", "i", "come", "per",
# "no") are left out of both.
FUNCTION_WORDS = {
    "en": {"the", "and", "of", "to", "is", "are", "was", "were", "it", "that", "this",
           "with", "for", "on", "at", "by", "from", "you", "your", "my", "we", "our",
           "be", "have", "has", "had", "not", "but", "or", "if", "what", "they", "he",
           "she", "will", "would", "can", "just", "an"},
    "it": {"il", "lo", "la", "gli", "le", "un", "una", "uno", "di", "del", "dello",
           "della", "dei", "degli", "delle", "al", "allo", "alla", "ai", "agli", "alle",
           "da", "dal", "dalla", "nel", "nella", "nei", "nelle", "su", "sul", "sulla",
           "tra", "fra", "che", "e", "è", "non", "ma", "anche", "più", "perché", "questo",
           "questa", "sono", "hai", "abbiamo", "se", "mi", "ti", "ci", "si", "io", "tu",
           "noi", "voi", "mio", "tuo", "così"},
}

DEALBREAKERS = [
    (re.compile(r"(?i)^\s*(?:stop scrolling|don'?t scroll"
                r"|smetti di scrollare|non scrollare|ferma lo scroll|fermati un attimo)"),
     "Opens with \"stop scrolling\". Asking for attention proves you have not earned it."),
    (re.compile(r"(?i)\b(?:in (?:this|today'?s) (?:video|reel)|i'?m going to show you|i'?ll show you how"
                r"|in questo (?:video|reel)|nel (?:video|reel) di oggi"
                r"|oggi (?:vi|ti) (?:parlo|spiego|mostro|faccio vedere)"
                r"|(?:vi|ti) (?:mostro|spiego|faccio vedere) come)\b"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"(?i)^\s*(?:hey |hi |what'?s up |welcome "
                r"|(?:ciao|salve|buongiorno|buonasera|ehi|benvenut\w+|bentornat\w+)\b)"),
     "Greeting. Nobody came to the feed to be greeted."),
    (HASHTAG_RE,
     "Hashtag in the hook. Hashtags belong at the bottom of the caption, if anywhere."),
    (EMOJI_RE,
     "Emoji in the hook. On-screen text at hook size has room for words or for an emoji, not both."),
]


def clamp(n):
    return max(0.0, min(100.0, n))


def words(text):
    # "$18,000" is one word when it is spoken, so it is one word here too.
    # Italian writes it "18.000 €", with a dot.
    return WORD_RE.findall(re.sub(r"(?<=\d)[.,](?=\d)", "", text))


def languages(text):
    """The languages whose lists apply to the hook: the one with more function
    words in it, or both when neither has more ("Fermati." has none)."""
    w = [x.lower() for x in words(text)]
    it = sum(x in FUNCTION_WORDS["it"] for x in w)
    en = sum(x in FUNCTION_WORDS["en"] for x in w)
    if it == en:
        return ("en", "it")
    return ("it",) if it > en else ("en",)


def pick(table, langs):
    """The entries of a per-language list that apply to `langs`."""
    return [x for lang in langs for x in table[lang]]


LEXICON = {w for table in (STAKES, SPOKEN_NUMBERS, MONEY_WORDS, IMPERATIVES)
           for entries in table.values() for w in entries}


def lookup(token):
    """The form of a word to look up in the lists: lowercase, and without an
    elided Italian article in front ("l'errore" -> "errore")."""
    t = token.lower().strip("'’")
    if t in LEXICON:
        return t
    return ELISION_RE.sub("", t)


def check_length(text):
    """A hook has to land before the thumb moves. Roughly two seconds."""
    w = words(text)
    n = len(w)
    secs = n / 2.75                      # ~165 words per minute, spoken
    chars = len(text.strip())
    if 5 <= n <= 12:
        score = 100.0
    elif n < 5:
        score = clamp(100 - (5 - n) * 20)
    else:
        score = clamp(100 - (n - 12) * 11)
    if chars > 60:                       # two lines of big on-screen text
        score -= 12
    return clamp(score), f"{n} words, {chars} chars, ~{secs:.1f}s spoken (want 5-12 words)"


def check_specificity(text, langs):
    """One concrete thing beats three abstract ones."""
    nums = [n.strip() for n in NUMBER_RE.findall(text) if n.strip()]
    propers = {m.group() for m in PROPER_RE.finditer(text)
               if not AFTER_SENTENCE_END_RE.search(text[:m.start()])}
    low = [lookup(w) for w in words(text)]
    concrete = set(pick(SPOKEN_NUMBERS, langs) + pick(MONEY_WORDS, langs))
    spoken = [w for w in low if w in concrete]
    hits = len(nums) + len(propers) + len(spoken)
    score = 15.0 if hits == 0 else clamp(45 + hits * 30)
    found = ", ".join(nums[:2] + sorted(propers)[:2] + spoken[:2])
    return score, (f"{hits} concrete marker(s)" + (f": {found}" if found else
                   " - no number, no name, nothing checkable"))


def check_stakes(text, langs):
    """Tension, cost, negation. Something the viewer might lose."""
    w = [lookup(x) for x in words(text)]
    stakes = set(pick(STAKES, langs))
    hits = [x for x in w if x in stakes]
    markers = sorted(set(hits))
    if PRICE_RE.search(text):
        markers.append("a price")
    n = len(markers)
    score = {0: 20.0, 1: 70.0}.get(n, 100.0)
    detail = f"{n} tension marker(s)" + (f": {', '.join(markers[:4])}" if markers else
                                         " - nothing is at stake in this line")
    return clamp(score), detail


def check_frontload(text, langs):
    """The interesting word cannot be in position nine."""
    w = words(text)
    if not w:
        return 0.0, "empty"
    low = [x.lower().strip("'’") for x in w]
    opener = " ".join(low[:2])
    penalty = 0
    hit_opener = None
    for weak in pick(WEAK_OPENERS, langs):
        if opener.startswith(weak) or low[0] == weak:
            penalty, hit_opener = 30, weak
            break
    payload = None
    words_of_note = set(pick(STAKES, langs) + pick(SPOKEN_NUMBERS, langs)
                        + pick(MONEY_WORDS, langs))
    for i, token in enumerate(lookup(x) for x in w):
        if (token in words_of_note or NUMBER_RE.match(w[i]) or (i and PROPER_RE.match(w[i]))):
            payload = i
            break
    if payload is None:
        base = 30.0
        where = "no payload word anywhere in the line"
    elif payload <= 3:
        base = 100.0
        where = f"payload at word {payload + 1}"
    elif payload <= 6:
        base = 70.0
        where = f"payload at word {payload + 1}, could move forward"
    else:
        base = 40.0
        where = f"payload at word {payload + 1}, too late"
    detail = where + (f"; weak opener \"{hit_opener}\"" if hit_opener else "")
    return clamp(base - penalty), detail


def sentence_openers(text):
    """The first word of each sentence in the hook, lowercase, paired with the
    word after it once unattached pronouns are skipped ("" when there is none)."""
    openers = []
    for sentence in SENTENCE_END_RE.split(text):
        w = [x.lower().strip("'’") for x in words(sentence)]
        if w:
            openers.append((w[0], next((x for x in w[1:] if x not in CLITICS), "")))
    return openers


def italian_imperative(opener, following):
    """True when a sentence that opens on `opener`, followed by `following`,
    gives the viewer an order in Italian."""
    if opener not in IMPERATIVE_FORMS["it"]:
        return False
    return opener not in BEFORE_INFINITIVE or bool(INFINITIVE_RE.search(following))


def check_address(text, langs):
    """Aimed at one viewer, or floating in the air."""
    low = text.lower()
    if any(YOU_RE[lang].search(low) for lang in langs):
        return 100.0, "speaks to the viewer"
    openers = sentence_openers(text)
    for lang in langs:
        # An Italian imperative is the viewer's verb wherever its sentence sits;
        # English names the viewer and is read on its first word only.
        if lang == "it":
            hit = next((o for o, f in openers if italian_imperative(o, f)), None)
        else:
            hit = next((o for o, _ in openers[:1] if o in IMPERATIVE_FORMS["en"]), None)
        if hit:
            return 90.0, f"imperative opener (\"{hit}\")"
    if any(ME_RE[lang].search(low) for lang in langs):
        return 70.0, "first person, no viewer named"
    return 35.0, "third person, nobody in the room"


CHECKS = ["LENGTH", "SPECIFICITY", "STAKES", "FRONTLOAD", "ADDRESS"]


def run(text, lang=None):
    """Score one hook. `lang` ("it" or "en") overrides the language worked out
    from the hook."""
    langs = (lang,) if lang else languages(text)
    results = {
        "LENGTH": check_length(text),
        "SPECIFICITY": check_specificity(text, langs),
        "STAKES": check_stakes(text, langs),
        "FRONTLOAD": check_frontload(text, langs),
        "ADDRESS": check_address(text, langs),
    }
    flags = [msg for pattern, msg in DEALBREAKERS if pattern.search(text)]
    scores = [results[c][0] for c in CHECKS]
    # The weakest property caps the hook, same logic as detect.py: one bad
    # property is enough for the thumb to keep moving.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4 - len(flags) * 15
    overall = clamp(overall)
    verdict = "STRONG" if overall >= 70 and min(scores) >= 55 and not flags else (
        "OK" if overall >= 50 else "WEAK")
    return results, overall, verdict, flags


def bar(score, width=24):
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render_one(text, results, overall, verdict, flags, out=sys.stdout):
    print("\nHOOK SCORE", file=out)
    print("=" * 62, file=out)
    print(f"  \"{text.strip()}\"\n", file=out)
    for name in CHECKS:
        score, detail = results[name]
        print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'HOOK SCORE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    for f in flags:
        print(f"\n  DEALBREAKER  {f}", file=out)
    if verdict != "STRONG":
        weakest = min(CHECKS, key=lambda c: results[c][0])
        print(f"\n  Weakest property: {weakest}. Fix that one and re-run.", file=out)
    print("", file=out)


def render_table(rows, out=sys.stdout):
    print("\nHOOK RANKING\n" + "=" * 78, file=out)
    for i, r in enumerate(rows, 1):
        mark = "->" if i == 1 else "  "
        hook = r["hook"] if len(r["hook"]) <= 62 else r["hook"][:59] + "..."
        print(f"{mark} {r['score']:5.1f} {r['verdict']:<7} {hook}", file=out)
        print(f"        weakest: {r['weakest']} ({r['checks'][r['weakest']]['score']:.0f})", file=out)
        for f in r["flags"]:
            print(f"        dealbreaker: {f}", file=out)
    print("\nShoot the top one. If the top one is under 50, none of these are the hook.\n",
          file=out)


def main():
    ap = argparse.ArgumentParser(description="Score a Reel hook on five properties.")
    ap.add_argument("input", nargs="?", default="-", help="file with one hook per line, or -")
    ap.add_argument("--hook", help="score a single hook given on the command line")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lang", choices=["it", "en"],
                    help="score as Italian or English (default: worked out from each hook)")
    args = ap.parse_args()

    if args.hook:
        lines = [args.hook]
    else:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
        lines = [l.strip() for l in raw.splitlines() if l.strip()]
    if not lines:
        print("nothing to score", file=sys.stderr)
        sys.exit(2)

    payload = []
    for line in lines:
        results, overall, verdict, flags = run(line, args.lang)
        payload.append({
            "hook": line,
            "checks": {k: {"score": round(v[0], 1), "detail": v[1]} for k, v in results.items()},
            "weakest": min(CHECKS, key=lambda c: results[c][0]),
            "flags": flags,
            "score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if len(payload) > 1 else payload[0], indent=2, ensure_ascii=False))
        return

    if len(payload) == 1:
        results, overall, verdict, flags = run(lines[0], args.lang)
        render_one(lines[0], results, overall, verdict, flags)
    else:
        render_table(sorted(payload, key=lambda r: -r["score"]))

    sys.exit(0 if max(p["score"] for p in payload) >= 70 else 1)


if __name__ == "__main__":
    main()
