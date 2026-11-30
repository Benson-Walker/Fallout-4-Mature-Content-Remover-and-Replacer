#!/usr/bin/env python3
"""Tests for precombine_blank.py. Run: python3 -I scripts/gore/tests/test_precombine.py

Synthetic areas: one where only a corpse prop uses the shared skin material in the merged
scenery (must be hidden), one where a statue uses it too (must be skipped), and a gore
object outside merged scenery (not this tool's job). The material is the real Fallout 4
default material (fixtures/, MIT).
"""

import csv
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bgsm  # noqa: E402
import precombine_blank as pb  # noqa: E402

REAL = (HERE / "fixtures" / "Default.bgsm").read_bytes()
SKIN = "Actors\\Human\\Skin.bgsm"


def lp(s):
    b = s.encode("latin-1")
    return struct.pack("<I", len(b)) + b


def nif(*strings):
    return b"Gamebryo File Format, Version 20.2.0.7\n\x07\x00\x02\x14" + b"".join(lp(s) for s in strings) + b"\x00" * 32


def write_csv(p, header, rows):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


class World:
    def __init__(self, d):
        d = Path(d)
        self.d = d
        self.mats, self.meshes, self.out = d / "materials", d / "meshes", d / "out"
        for rel in ("Materials/Actors/Human/Skin.bgsm", "Materials/Props/Crate.bgsm"):
            p = self.mats / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(REAL)
        models = {
            "Meshes/SetDressing/Gore/Corpse01.nif": nif("BSLightingShaderProperty", "Materials\\" + SKIN),
            "Meshes/Actors/Character/Body.nif": nif("BSLightingShaderProperty", "Materials\\" + SKIN),   # living people
            "Meshes/Statues/Statue01.nif": nif("BSLightingShaderProperty", "Materials\\" + SKIN),        # a normal static
            "Meshes/Props/Crate01.nif": nif("BSLightingShaderProperty", "Materials\\Props\\Crate.bgsm"),
            # merged scenery for two areas (cell 01A2B3: safe; cell 01C0DE: a statue uses skin too)
            "Meshes/PreCombined/0001A2B3_0A0B0C0D_OC.nif": nif("Materials\\" + SKIN, "Materials\\Props\\Crate.bgsm"),
            "Meshes/PreCombined/0001C0DE_01020304_OC.nif": nif("Materials\\" + SKIN),
        }
        for rel, data in models.items():
            p = self.meshes / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
        write_csv(d / "blank_report.csv", ["material", "status", "detail"],
                  [["materials/actors/human/skin.bgsm", "skipped: shared", "also used by: body.nif"],
                   ["materials/gore/a.bgsm", "blanked", ""]])
        write_csv(d / "gore_refs.csv", ["ref_id", "base_editor_id", "cell", "cell_id", "in_precombine", "already_off"],
                  [["Fallout4.esm:100001", "Corpse01", "c", "Fallout4.esm:01A2B3", "yes", "no"],
                   ["Fallout4.esm:100002", "Corpse01", "c", "Fallout4.esm:01C0DE", "yes", "no"],
                   ["Fallout4.esm:100003", "Corpse01", "c", "Fallout4.esm:0FFFFF", "no", "no"]])
        write_csv(d / "members.csv", ["cell_id", "ref_id", "base_sig", "base_editor_id", "model"],
                  [["Fallout4.esm:01A2B3", "Fallout4.esm:100001", "STAT", "Corpse01", "SetDressing\\Gore\\Corpse01.nif"],
                   ["Fallout4.esm:01A2B3", "Fallout4.esm:100010", "STAT", "Crate01", "Props\\Crate01.nif"],
                   ["Fallout4.esm:01C0DE", "Fallout4.esm:100002", "STAT", "Corpse01", "SetDressing\\Gore\\Corpse01.nif"],
                   ["Fallout4.esm:01C0DE", "Fallout4.esm:100020", "STAT", "Statue01", "Statues\\Statue01.nif"]])
        (d / "gore-meshes.txt").write_text("SetDressing\\Gore\\Corpse01.nif\n")

    def args(self, *extra):
        d = self.d
        return ["--shared", str(d / "blank_report.csv"), "--gore-refs", str(d / "gore_refs.csv"),
                "--members", str(d / "members.csv"), "--gore-meshes", str(d / "gore-meshes.txt"),
                "--materials", str(self.mats), "--meshes", str(self.meshes),
                "--precombined", f"Fallout4.esm={self.meshes}", "--out", str(self.out), *extra]

    def report(self):
        with open(self.out / "precombine_report.csv", encoding="utf-8") as f:
            return {r["cell"]: r for r in csv.DictReader(f)}


