#!/usr/bin/env python3
"""Tests for make_reports.py. Run: python3 -I scripts/report/tests/test_make_reports.py

Reuses the verifier's synthetic worlds (everything landed / everything failed), runs the
verifier, then the report generator, and checks the verdict and that both documents
are spoiler-free (no ids, editor ids, cell names or matched words).
"""

import codecs
import csv
import re
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent / "verify"))
import make_reports as mr  # noqa: E402
import verify_build as vb  # noqa: E402
import test_verify_build as tv  # noqa: E402

TEMPLATE = HERE.parent / "remaining-manual.template.csv"
EVIDENCE_TEMPLATE = HERE.parent / "evidence.template.csv"


def evidence_file(path, status):
    rows = list(csv.DictReader(open(EVIDENCE_TEMPLATE, encoding="utf-8")))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["area", "evidence", "status", "date"])
        w.writeheader()
        for r in rows:
            r["status"], r["date"] = status, ("2026-12-10" if status else "")
            w.writerow(r)


class TestReports(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def build(self, good, evidence_status):
        world_dir = self.d / ("good" if good else "bad")
        world_dir.mkdir()
        w = tv.World(world_dir, good)
        vb.main(w.args())
        ev = self.d / "evidence.csv"
        evidence_file(ev, evidence_status)
        out, sp = self.d / "reports", self.d / "spoilers"
        rc = mr.main(["--verify", str(world_dir / "out"), "--manual", str(TEMPLATE), "--evidence", str(ev),
                      "--out", str(out), "--spoilers-out", str(sp)])
        return rc, (out / "remaining-list.md").read_text(), (out / "confidence-report.md").read_text(), \
            (sp / "remaining-details.md").read_text()

    def assert_spoiler_free(self, *docs):
        for doc in docs:
            for bad in ("030001", "010001", "0A0001", "GoreBag", "SkinNaked", "CannibalRank", "IdleSmoke",
                        codecs.decode("shpx", "rot13"), codecs.decode("qnza", "rot13"), "Fallout4.esm"):
                self.assertNotIn(bad.lower(), doc.lower(), f"{bad!r} leaked into a spoiler-free report")

    def test_ready_when_everything_proven(self):
        rc, rem, conf, det = self.build(True, "PASS")
        self.assertEqual(rc, 0, conf)
        self.assertIn("READY FOR YOUR DECISION", conf)
        self.assertIn("## Tier 1: must be gone (0)", rem)
        self.assertIn("Story themes", rem)                       # by-design items are always listed
        self.assertNotIn("| **Low** |", conf)
        self.assertNotIn("| **Not yet checked** |", conf)
        self.assert_spoiler_free(rem, conf)

    def test_not_ready_when_things_failed(self):
        rc, rem, conf, det = self.build(False, "PASS")
        self.assertEqual(rc, 1)
        self.assertIn("NOT READY", conf)
        self.assertIn("| **Low** |", conf)
        self.assertNotIn("## Tier 1: must be gone (0)", rem)
        self.assertIn("| flagged |", rem)                        # shared gore material = flagged, needs a decision
        self.assertIn("| not fixed |", rem)
        self.assertIn("Strong language", rem)
        self.assert_spoiler_free(rem, conf)
        self.assertIn("GoreBag", det)                            # the details file does say what it is

    def test_not_ready_until_reviews_done(self):
        rc, rem, conf, det = self.build(True, "")               # blank status = review not done
        self.assertEqual(rc, 1)
        self.assertIn("NOT READY", conf)
        self.assertIn("| **Not yet checked** |", conf)
        self.assertIn("gore image review: not done yet", conf)

    def test_one_item_per_thing(self):
        rc, rem, conf, det = self.build(False, "PASS")
        self.assertEqual(rem.count("| Perks |"), 1)          # 4 problems with one perk = 1 item
        self.assertNotIn("| ? |", rem)

    def test_ids_stable_and_sequential(self):
        rc, rem, conf, det = self.build(False, "PASS")
        ids = [l.split("|")[1].strip() for l in rem.splitlines() if l.startswith("| R")]
        self.assertEqual(ids, [f"R{n:03d}" for n in range(1, len(ids) + 1)])
        self.assertEqual(len(ids), len(re.findall(r"^\| R\d{3} \|", det, re.M)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
