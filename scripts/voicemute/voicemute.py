#!/usr/bin/env python3
"""Mute the planned windows of voice lines (decision 10) and write them as a new mod.

Input: mute_plan.csv from scripts/textscan (one row per voiced line: plugin, local_id,
response, whole_line, windows "0.420-0.510;..."). Output: rebuilt .fuz files (original
lip-sync data + muted audio) under --out, laid out as Sound\\Voice\\<plugin>\\<voice
type>\\<file>.fuz, ready to be an MO2 mod (loose files override the game's archives).

  python voicemute.py --plan mute_plan.csv --voices C:\\Modding\\work\\voices
                      --xwma C:\\Modding\\Tools\\xWMAEncode.exe
                      --out "C:\\Modding\\MO2\\mods\\Teen Voice Mutes"
                      [--override "C:\\Modding\\MO2\\mods\\Fallout 4 Language Filter"] [--dry-run]

--voices: the game's voice archives unpacked with BSArch (read only).
--override: mod folders to take a line from first, if they have their own version
            (highest priority first), so we mute on top of another mod's edit.
Never writes outside --out. Writes voicemute_report.csv into --out.

A file is <INFO form id, load byte 00>_<response number>.fuz, e.g. 000566B8_1.fuz, and
the same line can exist for several voice types: every copy is muted.
"""

import argparse
import array
import csv
import io
import os
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

FADE_S = 0.010          # fade in/out at each window edge, to avoid clicks
MARGIN_S = 0.30         # fixed margin each side (the window is an estimate)
MARGIN_SHARE = 0.06     # plus this share of the line's length each side
MERGE_GAP_S = 0.15      # join mutes closer than this: a sliver of speech between them can leak part of a word


# ---------- .fuz ----------

def split_fuz(data):
    """FUZE | uint32 version | uint32 lip size | lip | audio (RIFF)."""
    if data[:4] != b"FUZE" or len(data) < 12:
        raise ValueError("not a FUZE file")
    _version, lip_len = struct.unpack_from("<II", data, 4)
    lip = data[12:12 + lip_len]
    audio = data[12 + lip_len:]
    if audio[:4] != b"RIFF":
        i = data.find(b"RIFF", 12 + lip_len)       # tolerate padding after the lip data
        if i < 0:
            raise ValueError("no RIFF audio after the lip data")
        audio = data[i:]
    return lip, audio


def build_fuz(lip, audio, version=1):
    return b"FUZE" + struct.pack("<II", version, len(lip)) + lip + audio


def riff_kind(audio):
    return audio[8:12] if audio[:4] == b"RIFF" else b""


# ---------- muting ----------

