#!/usr/bin/env python3
"""Tests for voicemute.py with synthetic voice files. Run: python3 -I test_voicemute.py

xWMAEncode is Windows-only, so the codec is replaced by a stand-in that wraps WAV
bytes in a fake XWMA RIFF. The real codec gets tested on the PC.
"""

import array
import csv
import io
import os
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voicemute as vm  # noqa: E402

RATE, AMP = 22050, 10000


def make_wav(seconds=2.0, channels=1):
    n = int(seconds * RATE)
    s = array.array("h", [AMP] * (n * channels))
    if sys.byteorder == "big":
        s.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(s.tobytes())
    return buf.getvalue()


def samples(wav_bytes):
    with wave.open(io.BytesIO(wav_bytes), "rb") as w:
        a = array.array("h")
        a.frombytes(w.readframes(w.getnframes()))
        if sys.byteorder == "big":
            a.byteswap()
        return a, w.getnchannels()


def at(wav_bytes, t):
    s, ch = samples(wav_bytes)
    return s[int(t * RATE) * ch]


class FakeXwma:
    """'XWMA' RIFF whose body is the WAV bytes, so decode/encode round-trip exactly."""
    def encode(self, wav):
        return b"RIFF" + struct.pack("<I", len(wav) + 4) + b"XWMA" + wav

    def decode(self, xwm):
        assert xwm[8:12] == b"XWMA"
        return xwm[12:]


LIP = b"LIPDATA-" * 10


class TestFuz(unittest.TestCase):
    def test_round_trip(self):
        audio = FakeXwma().encode(make_wav())
        lip, a2 = vm.split_fuz(vm.build_fuz(LIP, audio))
        self.assertEqual(lip, LIP)
        self.assertEqual(a2, audio)

    def test_rejects_non_fuz(self):
        with self.assertRaises(ValueError):
            vm.split_fuz(b"RIFF....WAVE")

    def test_padding_after_lip(self):
        audio = FakeXwma().encode(make_wav(0.5))
        data = b"FUZE" + struct.pack("<II", 1, len(LIP)) + LIP + b"\0\0\0\0" + audio
        _, a2 = vm.split_fuz(data)
        self.assertEqual(a2, audio)

    def test_file_name(self):
        self.assertEqual(vm.file_name("0566b8", "1"), "000566B8_1.fuz")
        self.assertEqual(vm.file_name("abc", "2"), "00000ABC_2.fuz")


class TestMute(unittest.TestCase):
    def test_window_with_margin(self):
        new, muted, dur = vm.mute_wav(make_wav(2.0), [(0.4, 0.5)], False)
        self.assertAlmostEqual(dur, 2.0, places=2)
        # margin = 0.30 + 0.06*2 = 0.42 s each side -> about 0.38 s .. 1.42 s
        self.assertEqual(at(new, 1.0), 0)
        self.assertEqual(at(new, 0.5), 0)
        self.assertEqual(at(new, 0.2), AMP)
        self.assertEqual(at(new, 1.8), AMP)
        self.assertAlmostEqual(muted, 1.04, delta=0.02)

    def test_fades_are_soft(self):
        new, _, _ = vm.mute_wav(make_wav(2.0), [(0.4, 0.5)], False)
        s, _ = samples(new)
        start = int(0.38 * RATE)
        self.assertTrue(0 < s[start + 2] < AMP)     # inside the fade, not a hard jump

    def test_whole_line(self):
        new, muted, dur = vm.mute_wav(make_wav(1.0), [], True)
        s, _ = samples(new)
        self.assertEqual(max(abs(x) for x in s), 0)
        self.assertAlmostEqual(muted, dur, places=2)

    def test_stereo(self):
        new, _, _ = vm.mute_wav(make_wav(2.0, channels=2), [(0.4, 0.5)], False)
        s, ch = samples(new)
        i = int(1.0 * RATE) * ch
        self.assertEqual((s[i], s[i + 1]), (0, 0))

    def test_windows_merge_and_clamp(self):
        w = vm.seconds_windows([(0.0, 0.05), (0.1, 0.15), (0.95, 1.0)], 1.0, False)
        self.assertEqual(w[0][0], 0.0)
        self.assertEqual(w[-1][1], 1.0)
        self.assertEqual(len(w), 1)          # gaps under MERGE_GAP_S are joined: no sliver of speech left
        w2 = vm.seconds_windows([(0.0, 0.05), (0.9, 1.0)], 3.0, False)
        self.assertEqual(len(w2), 2)         # far apart on a long line: two separate mutes

    def test_length_unchanged(self):
        src = make_wav(1.7)
        new, _, _ = vm.mute_wav(src, [(0.2, 0.3)], False)
        self.assertEqual(len(samples(new)[0]), len(samples(src)[0]))

    def test_process_fuz_keeps_lip(self):
        data = vm.build_fuz(LIP, FakeXwma().encode(make_wav(2.0)))
        new, _, _ = vm.process_fuz(data, [(0.4, 0.5)], False, FakeXwma())
        lip, audio = vm.split_fuz(new)
        self.assertEqual(lip, LIP)
        self.assertEqual(audio[8:12], b"XWMA")
        self.assertEqual(at(FakeXwma().decode(audio), 1.0), 0)


