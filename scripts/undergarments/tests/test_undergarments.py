#!/usr/bin/env python3
"""Tests for the white-undergarment tools. Run: python3 -I scripts/undergarments/tests/test_undergarments.py

The model files here are synthetic: a header-style run of length-prefixed strings, the way a
.nif stores names and material paths, wrapped in filler bytes. The material is the real
Fallout 4 default material from scripts/gore/tests/fixtures (MIT, see NOTICE.md there).
"""

import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import nifpaths  # noqa: E402
import build_undergarments as bu  # noqa: E402

sys.path.insert(0, str(HERE.parent.parent / "gore"))
sys.path.insert(0, str(HERE.parent.parent / "imagereview"))
import bgsm  # noqa: E402
import contact_sheet as png  # noqa: E402

REAL_BGSM = (HERE.parent.parent / "gore" / "tests" / "fixtures" / "Default.bgsm").read_bytes()


def lp(s):
    b = s.encode("latin-1")
    return struct.pack("<I", len(b)) + b


def fake_nif(*strings):
    return (b"Gamebryo File Format, Version 20.2.0.7\n" + b"\x07\x00\x02\x14\x01\x0c\x00\x00\x00"
            + b"".join(lp(s) for s in strings) + b"\x00\x11\x22\x33" * 8)


class TestNifPaths(unittest.TestCase):
    def test_finds_materials_with_prefix_and_case(self):
        nif = fake_nif("BSLightingShaderProperty", "Materials\\Clothes\\Shirt\\ShirtA.BGSM", "Scene Root",
                       "clothes/shirt/shirtB.bgsm")
        self.assertEqual(nifpaths.materials_in(nif), ["clothes/shirt/shirta.bgsm", "clothes/shirt/shirtb.bgsm"])

    def test_printable_length_byte(self):
        # a 65-character path: its length byte is 'A', which is printable
        path = "Materials\\Clothes\\" + "X" * (65 - len("Materials\\Clothes\\") - 5) + ".bgsm"
        self.assertEqual(len(path), 65)
        nif = fake_nif("Root", path)
        self.assertEqual(nifpaths.materials_in(nif), [nifpaths.norm(path)])

    def test_same_length_name(self):
        n = nifpaths.same_length_name("Clothes/Undershirt/UndershirtJeans.bgsm")
        self.assertEqual(n, "Clothes/Undershirt/UndershirtJea_W.bgsm")
        self.assertEqual(len(n), len("Clothes/Undershirt/UndershirtJeans.bgsm"))
        with self.assertRaises(ValueError):
            nifpaths.same_length_name("A/B.bgsm")

    def test_swap_keeps_size_style_and_other_strings(self):
        old = "Materials\\Clothes\\Undershirt\\UndershirtJeans.bgsm"
        nif = fake_nif("BSLightingShaderProperty", old, "Clothes\\Undershirt\\Other.bgsm")
        new, count = nifpaths.swap_material(nif, "clothes/undershirt/undershirtjeans.bgsm",
                                            "Clothes/Undershirt/UndershirtJea_W.bgsm")
        self.assertEqual(count, 1)
        self.assertEqual(len(new), len(nif))
        self.assertIn(b"Materials\\Clothes\\Undershirt\\UndershirtJea_W.bgsm", new)   # prefix + backslashes kept
        self.assertIn(b"Clothes\\Undershirt\\Other.bgsm", new)                        # other material untouched
        self.assertEqual(nif.replace(old.encode(), b"Materials\\Clothes\\Undershirt\\UndershirtJea_W.bgsm"), new)

    def test_swap_refuses_other_length(self):
        nif = fake_nif("Clothes\\A\\Abcdef.bgsm")
        with self.assertRaises(ValueError):
            nifpaths.swap_material(nif, "clothes/a/abcdef.bgsm", "Clothes/A/Ab.bgsm")


class TestWhiten(unittest.TestCase):
    def test_white_with_shading_and_alpha(self):
        rows = [bytearray([0, 0, 255, 255, 200, 50, 50, 10, 255, 255, 255, 128])]
        out = bu.whiten_rows(rows)[0]
        greys = [out[0], out[4], out[8]]
        for i in (0, 4, 8):
            self.assertEqual(out[i], out[i + 1])
            self.assertEqual(out[i], out[i + 2])        # grey, no colour left
        self.assertTrue(all(g >= 160 for g in greys))    # light: reads as white cloth
        self.assertLess(greys[0], greys[2])               # darker source -> slightly darker (shading kept)
        self.assertEqual((out[3], out[7], out[11]), (255, 10, 128))   # alpha unchanged


