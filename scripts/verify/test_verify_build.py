#!/usr/bin/env python3
"""Tests for verify_build.py. Run: python3 -I scripts/verify/test_verify_build.py

Builds a synthetic "after the build" world twice: once where every change landed (all
checks must PASS) and once where each change failed (every check must FAIL or WARN).
Test words are ROT13-scrambled, as in the scanner's tests.
"""

import codecs
import csv
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify_build as vb  # noqa: E402


def r(s):
    return codecs.decode(s, "rot13")


def write_csv(path, header, rows, delimiter=","):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=delimiter)
        w.writerow(header)
        w.writerows(rows)


class World:
    def __init__(self, d, good):
        d = Path(d)
        self.d, self.sv = d, d / "survey"
        self.sv.mkdir()
        bad = not good
        export = [
            ["INFO", "Fallout4.esm", "0A0001", "T", "T", "1", r("Jung gur --, jr ner yngr.") if good else r("Jung gur shpx, jr ner yngr.")],
            ["TERM", "Fallout4.esm", "0B0001", "Term", "2/0|BTXT - Text", "", "Supplies are low." if good else r("Fhccyvrf ner qnza ybj.")],
            ["ALCH", "Fallout4.esm", "0C0001", "Beer", "3|FULL - Name", "", "Cheep Woozy Juice" if good else "Beer"],
            ["ALCH", "Fallout4.esm", "0C0002", "Whiskey", "3|FULL - Name", "", "Spicy Juice"],
            ["ALCH", "Fallout4.esm", "0C0003", "Wine1", "3|FULL - Name", "", "Idiot Brew"],
            ["INFO", "Fallout4.esm", "0A0002", "T", "T", "1", "Go to bed."],          # broad word only: not a fail
        ]
        write_csv(d / "export.tsv", ["kind", "plugin", "local_id", "editor_id", "context", "response", "text"], export, "\t")
        (d / "names.txt").write_text("Beer => Cheep Woozy Juice\nWhiskey => Spicy Juice\nform:Fallout4.esm:0C0003 => Idiot Brew\n")
        write_csv(d / "plan.csv", ["plugin", "local_id", "response", "whole_line", "windows", "matches"],
                  [["Fallout4.esm", "0A0001", "1", "no", "0.1-0.2", "x"], ["Fallout4.esm", "0A0009", "1", "yes", "", "x"]])
        rep = [["Fallout4.esm", "0A0001", "1", "f", "game", "muted" if good else "ERROR: x", "1", "2"]]
        rep += [["Fallout4.esm", "0A0009", "1", "f", "", "no voice file (unvoiced?)", "", ""]] if good else []
        write_csv(d / "voice.csv", ["plugin", "local_id", "response", "file", "source", "status", "muted_s", "duration_s"], rep)
        (d / "perks.txt").write_text("CannibalRank1 | strip-lock | Impossible Antics | How'd you even get this? YOU CANT!\n"
                                    "#   <x> | strip | - | -\n")
        write_csv(self.sv / "TeenSurvey_perks.csv", ["sig", "id", "editor_id", "name", "referenced_by", "extra"],
                  [["PERK", "Fallout4.esm:0D0001", "CannibalRank1", "Impossible Antics" if good else "Cannibal", "3",
                    "blocked=yes;effects=0;level=65535" if good else "blocked=no;effects=2;level=13"]])
        write_csv(self.sv / "TeenSurvey_flirt.csv", ["info_id", "topic_editor_id", "prompt", "blocked"],
                  [["Fallout4.esm:0E0001", "T", "(Flirt)", "yes" if good else "no"]])
        (d / "smoking.txt").write_text("form:Fallout4.esm:0F0001\n")
        write_csv(self.sv / "TeenSurvey_smoking.csv", ["sig", "id", "editor_id", "name", "referenced_by", "extra"],
                  [["IDLE", "Fallout4.esm:0F0001", "IdleSmoke", "", "4", "blocked=yes" if good else "blocked=no"]])
        (d / "outfits.txt").write_text("form:Fallout4.esm:0G0001 => form:Fallout4.esm:0G0002\n".replace("0G", "01"))
        write_csv(self.sv / "TeenSurvey_outfits.csv", ["sig", "id", "editor_id", "name", "used_in_outfits"],
                  [["ARMO", "Fallout4.esm:010002", "Modest", "Modest", "5"]] + ([] if good else [["ARMO", "Fallout4.esm:010001", "Revealing", "R", "3"]]))
        (d / "gore.txt").write_text("form:Fallout4.esm:020001\nform:Fallout4.esm:020009 => Meshes\\Props\\Sack01.nif\n")
        write_csv(self.sv / "TeenSurvey_gore_objects.csv", ["sig", "id", "editor_id", "model", "placed", "in_precombine", "not_in_precombine", "already_off"],
                  [["STAT", "Fallout4.esm:020001", "GoreBag01", "m.nif", "3", "1", "2", "0"],
                   ["CONT", "Fallout4.esm:020009", "GoreSackContainer", "Props\\Sack01.nif" if good else "SetDressing\\Gore\\MeatSack.nif", "2", "0", "2", "0"]])
        write_csv(self.sv / "TeenSurvey_gore_refs.csv", ["ref_id", "base_editor_id", "cell", "in_precombine", "already_off"],
                  [["Fallout4.esm:030001", "GoreBag01", "c", "no", "yes" if good else "no"],
                   ["Fallout4.esm:030002", "GoreBag01", "c", "yes", "no"],
                   ["Fallout4.esm:030003", "GoreBag01", "c", "no", "no"]])
        (d / "manual.txt").write_text("Fallout4.esm:030003\n")
        write_csv(d / "blank.csv", ["material", "status", "detail"],
                  [["materials/gore/a.bgsm", "blanked", "models using it: 2"]] +
                  ([] if good else [["materials/actors/skin.bgsm", "skipped: shared", "also used by: body.nif"]]))
        write_csv(d / "precombine.csv", ["cell", "material", "status", "detail"],
                  [["Fallout4.esm:01A2B3", "materials/actors/skin.bgsm", "hidden", "1 merged-scenery file(s)"]] +
                  ([] if good else [["Fallout4.esm:01C0DE", "materials/actors/skin.bgsm", "skipped: normal objects use it here", "statue"],
                                    ["Fallout4.esm:01D00D", "materials/actors/skin.bgsm", "skipped", "no --precombined folder given for fallout4.esm"]]))
        (d / "under.txt").write_text("form:Fallout4.esm:000D64 | form:Fallout4.esm:000001 | form:Fallout4.esm:000002 | m.nif | f.nif\n")
        write_csv(self.sv / "TeenSurvey_skins.csv", ["sig", "id", "editor_id", "name", "referenced_by", "extra"],
                  [["ARMO", "Fallout4.esm:000D64", "SkinNaked", "", "40",
                    "addons=TeenUndergarment1|NakedHands" if good else "addons=NakedTorso|NakedHands"]])

    def args(self):
        d = self.d
        return ["--out", str(d / "out"), "--export", str(d / "export.tsv"), "--survey", str(self.sv),
                "--names", str(d / "names.txt"), "--mute-plan", str(d / "plan.csv"), "--voice-report", str(d / "voice.csv"),
                "--perks", str(d / "perks.txt"), "--smoking", str(d / "smoking.txt"), "--outfits", str(d / "outfits.txt"),
                "--gore", str(d / "gore.txt"), "--gore-manual", str(d / "manual.txt"), "--gore-report", str(d / "blank.csv"),
                "--precombine-report", str(d / "precombine.csv"),
                "--undergarments", str(d / "under.txt")]


