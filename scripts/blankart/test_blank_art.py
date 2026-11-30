#!/usr/bin/env python3
"""Tests for blank_art.py. Run: python3 -I scripts/blankart/test_blank_art.py
Videos are synthetic Bink 2 headers; perk animations are minimal Flash headers."""

import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blank_art as ba  # noqa: E402
import contact_sheet as png  # noqa: E402


def bink(frames=90, w=64, h=36, num=30000, den=1001, rev=b"j"):
    hdr = b"KB2" + rev + struct.pack("<10I", 1000, frames, 500, frames, w, h, num, den, 0, 1)
    return hdr + b"\0" * 64


class TestVideo(unittest.TestCase):
    def test_header(self):
        i = ba.bink_info(bink())
        self.assertEqual((i["frames"], i["width"], i["height"]), (90, 64, 36))
        self.assertAlmostEqual(i["fps"], 29.97, places=2)
        self.assertAlmostEqual(i["seconds"], 3.003, places=2)

    def test_rejects_other_files(self):
        with self.assertRaises(ValueError):
            ba.bink_info(b"RIFF" + bytes(60))
        with self.assertRaises(ValueError):
            ba.bink_info(bink(den=0))

    def test_black_frames_same_length_and_size(self):
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / "STRENGTH.bk2"
            v.write_bytes(bink(frames=12, w=40, h=20, num=24, den=1))
            out = Path(d) / "frames"
            ba.main(["video-frames", str(v), "--out", str(out)])
            frames = sorted(out.glob("frame_*.png"))
            self.assertEqual(len(frames), 12)
            w, h, rows = png.read_png(frames[-1].read_bytes())
            self.assertEqual((w, h), (40, 20))
            self.assertEqual(set(b for r in rows for b in r[0::4]) | set(b for r in rows for b in r[1::4]), {0})
            info = (out / "frames.txt").read_text()
            self.assertIn("frame rate: 24/1", info)
            self.assertIn("Video\\STRENGTH.bk2", info)


    def test_short_blank(self):
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / "LUCK.bk2"
            v.write_bytes(bink(frames=1800, w=40, h=20, num=30, den=1))
            out = Path(d) / "frames"
            ba.main(["video-frames", str(v), "--out", str(out), "--seconds", "1"])
            self.assertEqual(len(list(out.glob("frame_*.png"))), 30)


class TestPerk(unittest.TestCase):
    def test_copies_default_under_failing_names(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            default = d / "PerkClip_Default.swf"
            default.write_bytes(b"FWS\x0a" + b"default clip")
            names = d / "failing.txt"
            names.write_text("PerkClip_1d1a62.swf\nInterface\\Components\\VaultBoys\\Perks\\PerkClip_4b259  # by path, no extension\n"
                             "PerkClip_Default.swf\n\n# comment only\n")
            out = d / "mod"
            ba.main(["perk", "--default", str(default), "--names", str(names), "--out", str(out)])
            got = sorted(p.name for p in (out / ba.PERK_DIR).glob("*.swf"))
            self.assertEqual(got, ["PerkClip_1d1a62.swf", "PerkClip_4b259.swf"])
            self.assertEqual((out / ba.PERK_DIR / "PerkClip_1d1a62.swf").read_bytes(), default.read_bytes())

    def test_refuses_non_flash_default(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "x.swf").write_bytes(b"not flash")
            (d / "n.txt").write_text("PerkClip_1.swf\n")
            with self.assertRaises(SystemExit):
                ba.main(["perk", "--default", str(d / "x.swf"), "--names", str(d / "n.txt"), "--out", str(d / "o")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
