#!/usr/bin/env python3
"""Tests for contact_sheet.py. Run: python3 -I scripts/imagereview/test_contact_sheet.py"""

import csv
import os
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contact_sheet as cs  # noqa: E402


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else (b if pb <= pc else c)


def encode(width, height, ctype, raw_rows, filters, palette=None, trns=None):
    """Encode raw pixel rows (bytes per the colour type) with the given filter per row."""
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    out, prev = b"", bytes(len(raw_rows[0]))
    for y, row in enumerate(raw_rows):
        f = filters[y % len(filters)]
        enc = bytearray(len(row))
        for i in range(len(row)):
            a = row[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            pred = {0: 0, 1: a, 2: b, 3: (a + b) >> 1, 4: paeth(a, b, c)}[f]
            enc[i] = (row[i] - pred) & 255
        out += bytes([f]) + bytes(enc)
        prev = row

    def chunk(k, body):
        return struct.pack(">I", len(body)) + k + body + struct.pack(">I", zlib.crc32(k + body) & 0xFFFFFFFF)
    data = cs.PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, ctype, 0, 0, 0))
    if palette:
        data += chunk(b"PLTE", b"".join(bytes(p) for p in palette))
    if trns:
        data += chunk(b"tRNS", trns)
    return data + chunk(b"IDAT", zlib.compress(out)) + chunk(b"IEND", b"")


def gradient_rgba(w, h):
    return [bytes(v for x in range(w) for v in ((x * 37) % 256, (y * 53) % 256, (x * y) % 256, (x + y * 7) % 256))
            for y in range(h)]


class TestPngDecode(unittest.TestCase):
    def test_all_filters_rgba(self):
        w, h = 13, 11
        rows = gradient_rgba(w, h)
        data = encode(w, h, 6, rows, [0, 1, 2, 3, 4])
        W, H, got = cs.read_png(data)
        self.assertEqual((W, H), (w, h))
        self.assertEqual([bytes(r) for r in got], rows)

    def test_rgb_grey_greyalpha_palette(self):
        w, h = 5, 4
        rgb = [bytes(v for x in range(w) for v in (x * 10, y * 20, 7)) for y in range(h)]
        _, _, got = cs.read_png(encode(w, h, 2, rgb, [4, 1]))
        self.assertEqual(bytes(got[2][4:8]), bytes((10, 40, 7, 255)))
        grey = [bytes((x * 50) for x in range(w)) for y in range(h)]
        _, _, got = cs.read_png(encode(w, h, 0, grey, [3]))
        self.assertEqual(bytes(got[1][8:12]), bytes((100, 100, 100, 255)))
        ga = [bytes(v for x in range(w) for v in (x * 50, 128)) for y in range(h)]
        _, _, got = cs.read_png(encode(w, h, 4, ga, [2]))
        self.assertEqual(bytes(got[0][4:8]), bytes((50, 50, 50, 128)))
        pal = [(255, 0, 0), (0, 255, 0)]
        idx = [bytes((x % 2) for x in range(w)) for y in range(h)]
        _, _, got = cs.read_png(encode(w, h, 3, idx, [0], palette=pal, trns=b"\x00"))
        self.assertEqual(bytes(got[0][0:4]), bytes((255, 0, 0, 0)))      # transparent red
        self.assertEqual(bytes(got[0][4:8]), bytes((0, 255, 0, 255)))

    def test_rejects_non_png(self):
        with self.assertRaises(ValueError):
            cs.read_png(b"DDS " + bytes(200))

    def test_write_read_round_trip(self):
        rgb = [bytearray(bytes((x, y, 9)) * 1)[0:3] * 1 for x in range(1) for y in range(1)]
        data = cs.write_png(1, 1, [bytearray(b"\x0a\x14\x1e")])
        _, _, got = cs.read_png(data)
        self.assertEqual(bytes(got[0]), bytes((10, 20, 30, 255)))


class TestSheets(unittest.TestCase):
    def test_sheets_and_index(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            src = d / "in" / "textures"
            src.mkdir(parents=True)
            for i in range(11):
                w, h = 40 + i * 3, 30 + i
                (src / f"img{i:02d}.png").write_bytes(encode(w, h, 6, gradient_rgba(w, h), [i % 5]))
            (src / "broken.png").write_bytes(b"not a png")
            (src / "skip.txt").write_text("x")
            out = d / "out"
            sheets, ok, bad = cs.build_sheets(sorted(src.glob("*.png")), out, thumb=64, cols=4, rows_per=2)
            self.assertEqual((sheets, ok, bad), (2, 11, 1))
            self.assertTrue((out / "sheet-001.png").exists() and (out / "sheet-002.png").exists())
            W, H, _ = cs.read_png((out / "sheet-001.png").read_bytes())
            self.assertEqual((W, H), (4 * 68 + 4, 2 * 68 + 4))
            W2, H2, _ = cs.read_png((out / "sheet-002.png").read_bytes())
            self.assertEqual(H2, 1 * 68 + 4)                     # 3 left over -> one row
            with open(out / "index.csv") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(sum(r["status"] == "ok" for r in rows), 11)
            self.assertTrue(any(r["status"].startswith("skipped") for r in rows))
            nine = next(r for r in rows if r["tile"] == "9")
            self.assertEqual(nine["sheet"], "sheet-002.png")

    def test_transparent_shows_checkerboard(self):
        w = h = 16
        clear = [bytes(w * 4) for _ in range(h)]                # fully transparent
        t = cs.thumbnail(w, h, [bytearray(r) for r in clear], 32)
        self.assertIn(bytes(t[0][0:3]), (b"\xeb\xeb\xeb", b"\xc8\xc8\xc8"))

    def test_number_label_drawn(self):
        rows = [bytearray(b"\x30" * (40 * 3)) for _ in range(20)]
        cs.draw_number(rows, 0, 0, 7)
        self.assertIn(b"\xff\xff\x00", b"".join(rows))


if __name__ == "__main__":
    unittest.main(verbosity=2)
