#!/usr/bin/env python3
"""Tests for teen_build.py with stand-ins for every command and for the player running FO4Edit.
Run: python3 -I scripts/build/test_teen_build.py"""

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import teen_build as tb  # noqa: E402


class Fake:
    """A pretend PC: folders, a command runner and a player who runs FO4Edit when asked."""

    def __init__(self, d, fail=None, player_does_nothing=False):
        d = Path(d)
        self.mo2, self.es, self.scans, self.lists = d / "MO2", d / "EditScripts", d / "scans", d / "lists"
        for p in (self.mo2 / "profiles" / "Teen Conversion", self.mo2 / "overwrite", self.es, self.lists):
            p.mkdir(parents=True)
        (self.lists / "strong-language.txt").write_text("x\n")
        self.fail, self.lazy, self.calls, self.asked = fail or set(), player_does_nothing, [], []
        self.cfg = {"mo2": str(self.mo2), "profile": "Teen Conversion", "fo4edit_edit_scripts": str(self.es),
                    "scans_dir": str(self.scans), "wordlists_dir": str(self.lists)}

    def run(self, cmd):
        line = " ".join(map(str, cmd))
        self.calls.append(line)
        for word in self.fail:
            if word in line:
                return 1, f"{word} failed"
        if "textscan.py" in line:
            self.scans.mkdir(parents=True, exist_ok=True)
            for n in ("subtitle_edits.tsv", "text_edits.tsv", "mute_plan.csv"):
                (self.scans / n).write_text("h\n")
        return 0, ""

    def ask(self, msg):
        self.asked.append(msg)
        if self.lazy:
            return ""
        if "ExportText   (mode: before)" in msg:
            (self.es / "TeenText_export_before.tsv").write_text("kind\n")
        if "TeenPatch_Rename" in msg:
            (self.mo2 / "overwrite" / "TeenPatch.esp").write_bytes(b"TES4")
        if "TeenPatch_Survey" in msg:
            (self.es / "TeenText_export_after.tsv").write_text("kind\n")
            (self.es / "TeenSurvey_summary.txt").write_text("counts\n")
            (self.es / "TeenSurvey_perks.csv").write_text("h\n")
        return ""

    def ctx(self, interactive=True):
        self.lines = []
        return tb.Context(self.cfg, interactive=interactive, runner=self.run, ask=self.ask, log=self.lines.append)


class TestBuild(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def test_full_run_in_order(self):
        f = Fake(self.tmp.name)
        results, ok = tb.run_steps(f.ctx())
        self.assertTrue(ok, f.lines)
        got = [(sid, st) for sid, st, _ in results]
        self.assertEqual([s for s, _ in got], [s[0] for s in tb.STEPS])
        self.assertEqual(dict(got)["voice"], "SKIPPED")              # not configured: skipped, and said so
        self.assertEqual(dict(got)["gore"], "SKIPPED")
        for sid in ("preflight", "export", "scan", "patch", "survey", "verify", "reports"):
            self.assertEqual(dict(got)[sid], "OK", (sid, f.lines))
        self.assertTrue((f.mo2 / "mods" / "Teen Patch" / "TeenPatch.esp").exists())   # moved out of Overwrite
        self.assertEqual((f.es / "TeenText_mode.txt").read_text().strip(), "after")
        self.assertTrue((f.es / "subtitle_edits.tsv").exists() and (f.es / "TeenPatch_Rename.pas").exists())
        # the scanner ran on the BEFORE export, the checker on the AFTER one
        self.assertTrue(any("textscan.py" in c and "TeenText_export_before.tsv" in c for c in f.calls))
        self.assertTrue(any("verify_build.py" in c and "TeenText_export_after.tsv" in c for c in f.calls))
        # the game is never started: the pre-launch check runs without -Launch
        pre = [c for c in f.calls if "Start-TeenFallout4.ps1" in c]
        self.assertEqual(len(pre), 1)
        self.assertNotIn("-Launch", pre[0])

    def test_stops_at_first_failure(self):
        f = Fake(self.tmp.name, fail={"Baseline-Manifest.ps1"})
        results, ok = tb.run_steps(f.ctx())
        self.assertFalse(ok)
        self.assertEqual(results[-1][:2], ("baseline", "STOPPED"))
        self.assertEqual(len(results), 3)                            # nothing after it ran
        self.assertIn("--from baseline", "\n".join(f.lines))
        self.assertFalse(any("textscan.py" in c for c in f.calls))

    def test_stale_fo4edit_output_stops(self):
        f = Fake(self.tmp.name, player_does_nothing=True)
        old = f.es / "TeenText_export_before.tsv"
        old.write_text("kind\n")
        past = time.time() - 3600
        os.utime(old, (past, past))
        results, ok = tb.run_steps(f.ctx())
        self.assertFalse(ok)
        self.assertEqual(results[-1][:2], ("export", "STOPPED"))
        self.assertIn("wasn't updated", results[-1][2])

    def test_missing_wordlists_stop_preflight(self):
        f = Fake(self.tmp.name)
        for p in f.lists.glob("*.txt"):
            p.unlink()
        results, ok = tb.run_steps(f.ctx())
        self.assertEqual(results[0][:2], ("preflight", "STOPPED"))

    def test_non_interactive_stops_at_fo4edit(self):
        f = Fake(self.tmp.name)
        results, ok = tb.run_steps(f.ctx(interactive=False))
        self.assertFalse(ok)
        self.assertEqual(results[-1][:2], ("export", "STOPPED"))
        self.assertEqual(f.asked, [])

    def test_resume_from_a_step(self):
        f = Fake(self.tmp.name)
        f.scans.mkdir()
        (f.scans / "TeenText_export_before.tsv").write_text("kind\n")
        results, ok = tb.run_steps(f.ctx(), start="scan")
        self.assertEqual(results[0][0], "scan")
        self.assertTrue(ok, f.lines)

    def test_unknown_step(self):
        f = Fake(self.tmp.name)
        with self.assertRaises(SystemExit):
            tb.run_steps(f.ctx(), start="nope")


if __name__ == "__main__":
    unittest.main(verbosity=2)