def seconds_windows(windows, duration, whole):
    """Fractions of the line -> (start, end) seconds, with margins, clamped and merged."""
    if whole:
        return [(0.0, duration)]
    margin = MARGIN_S + MARGIN_SHARE * duration
    out = []
    for s, e in windows:
        a = max(0.0, s * duration - margin)
        b = min(duration, e * duration + margin)
        if out and a - out[-1][1] <= MERGE_GAP_S:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def mute_wav(wav_bytes, windows, whole):
    """Silence the windows in 16-bit PCM WAV bytes. Returns (new bytes, muted seconds, duration)."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        params = w.getparams()
        if params.sampwidth != 2:
            raise ValueError(f"expected 16-bit PCM, got {8 * params.sampwidth}-bit")
        frames = w.readframes(params.nframes)
    ch, rate, n = params.nchannels, params.framerate, params.nframes
    samples = array.array("h")
    samples.frombytes(frames)
    if sys.byteorder == "big":
        samples.byteswap()
    duration = n / rate
    fade = max(1, int(FADE_S * rate))
    muted = 0.0
    for a, b in seconds_windows(windows, duration, whole):
        fa, fb = int(a * rate), min(n, int(round(b * rate)))
        muted += (fb - fa) / rate
        for f in range(fa, fb):
            if f < fa + fade and fa > 0:
                g = 1.0 - (f - fa + 1) / fade          # fade out into the silence
            elif f >= fb - fade and fb < n:
                g = (f - (fb - fade) + 1) / fade       # fade back in after it
            else:
                g = 0.0
            for c in range(ch):
                i = f * ch + c
                samples[i] = int(samples[i] * g)
    if sys.byteorder == "big":
        samples.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setparams(params)
        w.writeframes(samples.tobytes())
    return buf.getvalue(), muted, duration


# ---------- codec (xWMAEncode on the PC) ----------

class XwmaCodec:
    def __init__(self, exe):
        self.exe = str(exe)

    def _run(self, src_bytes, src_ext, dst_ext):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / ("in" + src_ext), Path(d) / ("out" + dst_ext)
            src.write_bytes(src_bytes)
            r = subprocess.run([self.exe, str(src), str(dst)], capture_output=True, text=True)
            if r.returncode != 0 or not dst.exists():
                raise RuntimeError(f"xWMAEncode failed: {r.stdout.strip()} {r.stderr.strip()}")
            return dst.read_bytes()

    def decode(self, xwm):
        return self._run(xwm, ".xwm", ".wav")

    def encode(self, wav):
        return self._run(wav, ".wav", ".xwm")


def process_fuz(data, windows, whole, codec):
    lip, audio = split_fuz(data)
    kind = riff_kind(audio)
    if kind == b"XWMA":
        wav = codec.decode(audio)
    elif kind == b"WAVE":
        wav = audio
    else:
        raise ValueError(f"unknown audio {kind!r}")
    new_wav, muted, duration = mute_wav(wav, windows, whole)
    new_audio = codec.encode(new_wav) if kind == b"XWMA" else new_wav
    return build_fuz(lip, new_audio), muted, duration


# ---------- independent check of finished files ----------

def loudest_in_windows(wav_bytes, windows, whole):
    """Peak |sample| inside the mute windows, fades excluded. 0 = silent."""
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        p = w.getparams()
        frames = w.readframes(p.nframes)
    s = array.array("h")
    s.frombytes(frames)
    if sys.byteorder == "big":
        s.byteswap()
    fade = int(FADE_S * p.framerate) + 1
    peak = 0
    for a, b in seconds_windows(windows, p.nframes / p.framerate, whole):
        fa, fb = int(a * p.framerate), min(p.nframes, int(round(b * p.framerate)))
        for f in range(fa + (fade if fa > 0 else 0), fb - (fade if fb < p.nframes else 0)):
            for c in range(p.nchannels):
                peak = max(peak, abs(s[f * p.nchannels + c]))
    return peak


def check_output(out, plan_path, codec, limit=64):
    """Decode every finished .fuz and measure its mute windows. limit: allowed peak
    (lossy re-encoding leaves a faint residue; real speech peaks in the thousands)."""
    rows = []
    with open(plan_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            name = file_name(row["local_id"], row["response"])
            for p in Path(out).rglob("*.fuz"):
                if p.name.lower() == name.lower():
                    lip, audio = split_fuz(p.read_bytes())
                    wav = codec.decode(audio) if riff_kind(audio) == b"XWMA" else audio
                    peak = loudest_in_windows(wav, parse_windows(row.get("windows", "")),
                                              row.get("whole_line", "").lower() == "yes")
                    rows.append([str(p.relative_to(out)), peak, "silent" if peak <= limit else "NOT SILENT"])
    with open(Path(out) / "voicemute_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "peak_in_windows", "result"])
        w.writerows(rows)
    bad = sum(r[2] != "silent" for r in rows)
    print(f"Checked {len(rows)} files: {len(rows) - bad} silent in every window, {bad} not.")
    return 1 if bad or not rows else 0


# ---------- plan ----------

def parse_windows(s):
    out = []
    for part in (s or "").split(";"):
        part = part.strip()
        if part:
            a, b = part.split("-")
            out.append((float(a), float(b)))
    return out


def file_name(local_id, response):
    return f"00{local_id.strip().upper().zfill(6)}_{int(response)}.fuz"


def index_voices(root):
    """lower 'plugin/name' -> [relative paths 'Sound/Voice/<plugin>/<type>/<name>']."""
    idx = {}
    root = Path(root)
    for p in root.rglob("*.fuz"):
        rel = p.relative_to(root)
        parts = rel.parts
        if len(parts) >= 5 and parts[0].lower() == "sound" and parts[1].lower() == "voice":
            key = f"{parts[2].lower()}/{parts[-1].lower()}"
            idx.setdefault(key, []).append(Path(*parts))
    return idx


def find_case_insensitive(base, rel):
    """base/rel, matching each part case-insensitively (Windows doesn't care; Linux tests do)."""
    cur = Path(base)
    for part in rel.parts:
        if (cur / part).exists():
            cur = cur / part
            continue
        try:
            hit = next((c for c in cur.iterdir() if c.name.lower() == part.lower()), None)
        except OSError:
            return None
        if hit is None:
            return None
        cur = hit
    return cur if cur.is_file() else None


def main(argv=None, codec=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--voices", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--xwma", help="path to xWMAEncode.exe (needed unless --dry-run)")
    ap.add_argument("--override", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="don't mute: decode the files already in --out and measure the windows")
    a = ap.parse_args(argv)
    if a.check:
        if codec is None:
            if not a.xwma or not Path(a.xwma).is_file():
                sys.exit("--check needs --xwma to decode")
            codec = XwmaCodec(a.xwma)
        return check_output(a.out, a.plan, codec)

    out = Path(a.out)
    voices = Path(a.voices)
    if out.resolve() == voices.resolve() or voices.resolve() in out.resolve().parents:
        sys.exit("--out must not be inside the unpacked voices folder")
    if codec is None and not a.dry_run:
        if not a.xwma or not Path(a.xwma).is_file():
            sys.exit("--xwma must point to xWMAEncode.exe")
        codec = XwmaCodec(a.xwma)

    idx = index_voices(voices)
    out.mkdir(parents=True, exist_ok=True)
    report = [["plugin", "local_id", "response", "file", "source", "status", "muted_s", "duration_s"]]
    n_lines = n_files = n_missing = n_err = 0
    with open(a.plan, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            n_lines += 1
            plugin, lid, resp = row["plugin"], row["local_id"], row["response"]
            whole = row.get("whole_line", "").strip().lower() == "yes"
            wins = parse_windows(row.get("windows", ""))
            name = file_name(lid, resp)
            rels = idx.get(f"{plugin.lower()}/{name.lower()}", [])
            if not rels:
                n_missing += 1
                report.append([plugin, lid, resp, name, "", "no voice file (unvoiced?)", "", ""])
                continue
            for rel in rels:
                src = None
                for ov in a.override:
                    src = find_case_insensitive(ov, rel)
                    if src:
                        break
                src_label = "override" if src else "game"
                src = src or (voices / rel)
                if a.dry_run:
                    report.append([plugin, lid, resp, str(rel), src_label, "would mute", "", ""])
                    n_files += 1
                    continue
                try:
                    new, muted, dur = process_fuz(src.read_bytes(), wins, whole, codec)
                    dst = out / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(new)
                    n_files += 1
                    report.append([plugin, lid, resp, str(rel), src_label, "muted", f"{muted:.2f}", f"{dur:.2f}"])
                except Exception as e:   # one bad file must not stop the rest
                    n_err += 1
                    report.append([plugin, lid, resp, str(rel), src_label, f"ERROR: {e}", "", ""])
    with open(out / "voicemute_report.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(report)
    print(f"Plan lines: {n_lines}  files {'to mute' if a.dry_run else 'muted'}: {n_files}  "
          f"lines without a voice file: {n_missing}  errors: {n_err}")
    print(f"Report: {out / 'voicemute_report.csv'}")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())