class TestVerify(unittest.TestCase):
    def run_world(self, good):
        self.tmp = tempfile.TemporaryDirectory()
        w = World(self.tmp.name, good)
        rc = vb.main(w.args())
        summary = (Path(self.tmp.name) / "out" / "verify_summary.txt").read_text()
        with open(Path(self.tmp.name) / "out" / "verify_details.csv") as f:
            details = list(csv.DictReader(f))
        return rc, summary, details

    def tearDown(self):
        self.tmp.cleanup()

    def test_everything_landed(self):
        rc, summary, details = self.run_world(True)
        self.assertEqual(rc, 0, summary)
        self.assertNotIn("[FAIL]", summary)
        self.assertEqual(summary.count("[PASS]"), 14, summary)
        self.assertIn("broad words left for the reading pass: sexual 1", summary)
        self.assertIn("1 copies inside merged meshes", summary)
        self.assertEqual(details, [])

    def test_every_failure_is_caught(self):
        rc, summary, details = self.run_world(False)
        self.assertEqual(rc, 1)
        failed = {d["check"] for d in details if d["status"] == "FAIL"}
        for name in ("Text: no Tier 1", "Alcohol and tobacco", "Voice mutes", "Perks", "Flirt", "Smoking",
                     "Revealing clothing", "Gore: listed props", "Gore containers", "Unclothed bodies"):
            self.assertTrue(any(f.startswith(name) for f in failed), f"{name} not caught: {failed}")
        self.assertIn("[WARN] Gore in merged scenery: areas where normal objects share", summary)
        self.assertIn("[FAIL] Gore in merged scenery: shared materials hidden", summary)
        # the summary is spoiler-free: no matched words, no ids
        for word in (r("shpx"), r("qnza"), "030001", "GoreBag"):
            self.assertNotIn(word.lower(), summary.lower())
        perk = [d for d in details if d["check"].startswith("Perks")]
        self.assertEqual(len(perk), 4)      # effects, not locked, level, name

    def test_no_inputs(self):
        self.tmp = tempfile.TemporaryDirectory()
        rc = vb.main(["--out", str(Path(self.tmp.name) / "o")])
        self.assertEqual(rc, 2)
        text = (Path(self.tmp.name) / "o" / "verify_summary.txt").read_text()
        self.assertIn("NOTHING CHECKED", text)
        self.assertNotIn("RESULT: PASS", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