class TestEndToEnd(unittest.TestCase):
    def test_plan_to_mod(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            voices, mod, out = d / "voices", d / "LanguageFilter", d / "out"
            good = vm.build_fuz(LIP, FakeXwma().encode(make_wav(2.0)))
            for vt in ("NPCMTest", "NPCFTest"):
                p = voices / "Sound/Voice/Fallout4.esm" / vt / "000566B8_1.fuz"
                p.parent.mkdir(parents=True)
                p.write_bytes(good)
            # another mod has its own version of one copy (lower-case path, as on disk)
            ov = mod / "sound/voice/fallout4.esm/npcmtest/000566b8_1.fuz"
            ov.parent.mkdir(parents=True)
            ov_lip = b"OTHERLIP"
            ov.write_bytes(vm.build_fuz(ov_lip, FakeXwma().encode(make_wav(2.0))))
            plan = d / "mute_plan.csv"
            with open(plan, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["plugin", "local_id", "response", "whole_line", "windows", "matches"])
                w.writerow(["Fallout4.esm", "0566B8", "1", "no", "0.400-0.500", "x"])
                w.writerow(["Fallout4.esm", "0FFFFF", "1", "yes", "", "x"])       # no voice file
            rc = vm.main(["--plan", str(plan), "--voices", str(voices), "--out", str(out),
                          "--override", str(mod)], codec=FakeXwma())
            self.assertEqual(rc, 0)
            m = out / "Sound/Voice/Fallout4.esm/NPCMTest/000566B8_1.fuz"
            f2 = out / "Sound/Voice/Fallout4.esm/NPCFTest/000566B8_1.fuz"
            self.assertTrue(m.exists() and f2.exists())
            self.assertEqual(vm.split_fuz(m.read_bytes())[0], ov_lip)     # took the other mod's version
            self.assertEqual(vm.split_fuz(f2.read_bytes())[0], LIP)
            # the unpacked game files are untouched
            self.assertEqual((voices / "Sound/Voice/Fallout4.esm/NPCFTest/000566B8_1.fuz").read_bytes(), good)
            with open(out / "voicemute_report.csv") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(sorted(r["status"] for r in rows),
                             ["muted", "muted", "no voice file (unvoiced?)"])

    def test_check_mode_measures_silence(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            voices, out = d / "voices", d / "out"
            p = voices / "Sound/Voice/Fallout4.esm/NPCMTest/000566B8_1.fuz"
            p.parent.mkdir(parents=True)
            p.write_bytes(vm.build_fuz(LIP, FakeXwma().encode(make_wav(2.0))))
            plan = d / "plan.csv"
            with open(plan, "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["plugin", "local_id", "response", "whole_line", "windows", "matches"])
                w.writerow(["Fallout4.esm", "0566B8", "1", "no", "0.400-0.500", "x"])
            vm.main(["--plan", str(plan), "--voices", str(voices), "--out", str(out)], codec=FakeXwma())
            self.assertEqual(vm.main(["--plan", str(plan), "--voices", str(voices), "--out", str(out), "--check"],
                                     codec=FakeXwma()), 0)
            # an UNmuted file in the output must be caught
            q = out / "Sound/Voice/Fallout4.esm/NPCMTest/000566B8_1.fuz"
            q.write_bytes(vm.build_fuz(LIP, FakeXwma().encode(make_wav(2.0))))
            self.assertEqual(vm.main(["--plan", str(plan), "--voices", str(voices), "--out", str(out), "--check"],
                                     codec=FakeXwma()), 1)

    def test_out_inside_voices_refused(self):
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / "voices"
            v.mkdir()
            plan = Path(d) / "p.csv"
            plan.write_text("plugin,local_id,response,whole_line,windows,matches\n")
            with self.assertRaises(SystemExit):
                vm.main(["--plan", str(plan), "--voices", str(v), "--out", str(v / "x")], codec=FakeXwma())


if __name__ == "__main__":
    unittest.main(verbosity=2)
