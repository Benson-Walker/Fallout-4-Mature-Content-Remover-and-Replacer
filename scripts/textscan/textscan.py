#!/usr/bin/env python3
"""Scan the game's exported text for mature content, and plan the voice mutes.

Runs anywhere with Python 3.8+, over the TSV files written by
scripts/fo4edit/TeenPatch_ExportText.pas. Reads only; writes into --out:

  summary.txt     COUNTS ONLY: spoiler-free, fine to read
  hits.csv        every match with its line (mature material: stays in spoilers/)
  mute_plan.csv   for voiced dialogue: where in each line to mute (fractions of the
                  line's length; the audio step turns them into seconds + margin)
  subtitle_edits.tsv  the same lines' subtitles with the muted words as "--"
                  (read by scripts/fo4edit/TeenPatch_Subtitles.pas)
  text_edits.tsv  every OTHER text field with such a word (terminals, notes, books,
                  messages, names, dialogue-wheel prompts), same "--" treatment
                  (read by scripts/fo4edit/TeenPatch_TextEdits.pas)

  python3 textscan.py EXPORT.tsv [EXPORT2.tsv ...] [--out DIR] [--lists DIR] [--keep-mild]

Word lists: one regex per line in spoilers/wordlists/*.txt, matched as whole words,
case-insensitive. A leading "~" marks a broad word: reported as "review", never muted
automatically. The file name is the category.
"""

import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
DEFAULT_LISTS = PROJECT / "spoilers" / "wordlists"
DEFAULT_OUT = PROJECT / "spoilers" / "scans"

# Categories that get muted in voiced lines (sure matches only).
MUTE_CATEGORIES = {"strong-language", "mild-language", "blasphemy", "slurs", "sexual"}   # mild added: decision 19
WHOLE_LINE_SHARE = 0.5   # mute the whole line if more than this share would be muted
WHOLE_LINE_WORDS = 3     # ...or if the line is this short and has a sure hit
FIELDS = ["kind", "plugin", "local_id", "editor_id", "context", "response", "text"]


class Pattern:
    __slots__ = ("category", "sure", "source", "rx")

    def __init__(self, category, sure, source):
        self.category, self.sure, self.source = category, sure, source
        self.rx = re.compile(r"(?<![A-Za-z0-9])(?:%s)(?![A-Za-z0-9])" % source, re.IGNORECASE)