class TestBuild(unittest.TestCase):
    def test_plan_and_build(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            meshes, mats, pngs, out = d / "meshes", d / "materials", d / "png", d / "out"
            matpath = "Clothes/Undershirt/UndershirtJeans.bgsm"
            for g, nifname in (("male", "UndershirtM.nif"), ("female", "UndershirtF.nif")):
                p = meshes / "Meshes/Clothes/Undershirt" / nifname
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(fake_nif("BSLightingShaderProperty", "Materials\\" + matpath.replace("/", "\\")))
            mp = mats / "Materials" / matpath
            mp.parent.mkdir(parents=True)
            mp.write_bytes(bgsm.with_diffuse(REAL_BGSM, "Clothes/Undershirt/UndershirtJeans_d.dds"))
            tex = pngs / "Textures/Clothes/Undershirt/UndershirtJeans_d.png"
            tex.parent.mkdir(parents=True)
            tex.write_bytes(png.write_png_rgba(4, 4, [bytearray([30, 60, 200, 255] * 4) for _ in range(4)]))

            self.assertEqual(bu.main(["plan", "--garment", "male=Meshes\\Clothes\\Undershirt\\UndershirtM.nif",
                                      "--garment", "female=Meshes\\Clothes\\Undershirt\\UndershirtF.nif",
                                      "--meshes", str(meshes), "--materials", str(mats), "--out", str(out)]), 0)
            plan = json.loads((out / bu.PLAN).read_text())
            self.assertEqual(set(plan), {"male", "female"})
            self.assertIn("Textures\\Clothes\\Undershirt\\UndershirtJeans_d.dds", (out / bu.TEX_LIST).read_text())

            self.assertEqual(bu.main(["build", "--out", str(out), "--png", str(pngs)]), 0)
            for label in ("male", "female"):
                m = (out / f"Meshes/TeenPatch/Undergarments/{label}.nif").read_bytes()
                self.assertIn(b"UndershirtJea_W.bgsm", m)
                self.assertNotIn(b"UndershirtJeans.bgsm", m)
            newmat = bgsm.parse((out / "Materials/Clothes/Undershirt/UndershirtJea_W.bgsm").read_bytes())
            self.assertEqual(newmat["diffuse"], "TeenPatch/Undergarments/UndershirtJeans_d_W_d.dds")
            w, h, rows = png.read_png((out / "_white_png/TeenPatch/Undergarments/UndershirtJeans_d_W_d.png").read_bytes())
            self.assertEqual(rows[0][0], rows[0][1])          # grey/white now, not blue
            self.assertGreater(rows[0][0], 150)
            # the game's own files are untouched
            self.assertIn(b"UndershirtJeans.bgsm", (meshes / "Meshes/Clothes/Undershirt/UndershirtM.nif").read_bytes())
            self.assertEqual(bgsm.parse(mp.read_bytes())["diffuse"], "Clothes/Undershirt/UndershirtJeans_d.dds")
            models = (out / "teen-undergarments-models.txt").read_text()
            self.assertIn("male = Meshes\\TeenPatch\\Undergarments\\male.nif", models)

    def test_refuses_if_new_material_exists(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            meshes, mats = d / "meshes", d / "materials"
            p = meshes / "Meshes/C/A.nif"
            p.parent.mkdir(parents=True)
            p.write_bytes(fake_nif("Materials\\C\\Shirt01.bgsm"))
            for n in ("Shirt01.bgsm", "Shirt_W.bgsm"):         # the _W name is already taken
                q = mats / "Materials/C" / n
                q.parent.mkdir(parents=True, exist_ok=True)
                q.write_bytes(REAL_BGSM)
            with self.assertRaises(SystemExit):
                bu.main(["plan", "--garment", "male=Meshes\\C\\A.nif", "--meshes", str(meshes),
                         "--materials", str(mats), "--out", str(d / "out")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
