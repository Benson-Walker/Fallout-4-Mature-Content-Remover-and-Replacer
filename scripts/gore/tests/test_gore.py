#!/usr/bin/env python3
"""Tests for the gore blanking. Run: python3 -I scripts/gore/tests/test_gore.py

fixtures/Default.bgsm is the version-2 (Fallout 4) default material from ousnius'
Material Editor test files (MIT licence, github.com/ousnius/Material-Editor).
"""

import csv
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bgsm  # noqa: E402
import gore_blank  # noqa: E402

REAL = (HERE / "fixtures" / "Default.bgsm").read_bytes()


class TestBgsm(unittest.TestCase):
    def test_parse_real_file(self):
        i = bgsm.parse(REAL)
        self.assertEqual(i["version"], 2)
        self.assertEqual(i["diffuse"], "Shared/FlatGray01_d.dds")
        self.assertAlmostEqual(i["alpha"], 1.0)
        self.assertFalse(i["alpha_test"])

    def test_make_invisible(self):
        n = bgsm.make_invisible(REAL, "TeenPatch/Invisible_d.dds")
        j = bgsm.parse(n)
        self.assertEqual(j["diffuse"], "TeenPatch/Invisible_d.dds")
        self.assertEqual(j["alpha"], 0.0)
        self.assertTrue(j["alpha_test"])
        self.assertEqual(j["alpha_test_ref"], 255)
        i = bgsm.parse(REAL)
        # everything after the diffuse path is untouched (normal map and the rest)
        self.assertEqual(REAL[i["diffuse_span"][1]:], n[j["diffuse_span"][1]:])
        # header fields other than alpha / alpha test are untouched
        self.assertEqual(REAL[:28], n[:28])
        self.assertEqual(REAL[32:41], n[32:41])
        self.assertEqual(REAL[43:63], n[43:63])

    def test_idempotent(self):
        once = bgsm.make_invisible(REAL, "TeenPatch/Invisible_d.dds")
        self.assertEqual(bgsm.make_invisible(once, "TeenPatch/Invisible_d.dds"), once)

    def test_header_size_by_version(self):
        self.assertEqual(bgsm.header_size(2), 63)
        self.assertEqual(bgsm.header_size(6), 64)
        self.assertEqual(bgsm.header_size(10), 60)

    def test_rejects_other_files(self):
        with self.assertRaises(ValueError):
            bgsm.parse(b"BGEM" + REAL[4:])

    def test_transparent_dds(self):
        d = bgsm.transparent_dds(4)
        self.assertEqual(d[:4], b"DDS ")
        self.assertEqual(struct.unpack_from("<I", d, 4)[0], 124)
        self.assertEqual(len(d), 4 + 124 + 4 * 4 * 4)
        self.assertEqual(set(d[128:]), {0})                 # every pixel fully transparent
        self.assertEqual(struct.unpack_from("<I", d, 4 + 72 + 28)[0], 0xFF000000)   # pixel format: alpha mask


class TestBlankTool(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.mat, self.mesh, self.out = d / "materials", d / "meshes", d / "out"
        for rel in ("Materials/SetDressing/Gore/MeatBag.BGSM", "Materials/Actors/Human/Skin.bgsm"):
            p = self.mat / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(REAL)

        def nif(rel, *mats):
            p = self.mesh / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"Gamebryo File Format\0" + b"\0".join(m.encode() for m in mats))
        nif("Meshes/SetDressing/Gore/MeatBag01.nif", "SetDressing\\Gore\\MeatBag.bgsm")
        nif("Meshes/SetDressing/Gore/Corpse01.nif", "Actors\\Human\\Skin.bgsm")
        nif("Meshes/Actors/Character/Body.nif", "Actors\\Human\\Skin.bgsm")          # a living person
        nif("Meshes/PreCombined/0001A2B3_Cell.nif", "SetDressing\\Gore\\MeatBag.bgsm", "Actors\\Human\\Skin.bgsm")
        self.lst = d / "list.txt"
        self.lst.write_text("Materials\\SetDressing\\Gore\\MeatBag.bgsm\nmaterials/actors/human/skin.bgsm  # corpse\n"
                            "Materials\\Missing\\Nope.bgsm\nMaterials\\Effects\\Blood.bgem\n")
        self.gm = d / "gore-meshes.txt"
        self.gm.write_text("Meshes\\SetDressing\\Gore\\MeatBag01.nif\nMeshes\\SetDressing\\Gore\\Corpse01.nif\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, *extra):
        return gore_blank.main(["--list", str(self.lst), "--materials", str(self.mat), "--out", str(self.out),
                                "--meshes", str(self.mesh), "--gore-meshes", str(self.gm), *extra])

    def report(self):
        with open(self.out / "blank_report.csv", encoding="utf-8") as f:
            return {r["material"]: r for r in csv.DictReader(f)}

    def test_blanks_gore_only_and_keeps_shared(self):
        self.assertEqual(self.run_tool(), 0)
        r = self.report()
        self.assertEqual(r["materials/setdressing/gore/meatbag.bgsm"]["status"], "blanked")
        self.assertEqual(r["materials/actors/human/skin.bgsm"]["status"], "skipped: shared")
        self.assertIn("meshes/actors/character/body.nif", r["materials/actors/human/skin.bgsm"]["detail"])
        self.assertTrue(r["materials/missing/nope.bgsm"]["status"].startswith("skipped"))
        self.assertTrue(r["materials/effects/blood.bgem"]["status"].startswith("skipped"))
        out_mat = self.out / "materials/setdressing/gore/meatbag.bgsm"
        self.assertTrue(bgsm.parse(out_mat.read_bytes())["alpha_test"])
        self.assertFalse((self.out / "materials/actors/human/skin.bgsm").exists())
        self.assertTrue((self.out / "textures/teenpatch/invisible_d.dds").exists())
        # the unpacked game files are untouched
        self.assertEqual((self.mat / "Materials/SetDressing/Gore/MeatBag.BGSM").read_bytes(), REAL)

    def test_dry_run_writes_no_materials(self):
        self.run_tool("--dry-run")
        self.assertEqual(self.report()["materials/setdressing/gore/meatbag.bgsm"]["status"], "would blank")
        self.assertFalse((self.out / "materials").exists())

    def test_without_mesh_check_warns(self):
        rc = gore_blank.main(["--list", str(self.lst), "--materials", str(self.mat), "--out", str(self.out)])
        self.assertEqual(rc, 2)
        self.assertFalse((self.out / "materials").exists())   # refuses to write without the shared check

    def test_out_inside_game_folder_refused(self):
        with self.assertRaises(SystemExit):
            gore_blank.main(["--list", str(self.lst), "--materials", str(self.mat), "--out", str(self.mat / "x")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