class TestPrecombine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = World(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_hides_only_where_safe(self):
        self.assertEqual(pb.main(self.w.args()), 0)
        rep = self.w.report()
        self.assertEqual(rep["Fallout4.esm:01A2B3"]["status"], "hidden")
        self.assertTrue(rep["Fallout4.esm:01C0DE"]["status"].startswith("skipped: normal objects"))
        self.assertIn("statue01", rep["Fallout4.esm:01C0DE"]["detail"])
        self.assertNotIn("Fallout4.esm:0FFFFF", rep)                  # not in merged scenery: not this tool's job
        out_nif = self.w.out / "Meshes/PreCombined/0001A2B3_0A0B0C0D_OC.nif"
        orig = (self.w.meshes / "Meshes/PreCombined/0001A2B3_0A0B0C0D_OC.nif").read_bytes()
        new = out_nif.read_bytes()
        self.assertEqual(len(new), len(orig))                         # same size: the file stays valid
        self.assertNotIn(b"Human\\Skin.bgsm", new)
        self.assertIn(b"Materials\\Actors\\Human\\Sk_G.bgsm", new)   # the file's own spelling kept
        self.assertIn(b"Materials\\Props\\Crate.bgsm", new)          # other materials in the same file untouched
        self.assertFalse((self.w.out / "Meshes/PreCombined/0001C0DE_01020304_OC.nif").exists())
        inv = bgsm.parse((self.w.out / "Materials/Actors/Human/Sk_G.bgsm").read_bytes())
        self.assertTrue(inv["alpha_test"])
        self.assertEqual(inv["alpha"], 0.0)
        self.assertTrue((self.w.out / "textures/teenpatch/invisible_d.dds").exists())

    def test_originals_untouched(self):
        pb.main(self.w.args())
        self.assertEqual((self.w.mats / "Materials/Actors/Human/Skin.bgsm").read_bytes(), REAL)   # living people keep it
        self.assertIn(b"Human\\Skin.bgsm", (self.w.meshes / "Meshes/Actors/Character/Body.nif").read_bytes())
        self.assertIn(b"Human\\Skin.bgsm", (self.w.meshes / "Meshes/PreCombined/0001A2B3_0A0B0C0D_OC.nif").read_bytes())

    def test_dry_run_writes_nothing(self):
        pb.main(self.w.args("--dry-run"))
        self.assertEqual(self.w.report()["Fallout4.esm:01A2B3"]["status"], "would hide")
        self.assertFalse((self.w.out / "Meshes").exists())
        self.assertFalse((self.w.out / "materials").exists())

    def test_missing_plugin_folder_is_reported(self):
        a = [x for x in self.w.args() if not x.startswith("Fallout4.esm=")]
        a.remove("--precombined")
        pb.main(a)
        self.assertIn("no --precombined folder", self.w.report()["Fallout4.esm:01A2B3"]["detail"])

    def test_refuses_if_new_name_exists(self):
        p = self.w.mats / "Materials/Actors/Human/sk_G.bgsm"
        p.write_bytes(REAL)
        with self.assertRaises(SystemExit):
            pb.main(self.w.args())


if __name__ == "__main__":
    unittest.main(verbosity=2)
