#!/usr/bin/env python3
"""Contact sheets for image review: many numbered thumbnails per page, plus an index.

Pure Python (standard library only), so it runs on the helper server as-is. Input is
PNG files: textures converted on the PC with Microsoft's texconv (see
Export-ReviewImages.ps1), video frames from RAD Video Tools, perk-card frames from
JPEXS. Thumbnails sit on a grey/white checkerboard so transparent parts show.

  python3 contact_sheet.py IN_DIR [IN_DIR ...] --out OUT_DIR
                           [--match REGEX] [--thumb 192] [--cols 8] [--rows 6]

Writes OUT_DIR/sheet-001.png, ... and OUT_DIR/index.csv (sheet, tile, file).
Unreadable files (interlaced PNGs, other formats) are listed in index.csv as skipped.
These sheets can show mature material: they belong in spoilers/scans/, not for the player.
"""

import argparse
import csv
import re
import struct
import sys
import zlib
from pathlib import Path

PNG_SIG = b"\x89PNG\r\n\x1a\n"

# 3x5 digit glyphs for tile numbers
DIGITS = {
    "0": ["111", "101", "101", "101", "111"], "1": ["010", "110", "010", "010", "111"],
    "2": ["111", "001", "111", "100", "111"], "3": ["111", "001", "111", "001", "111"],
    "4": ["101", "101", "111", "001", "001"], "5": ["111", "100", "111", "001", "111"],
    "6": ["111", "100", "111", "101", "111"], "7": ["111", "001", "010", "010", "010"],
    "8": ["111", "101", "111", "101", "111"], "9": ["111", "101", "111", "001", "111"],
}


# ---------- PNG read / write ----------

def read_png(data):
    """-> (width, height, rows) with rows = list of bytearray RGBA, 8 bits per channel."""
    if data[:8] != PNG_SIG:
        raise ValueError("not a PNG")
    pos, idat, palette, trns = 8, [], None, None
    width = height = depth = ctype = interlace = None
    while pos < len(data):
        (length,) = struct.unpack_from(">I", data, pos)
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, ctype, _, _, interlace = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            palette = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if width is None:
        raise ValueError("no IHDR")
    if interlace:
        raise ValueError("interlaced PNG not supported")
    if depth not in (8, 16) and not (ctype == 3 and depth == 8):
        raise ValueError(f"bit depth {depth} not supported")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    bpp = channels * (depth // 8)
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat))
    rows, prev = [], bytearray(stride)
    p = 0
    for _ in range(height):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        elif f != 0:
            raise ValueError(f"bad filter {f}")
        rows.append(line)
        prev = line
    out = []
    step = depth // 8
    for line in rows:
        rgba = bytearray(width * 4)
        for x in range(width):
            s = line[x * bpp:(x + 1) * bpp:step] if step > 1 else line[x * bpp:(x + 1) * bpp]
            if ctype == 6:
                r, g, b, a = s
            elif ctype == 2:
                r, g, b = s
                a = 255
            elif ctype == 0:
                r = g = b = s[0]
                a = 255
            elif ctype == 4:
                r = g = b = s[0]
                a = s[1]
            else:
                r, g, b = palette[s[0]]
                a = trns[s[0]] if trns and s[0] < len(trns) else 255
            rgba[x * 4:x * 4 + 4] = bytes((r, g, b, a))
        out.append(rgba)
    return width, height, out