def load_lists(folder):
    pats = []
    for f in sorted(Path(folder).glob("*.txt")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            sure = not line.startswith("~")
            src = line.lstrip("~").strip()
            try:
                pats.append(Pattern(f.stem, sure, src))
            except re.error as e:
                sys.exit(f"{f.name}:{n}: bad pattern {src!r}: {e}")
    if not pats:
        sys.exit(f"No word lists found in {folder}")
    return pats


def normalise(text):
    return (text.replace("’", "'").replace("‘", "'")
                .replace("“", '"').replace("”", '"'))


def find_hits(text, pats):
    """[(start, end, category, sure, matched_text)], overlapping matches kept once (sure wins)."""
    text = normalise(text)
    found = []
    for p in pats:
        for m in p.rx.finditer(text):
            found.append((m.start(), m.end(), p.category, p.sure, m.group(0)))
    found.sort(key=lambda h: (h[0], not h[3], -(h[1] - h[0])))
    out, last_end = [], -1
    for h in found:
        if h[0] >= last_end:
            out.append(h)
            last_end = h[1]
        elif h[3] and out and not out[-1][3] and h[0] == out[-1][0]:
            out[-1] = h
    return out


def mute_windows(text, hits):
    """Merge sure hits in mute categories into [start_frac, end_frac] windows of the line."""
    text = normalise(text)
    n = max(len(text), 1)
    spans = sorted((s, e) for s, e, cat, sure, _ in hits if sure and cat in MUTE_CATEGORIES)
    merged = []
    for s, e in spans:
        if merged and s - merged[-1][1] <= 3:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    wins = [(round(s / n, 3), round(e / n, 3)) for s, e in merged]
    words = len(text.split())
    muted = sum(e - s for s, e in wins)
    whole = bool(wins) and (muted > WHOLE_LINE_SHARE or words <= WHOLE_LINE_WORDS)
    return wins, whole


def subtitle_text(text, hits):
    """The line with every sure hit in a mute category replaced by "--"."""
    text = normalise(text)
    out, pos = [], 0
    for s, e, cat, sure, _ in sorted(hits):
        if sure and cat in MUTE_CATEGORIES and s >= pos:
            out.append(text[pos:s])
            out.append("--")
            pos = e
    out.append(text[pos:])
    return "".join(out)


def read_rows(paths):
    for p in paths:
        with open(p, encoding="utf-8-sig", errors="replace", newline="") as f:
            r = csv.DictReader(f, delimiter="\t")
            missing = [c for c in ("kind", "text") if c not in (r.fieldnames or [])]
            if missing:
                sys.exit(f"{p}: missing columns {missing}; expected {FIELDS}")
            for row in r:
                yield row


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exports", nargs="+")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--lists", default=str(DEFAULT_LISTS))
    ap.add_argument("--keep-mild", action="store_true", help="don't mute mild language (decision 19 mutes it)")
    a = ap.parse_args(argv)
    if a.keep_mild:
        MUTE_CATEGORIES.discard("mild-language")

    pats = load_lists(a.lists)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    n_rows = n_hit_rows = 0
    sure_by_cat, review_by_cat = Counter(), Counter()
    rows_by_kind, hit_rows_by_kind = Counter(), Counter()
    hits_by_plugin = Counter()
    n_mute_lines = n_whole = 0

    with open(out / "hits.csv", "w", newline="", encoding="utf-8") as hf, \
         open(out / "mute_plan.csv", "w", newline="", encoding="utf-8") as mf, \
         open(out / "subtitle_edits.tsv", "w", newline="", encoding="utf-8") as sf, \
         open(out / "text_edits.tsv", "w", newline="", encoding="utf-8") as tf:
        hw, mw, sw = csv.writer(hf), csv.writer(mf), csv.writer(sf, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        sw.writerow(["plugin", "local_id", "response", "new_text"])
        tw = csv.writer(tf, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        tw.writerow(["sig", "plugin", "local_id", "field", "new_text"])
        n_text_edits = 0
        hw.writerow(["kind", "plugin", "local_id", "editor_id", "context", "response",
                     "category", "confidence", "match", "text"])
        mw.writerow(["plugin", "local_id", "response", "whole_line", "windows", "matches"])
        for row in read_rows(a.exports):
            n_rows += 1
            kind = row.get("kind", "")
            rows_by_kind[kind] += 1
            text = row.get("text", "") or ""
            hits = find_hits(text, pats)
            if not hits:
                continue
            n_hit_rows += 1
            hit_rows_by_kind[kind] += 1
            hits_by_plugin[row.get("plugin", "")] += len(hits)
            for s, e, cat, sure, m in hits:
                (sure_by_cat if sure else review_by_cat)[cat] += 1
                hw.writerow([kind, row.get("plugin", ""), row.get("local_id", ""), row.get("editor_id", ""),
                             row.get("context", ""), row.get("response", ""), cat,
                             "sure" if sure else "review", m, text])
            if kind != "INFO" and any(su and c in MUTE_CATEGORIES for s, e, c, su, m in hits):
                sig, field = ("INFO", "RNAM") if kind == "PROMPT" else (kind, row.get("context", ""))
                tw.writerow([sig, row.get("plugin", ""), row.get("local_id", ""), field,
                             subtitle_text(text, hits).replace("\t", " ")])
                n_text_edits += 1
            if kind == "INFO":
                wins, whole = mute_windows(text, hits)
                if wins:
                    n_mute_lines += 1
                    n_whole += whole
                    mw.writerow([row.get("plugin", ""), row.get("local_id", ""), row.get("response", ""),
                                 "yes" if whole else "no",
                                 ";".join(f"{s:.3f}-{e:.3f}" for s, e in wins),
                                 ";".join(m for s, e, c, su, m in hits if su and c in MUTE_CATEGORIES)])
                    sw.writerow([row.get("plugin", ""), row.get("local_id", ""), row.get("response", ""),
                                 subtitle_text(text, hits).replace("\t", " ")])

    cats = sorted(set(sure_by_cat) | set(review_by_cat))
    lines = ["Text scan: counts only (spoiler-free)", "",
             f"Text entries scanned:           {n_rows}",
             f"Entries with at least one hit:  {n_hit_rows}", "",
             "Hits by category (sure / needs review):"]
    lines += [f"  {c:<18} {sure_by_cat[c]:>6} / {review_by_cat[c]:>6}" for c in cats] or ["  none"]
    lines += ["", "Entries with hits, by kind of text:"]
    lines += [f"  {k or '?':<6} {hit_rows_by_kind[k]:>6} of {rows_by_kind[k]}" for k in sorted(rows_by_kind)]
    lines += ["", "Hits by plugin (base game / DLC):"]
    lines += [f"  {p or '?':<34} {c:>6}" for p, c in hits_by_plugin.most_common()] or ["  none"]
    lines += ["", f"Voiced lines to mute:           {n_mute_lines}",
              f"  of which muted whole:         {n_whole}",
              f"Other text fields to edit:      {n_text_edits}",
              f"Mute categories: {', '.join(sorted(MUTE_CATEGORIES))}"]
    (out / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nDetails (mature material) in {out}: hits.csv, mute_plan.csv, subtitle_edits.tsv, text_edits.tsv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
