import unittest

from tool import run_json

SCRIPT = (
    "I lost $18,000 because of one missing contract.\n"
    "The client loved the work and still refused to pay the final invoice when the "
    "project was delivered last spring.\n"
    "It felt unfair.\n"
    "Honestly it was hard.\n"
    "I did not know what to do.\n"
    "Section 4 of my contract now says payment on delivery, and that missing contract "
    "never costs me again.\n"
)


def time(script, *args):
    return run_json("ig-reel/beats.py", "-", *args, stdin=script)


def beat_rows(sheet):
    return [(b["start"], b["dur"], b["words"], b["label"], b["flags"]) for b in sheet["beats"]]


class EnglishScripts(unittest.TestCase):

    def test_each_line_is_a_beat_timed_at_165_words_a_minute(self):
        sheet = time(SCRIPT, "--target", "30")
        self.assertEqual(sheet["wpm"], 165)
        self.assertEqual(sheet["total_seconds"], 21.82)
        self.assertEqual(sheet["total_words"], 60)
        self.assertEqual(beat_rows(sheet), [
            (0.0, 2.91, 8, "HOOK", []),
            (2.91, 7.27, 20, "", ["7.3s on one beat"]),
            (10.18, 1.09, 3, "MID", []),
            (11.27, 1.45, 4, "", []),
            (12.73, 2.55, 7, "", []),
            (15.27, 6.55, 18, "CTA", ["6.5s on one beat"]),
        ])

    def test_notes_flag_long_beats_an_abstract_run_the_loop_and_the_target(self):
        sheet = time(SCRIPT, "--target", "30")
        self.assertEqual(sheet["notes"], [
            "Beat(s) 2, 6 run past 4s. Either split the line or change what is on screen "
            "inside it. A static frame is where people leave.",
            "Beats 2-4 have nothing concrete in them. Put a number, a name or a price in "
            "one of them.",
            "Loops: the last beat repeats \"contract, missing\" from the hook. Second "
            "watches are free reach.",
            "8.2s under target. Either add 22 words or shoot it short. Short is usually right.",
        ])

    def test_a_slow_abstract_hook_is_flagged_and_over_target(self):
        sheet = time("Nobody tells you this about contracts and the reasons people never ask "
                     "about it before they sign the thing.\nRead it twice.\n",
                     "--wpm", "185", "--target", "5")
        self.assertEqual(sheet["total_seconds"], 7.14)
        self.assertEqual(beat_rows(sheet), [
            (0.0, 6.16, 19, "HOOK", ["hook runs 6.2s, past the 3s mark", "6.2s on one beat"]),
            (6.16, 0.97, 3, "CTA", []),
        ])
        self.assertEqual(sheet["notes"], [
            "Beat 1 takes 6.2s to say. Cut it to 9 words or fewer, or the hook lands after "
            "the decision has been made.",
            "Beat 1 has no number and no name in it. Hooks without something checkable are "
            "the ones that get scrolled.",
            "Beat(s) 1 run past 4s. Either split the line or change what is on screen inside "
            "it. A static frame is where people leave.",
            "No loop. The last beat shares no word with the hook, so the video ends flat. "
            "Echoing one word from beat 1 is the cheapest replay you get.",
            "2.1s over target. Cut about 6 words.",
        ])

    def test_a_long_paragraph_is_split_at_sentence_ends(self):
        sheet = time("Nobody tells you this. I lost 30 clients in one year because my contract "
                     "had a hole in it. The hole was one sentence about payment. I fixed it in "
                     "ten minutes. Now every client pays on time and I sleep fine. You can fix "
                     "yours today, it takes ten minutes.\n", "--target", "17")
        self.assertEqual([b["text"] for b in sheet["beats"]], [
            "Nobody tells you this.",
            "I lost 30 clients in one year because my contract had a hole in it.",
            "The hole was one sentence about payment.",
            "I fixed it in ten minutes.",
            "Now every client pays on time and I sleep fine.",
            "You can fix yours today, it takes ten minutes.",
        ])
        self.assertEqual(sheet["total_seconds"], 18.55)
        self.assertEqual(sheet["notes"][-1], "Length is on target (18.5s against 17.0s).")


if __name__ == "__main__":
    unittest.main()