def write_png_rgba(width, height, rgba_rows):
    raw = b"".join(b"\0" + bytes(r) for r in rgba_rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    return (PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def write_png(width, height, rgb_rows):
    raw = b"".join(b"\0" + bytes(r) for r in rgb_rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    return (PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


# ---------- thumbnails and sheets ----------

def thumbnail(w, h, rows, size):
    """Fit inside size x size (aspect kept), 2x2 supersampled, over a checkerboard. -> RGB rows."""
    scale = max(w, h) / size
    tw, th = max(1, int(w / scale)), max(1, int(h / scale))
    ox, oy = (size - tw) // 2, (size - th) // 2
    out = []
    for y in range(size):
        line = bytearray(size * 3)
        for x in range(size):
            bg = 200 if ((x // 8) + (y // 8)) % 2 else 235
            r = g = b = bg
            if ox <= x < ox + tw and oy <= y < oy + th:
                acc = [0, 0, 0, 0]
                for sy in (0.25, 0.75):
                    for sx in (0.25, 0.75):
                        px = min(w - 1, int((x - ox + sx) * scale))
                        py = min(h - 1, int((y - oy + sy) * scale))
                        q = rows[py][px * 4:px * 4 + 4]
                        a = q[3] / 255
                        acc[0] += q[0] * a + bg * (1 - a)
                        acc[1] += q[1] * a + bg * (1 - a)
                        acc[2] += q[2] * a + bg * (1 - a)
                r, g, b = (int(acc[0] / 4), int(acc[1] / 4), int(acc[2] / 4))
            line[x * 3:x * 3 + 3] = bytes((r, g, b))
        out.append(line)
    return out


def draw_number(rows, x0, y0, n, scale=2):
    text = str(n)
    w = (len(text) * 4 + 1) * scale
    h = 7 * scale
    for y in range(h):
        for x in range(w):
            rows[y0 + y][(x0 + x) * 3:(x0 + x) * 3 + 3] = b"\x00\x00\x00"
    for i, ch in enumerate(text):
        for gy, bits in enumerate(DIGITS[ch]):
            for gx, bit in enumerate(bits):
                if bit == "1":
                    for dy in range(scale):
                        for dx in range(scale):
                            x = x0 + (1 + i * 4 + gx) * scale + dx
                            y = y0 + (1 + gy) * scale + dy
                            rows[y][x * 3:x * 3 + 3] = b"\xff\xff\x00"


def build_sheets(files, out, thumb=192, cols=8, rows_per=6, gap=4):
    out.mkdir(parents=True, exist_ok=True)
    index = [["sheet", "tile", "file", "status"]]
    per = cols * rows_per
    good = []
    for f in files:
        try:
            good.append((f, read_png(f.read_bytes())))
        except Exception as e:      # one bad file mustn't stop the rest
            index.append(["", "", str(f), f"skipped: {e}"])
    sheets = 0
    for start in range(0, len(good), per):
        batch = good[start:start + per]
        sheets += 1
        nrows = (len(batch) + cols - 1) // cols
        W, H = cols * (thumb + gap) + gap, nrows * (thumb + gap) + gap
        canvas = [bytearray(b"\x30" * (W * 3)) for _ in range(H)]
        for k, (f, (w, h, px)) in enumerate(batch):
            tile = start + k + 1
            x0 = gap + (k % cols) * (thumb + gap)
            y0 = gap + (k // cols) * (thumb + gap)
            for y, line in enumerate(thumbnail(w, h, px, thumb)):
                canvas[y0 + y][x0 * 3:(x0 + thumb) * 3] = line
            draw_number(canvas, x0 + 2, y0 + 2, tile)
            index.append([f"sheet-{sheets:03d}.png", tile, str(f), "ok"])
        (out / f"sheet-{sheets:03d}.png").write_bytes(write_png(W, H, canvas))
    with open(out / "index.csv", "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(index)
    return sheets, len(good), len(files) - len(good)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--match", help="only files whose path matches this regex (case-insensitive)")
    ap.add_argument("--thumb", type=int, default=192)
    ap.add_argument("--cols", type=int, default=8)
    ap.add_argument("--rows", type=int, default=6)
    a = ap.parse_args(argv)
    rx = re.compile(a.match, re.I) if a.match else None
    files = []
    for d in a.inputs:
        for p in sorted(Path(d).rglob("*")):
            if p.is_file() and p.suffix.lower() == ".png" and (rx is None or rx.search(str(p))):
                files.append(p)
    sheets, ok, bad = build_sheets(files, Path(a.out), a.thumb, a.cols, a.rows)
    print(f"{ok} images on {sheets} sheets, {bad} skipped -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
