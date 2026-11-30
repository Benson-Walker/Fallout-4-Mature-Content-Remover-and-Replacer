#!/usr/bin/env python3
"""Tests for textscan.py. Run: python3 -I test_textscan.py

The test words are kept ROT13-encoded (decoded at run time), so this file holds no
offensive words in plain text. The real word lists live in spoilers/wordlists/.
"""

import codecs
import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import textscan as ts  # noqa: E402


def r(s):
    return codecs.decode(s, "rot13")


PATS = ts.load_lists(ts.DEFAULT_LISTS)


def cats(text, sure_only=True):
    return sorted({c for s, e, c, sure, m in ts.find_hits(text, PATS) if sure or not sure_only})


class TestFalsePositives(unittest.TestCase):
    def test_clean_lines_have_no_sure_hits(self):
        clean = [
            "Want some Spicy Juice? It's on the house.",
            "Hello there, Hancock. Nice cocktail.",
            "The walls were treated with fire retardant.",
            "Careful, that cactus is prickly.",
            "She grew up in Virginia, near a raccoon farm.",
            "This class teaches assassins to pass the glass.",
            "He read Dickens in Scunthorpe.",
            "Pass the shellfish, then the bass.",
            "We need more stimpaks and RadAway.",
            "Grandma's Homeade Cheeky Juice and Cheep Woozy Juice.",
            "Hello! The Hellfire armor is in the shell casing crate.",
        ]
        for line in clean:
            with self.subTest(line=line):
                self.assertEqual(cats(line), [])


class TestDetection(unittest.TestCase):
    def test_strong(self):
        self.assertEqual(cats(r("Jung gur shpx vf guvf?")), ["strong-language"])
        self.assertEqual(cats(r("Ubyl fuvg.")), ["strong-language"])
        self.assertEqual(cats(r("Lbh fghcvq onfgneq.")), ["strong-language"])

    def test_variants_and_case(self):
        self.assertIn("strong-language", cats(r("SHPXVAT uryy")))
        self.assertIn("strong-language", cats(r("zbgureshpxre")))

    def test_mild_and_blasphemy(self):
        self.assertEqual(cats(r("Qnza vg.")), ["mild-language"])
        self.assertEqual(cats(r("Wrfhf Puevfg, ybbx ng gung.")), ["blasphemy"])

    def test_sexual(self):
        self.assertEqual(cats(r("Jnag gb fyrrc jvgu zr?")), ["sexual"])

    def test_drugs(self):
        self.assertEqual(cats(r("Gung thl'f n purz svraq.")), ["drugs"])
        # A chem name alone is only "review"
        self.assertEqual(cats("Take some Jet."), [])
        self.assertEqual(cats("Take some Jet.", sure_only=False), ["drugs"])

    def test_broad_is_review_only(self):
        self.assertEqual(cats("Go to bed."), [])
        self.assertEqual(cats("Go to bed.", sure_only=False), ["sexual"])

    def test_curly_apostrophes(self):
        self.assertEqual(cats(r("Sbe Puevfg’f fnxr.")), ["blasphemy"])


class TestMuteWindows(unittest.TestCase):
    def test_window_position(self):
        line = r("Jr arrq gb zbir gur fhccyvrf orsber gur fgbez, fuvg, naq gura erfg sbe gur avtug.")
        wins, whole = ts.mute_windows(line, ts.find_hits(line, PATS))
        self.assertEqual(len(wins), 1)
        s, e = wins[0]
        self.assertTrue(0.4 < s < 0.6 and s < e < 0.7, wins)
        self.assertFalse(whole)

    def test_short_line_muted_whole(self):
        line = r("Shpx lbh!")
        wins, whole = ts.mute_windows(line, ts.find_hits(line, PATS))
        self.assertTrue(whole)

    def test_adjacent_merge(self):
        line = r("Jryy fuvg, shpx, gung uheg naq V jnag gb tb ubzr abj cyrnfr.")
        wins, _ = ts.mute_windows(line, ts.find_hits(line, PATS))
        self.assertEqual(len(wins), 1)

    def test_review_words_not_muted(self):
        line = "Get to bed, it's late and we have a long walk tomorrow."
        wins, whole = ts.mute_windows(line, ts.find_hits(line, PATS))
        self.assertEqual(wins, [])
        self.assertFalse(whole)


class TestSubtitles(unittest.TestCase):
    def test_replaces_only_muted_words(self):
        line = r("Jung gur shpx, ybbx ng gung qnza guvat.")
        new = ts.subtitle_text(line, ts.find_hits(line, PATS))
        self.assertEqual(new, r("Jung gur --, ybbx ng gung -- guvat."))   # mild muted too (decision 19)

    def test_clean_line_unchanged(self):
        line = "Nice weather today."
        self.assertEqual(ts.subtitle_text(line, ts.find_hits(line, PATS)), line)


class TestEndToEnd(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            exp = Path(d) / "export.tsv"
            rows = [
                ["INFO", "Fallout4.esm", "0A0001", "TopicA", "QuestA", "1", "Morning. Lovely weather."],
                ["INFO", "Fallout4.esm", "0A0002", "TopicA", "QuestA", "1", r("Jung gur uryy, lbh onfgneq.")],
                ["TERM", "DLCCoast.esm", "0B0003", "TermB", "2/0|BTXT - Text", "", r("Fbzr whaxvrf jrer urer.")],
                ["BOOK", "Fallout4.esm", "0D0005", "NoteD", "4|DESC - Description", "", r("Gung jnf n onfgneq bs n qnl.")],
                ["PROMPT", "Fallout4.esm", "0A0002", "TopicA", "TopicA", "", r("Fuvg.")],
                ["NPC_", "Fallout4.esm", "0C0004", "NpcC", "", "", "Settler"],
            ]
            with open(exp, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, delimiter="\t")
                w.writerow(ts.FIELDS)
                w.writerows(rows)
            out = Path(d) / "out"
            ts.main([str(exp), "--out", str(out)])
            summary = (out / "summary.txt").read_text()
            self.assertIn("Text entries scanned:           6", summary)
            self.assertIn("Entries with at least one hit:  4", summary)
            self.assertIn("Other text fields to edit:      2", summary)   # BOOK + PROMPT (TERM is drug talk only)
            self.assertIn("Voiced lines to mute:           1", summary)
            for word in ("bastard", "junk"):
                self.assertNotIn(word, summary.lower())   # summary holds counts only
            with open(out / "mute_plan.csv", encoding="utf-8") as f:
                plan = list(csv.DictReader(f))
            self.assertEqual(len(plan), 1)
            self.assertEqual(plan[0]["local_id"], "0A0002")
            with open(out / "subtitle_edits.tsv", encoding="utf-8") as f:
                subs = list(csv.DictReader(f, delimiter="\t"))
            self.assertEqual(len(subs), 1)
            self.assertIn("--", subs[0]["new_text"])
            self.assertNotIn(r("onfgneq"), subs[0]["new_text"].lower())
            with open(out / "text_edits.tsv", encoding="utf-8") as f:
                edits = {(e["sig"], e["local_id"]): e for e in csv.DictReader(f, delimiter="\t")}
            self.assertEqual(set(edits), {("BOOK", "0D0005"), ("INFO", "0A0002")})
            self.assertEqual(edits[("BOOK", "0D0005")]["field"], "4|DESC - Description")
            self.assertEqual(edits[("INFO", "0A0002")]["field"], "RNAM")
            self.assertEqual(edits[("INFO", "0A0002")]["new_text"], "--.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
