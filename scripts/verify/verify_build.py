#!/usr/bin/env python3
"""Check, independently of the build scripts, that each change actually landed.

Reads only outputs: a text export and a survey taken AFTER the build (FO4Edit, with the
whole Teen profile loaded), the lists the scripts used, and the tools' own reports. Give
whichever inputs exist; each enables its checks. Runs on the helper server.

  python3 verify_build.py --out DIR [--export TeenText_export_after.tsv] [--survey DIR]
      [--names teen-patch-names.txt] [--perks teen-patch-perks.txt]
      [--smoking teen-patch-smoking.txt] [--outfits teen-patch-outfits.txt]
      [--gore teen-patch-gore.txt] [--gore-manual ids.txt] [--gore-report blank_report.csv]
      [--precombine-report precombine_report.csv]
      [--undergarments teen-patch-undergarments.txt]
      [--mute-plan mute_plan.csv --voice-report voicemute_report.csv] [--lists DIR]

Writes DIR/verify_summary.txt (counts only: spoiler-free, fine to read),
DIR/verify_results.json (the same, for scripts/report/make_reports.py) and
DIR/verify_details.csv (what failed and where: mature material, stays in spoilers/).
Exit code 0 = no FAIL, 1 = at least one FAIL, 2 = nothing was checked (not a pass).
"""

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "textscan"))
import textscan  # noqa: E402

PASS, FAIL, WARN = "PASS", "FAIL", "WARN"


class Report:
    def __init__(self):
        self.checks = []          # (name, status, summary)
        self.details = []         # (check, status, where, what)

    def add(self, name, problems, ok_text, warn=False, note=""):
        status = PASS if not problems else (WARN if warn else FAIL)
        text = ok_text if not problems else f"{len(problems)} {'to look at' if warn else 'problems'}"
        self.checks.append((name, status, text + (f" ({note})" if note else "")))
        for where, what in problems:
            self.details.append((name, status, where, what))

    def failed(self):
        return any(s == FAIL for _, s, _ in self.checks)


def read_csv(path, delimiter=","):
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def list_lines(path):
    out = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def form_id(s):
    """'form:Fallout4.esm:0A1B2C' or 'Fallout4.esm:0a1b2c' -> 'fallout4.esm:0a1b2c'"""
    s = s.strip().lower()
    if s.startswith("form:"):
        s = s[5:]
    plugin, _, lid = s.rpartition(":")
    return f"{plugin}:{lid.zfill(6)}"


def extra(row):
    return dict(kv.split("=", 1) for kv in (row.get("extra") or "").split(";") if "=" in kv)


# ---------------- checks ----------------

def check_text(rep, rows, pats):
    bad, review = [], Counter()
    for r in rows:
        for s, e, cat, sure, m in textscan.find_hits(r.get("text", "") or "", pats):
            if sure and cat in textscan.MUTE_CATEGORIES:
                bad.append((f"{r.get('kind')} {r.get('plugin')}:{r.get('local_id')} {r.get('context', '')}", f"{cat}: {m}"))
            elif not sure:
                review[cat] += 1
    note = "broad words left for the reading pass: " + ", ".join(f"{c} {n}" for c, n in sorted(review.items())) if review else ""
    rep.add("Text: no Tier 1 words left (subtitles, prompts, terminals, notes, names)", bad, "none left", note=note)


def check_names(rep, rows, names_file):
    full = [r for r in rows if r.get("kind") in ("ALCH", "MISC") and "FULL" in (r.get("context") or "")]
    by_name = Counter((r.get("text") or "").strip().lower() for r in full)
    by_id = {f"{r.get('plugin', '').lower()}:{(r.get('local_id') or '').lower().zfill(6)}": (r.get("text") or "").strip() for r in full}
    bad = []
    for line in list_lines(names_file):
        if "=>" not in line:
            continue
        old, new = (x.strip() for x in line.split("=>", 1))
        if old.lower().startswith("form:"):
            got = by_id.get(form_id(old))
            if got is None:
                bad.append((old, "item not found in the export"))
            elif got != new:
                bad.append((old, "not renamed"))
        else:
            if by_name.get(old.lower()):
                bad.append((old, "old name still present"))
            if not by_name.get(new.lower()):
                bad.append((new, "new name not found"))
    rep.add("Alcohol and tobacco names", bad, "all renamed")


def check_voice(rep, plan, report):
    by_line = {}
    for r in report:
        key = (r["plugin"].lower(), r["local_id"].lower(), str(r["response"]))
        by_line.setdefault(key, []).append(r["status"])
    bad = []
    for p in plan:
        key = (p["plugin"].lower(), p["local_id"].lower(), str(p["response"]))
        st = by_line.get(key)
        if not st:
            bad.append((":".join(key), "not processed"))
        elif any(s.startswith("ERROR") for s in st):
            bad.append((":".join(key), "error while muting"))
        elif not any(s == "muted" or s.startswith("no voice file") for s in st):
            bad.append((":".join(key), "not muted (" + "; ".join(sorted(set(st))) + ")"))
    rep.add("Voice mutes: every planned line muted", bad, f"{len(plan)} lines checked")


def check_perks(rep, perks_csv, perks_file):
    rows = {r["editor_id"].lower(): r for r in perks_csv}
    bad = []
    for line in list_lines(perks_file):
        parts = [x.strip() for x in line.split("|")]
        if len(parts) < 4 or parts[0].startswith("<"):
            continue
        edid, mode, name, _desc = parts[:4]
        r = rows.get(edid.lower())
        if r is None:
            bad.append((edid, "perk not found in the survey"))
            continue
        x = extra(r)
        if "strip" in mode and x.get("effects") not in ("0", ""):
            bad.append((edid, f"still has effects ({x.get('effects')})"))
        if "lock" in mode:
            if x.get("blocked") != "yes":
                bad.append((edid, "not locked (no never-true condition)"))
            try:
                if int(x.get("level") or 0) < 255:
                    bad.append((edid, f"level requirement only {x.get('level')}"))
            except ValueError:
                bad.append((edid, "level unreadable"))
        if name != "-" and r.get("name") != name:
            bad.append((edid, "name not changed"))
    rep.add("Perks: stripped / locked / renamed as listed", bad, "as listed")


def check_flirt(rep, flirt_csv):
    bad = [(r["info_id"], "flirt option still selectable") for r in flirt_csv if r.get("blocked") != "yes"]
    rep.add("Flirt options hidden", bad, f"{len(flirt_csv)} hidden")


def check_smoking(rep, smoking_csv, smoking_file):
    rows = {r["id"].lower(): r for r in smoking_csv if r.get("sig") == "IDLE"}
    bad = []
    for line in list_lines(smoking_file):
        rid = form_id(line)
        r = rows.get(rid)
        if r is not None and extra(r).get("blocked") != "yes":
            bad.append((rid, "smoking animation not blocked"))
    rep.add("Smoking animations blocked", bad, "as listed",
            note="placed markers/furniture are checked by the gore-style placed-copy counts")


def check_outfits(rep, outfits_csv, outfits_file):
    used = {}
    for r in outfits_csv:
        used[(r.get("id") or "").lower()] = r.get("used_in_outfits", "")
    bad = []
    for line in list_lines(outfits_file):
        if "=>" not in line:
            continue
        src = form_id(line.split("=>", 1)[0])
        if src in used and used[src] not in ("", "0"):
            bad.append((src, f"revealing item still in {used[src]} outfits"))
    rep.add("Revealing clothing swapped out of every outfit", bad, "none left in outfits")


def check_gore(rep, gore_objects, gore_refs, gore_file, manual_ids, blank_report, precombine_report=None):
    edid_of = {(r.get("id") or "").lower(): r.get("editor_id", "") for r in gore_objects}
    lines = list_lines(gore_file)
    switched = [l for l in lines if "=>" not in l]
    swapped = [l.split("=>", 1) for l in lines if "=>" in l]
    wanted = {edid_of.get(form_id(l), "").lower() for l in switched} - {""}
    manual = {form_id(x) for x in manual_ids}
    visible, pre = [], 0
    for r in gore_refs:
        if (r.get("base_editor_id") or "").lower() not in wanted:
            continue
        rid = form_id(r.get("ref_id", ""))
        if r.get("already_off") == "yes":
            continue
        if r.get("in_precombine") == "yes":
            pre += 1
        elif rid not in manual:
            visible.append((rid, f"still on: {r.get('base_editor_id')}"))
    rep.add("Gore: listed props switched off outside merged meshes", visible, "none left on",
            note=f"{pre} copies inside merged meshes, left to the material blanking")
    model_of = {(r.get("id") or "").lower(): (r.get("model") or "") for r in gore_objects}

    def same(a, b):
        n = lambda p: p.replace("\\", "/").lower().strip().lstrip("/").removeprefix("meshes/")
        return n(a) == n(b)
    bad = []
    for src, model in swapped:
        cur = model_of.get(form_id(src))
        if cur is not None and not same(cur, model):
            bad.append((form_id(src), "container still has its gore model"))
    if swapped:
        rep.add("Gore containers: harmless look, loot kept", bad, f"{len(swapped)} swapped")
    if precombine_report is not None:
        normal = [(f"{r['cell']} {r['material']}", r["detail"]) for r in precombine_report
                  if r["status"].startswith("skipped: normal objects")]
        broken = [(f"{r['cell']} {r['material']}", r["detail"]) for r in precombine_report
                  if r["status"].startswith("skipped") and not r["status"].startswith("skipped: normal objects")]
        hidden = sum(1 for r in precombine_report if r["status"] == "hidden")
        rep.add("Gore in merged scenery: shared materials hidden where only gore uses them", broken,
                f"{hidden} area/material pair(s) hidden")
        rep.add("Gore in merged scenery: areas where normal objects share the material", normal, "none",
                warn=True, note="these go on the remaining list, or get a targeted rebuild of that area")
    if blank_report is not None:
        shared = [] if precombine_report is not None else \
            [(r["material"], r["detail"]) for r in blank_report if r["status"].startswith("skipped: shared")]
        other = [(r["material"], r["status"]) for r in blank_report
                 if r["status"].startswith("skipped") and not r["status"].startswith("skipped: shared")]
        rep.add("Gore: materials that couldn't be blanked because normal models use them", shared,
                "none" if precombine_report is None else "handled per area by the merged-scenery step",
                warn=True, note="these go on the remaining list or need a targeted fix")
        rep.add("Gore: materials skipped for other reasons", other, "none")


def check_skins(rep, skins_csv, undergarments_file):
    rows = {(r.get("id") or "").lower(): r for r in skins_csv if r.get("sig") == "ARMO"}
    bad = []
    for line in list_lines(undergarments_file):
        sid = form_id(line.split("|", 1)[0])
        r = rows.get(sid)
        if r is None:
            bad.append((sid, "skin not found in the survey"))
        elif "teenundergarment" not in extra(r).get("addons", "").lower():
            bad.append((sid, "skin still uses the painted-on underwear"))
    rep.add("Unclothed bodies use the white undergarments", bad, "every listed skin")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--export")
    ap.add_argument("--survey")
    ap.add_argument("--lists", default=str(textscan.DEFAULT_LISTS))
    for opt in ("names", "perks", "smoking", "outfits", "gore", "gore-manual", "gore-report", "precombine-report",
                "undergarments", "mute-plan", "voice-report"):
        ap.add_argument("--" + opt)
    a = ap.parse_args(argv)
    rep = Report()
    sv = Path(a.survey) if a.survey else None

    def survey(name):
        p = sv / f"TeenSurvey_{name}.csv" if sv else None
        return read_csv(p) if p and p.exists() else None

    if a.export:
        rows = read_csv(a.export, delimiter="\t")
        check_text(rep, rows, textscan.load_lists(a.lists))
        if a.names:
            check_names(rep, rows, a.names)
    if a.mute_plan and a.voice_report:
        check_voice(rep, read_csv(a.mute_plan), read_csv(a.voice_report))
    if a.perks and survey("perks") is not None:
        check_perks(rep, survey("perks"), a.perks)
    if survey("flirt") is not None:
        check_flirt(rep, survey("flirt"))
    if a.smoking and survey("smoking") is not None:
        check_smoking(rep, survey("smoking"), a.smoking)
    if a.outfits and survey("outfits") is not None:
        check_outfits(rep, survey("outfits"), a.outfits)
    if a.gore and survey("gore_objects") is not None and survey("gore_refs") is not None:
        manual = list_lines(a.gore_manual) if a.gore_manual else []
        check_gore(rep, survey("gore_objects"), survey("gore_refs"), a.gore, manual,
                   read_csv(a.gore_report) if a.gore_report else None,
                   read_csv(a.precombine_report) if a.precombine_report else None)
    if a.undergarments and survey("skins") is not None:
        check_skins(rep, survey("skins"), a.undergarments)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = ["Build verification: counts only (spoiler-free)", ""]
    for name, status, text in rep.checks:
        lines.append(f"[{status}] {name}: {text}")
    if not rep.checks:
        lines.append("No checks ran: give at least one input.")
    n_fail = sum(s == FAIL for _, s, _ in rep.checks)
    if not rep.checks:
        lines += ["", "RESULT: NOTHING CHECKED (this is not a pass)"]
    else:
        lines += ["", f"RESULT: {'FAIL' if n_fail else 'PASS'} ({len(rep.checks)} checks, {n_fail} failed)"]
    (out / "verify_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "verify_results.json").write_text(json.dumps({
        "checks": [{"name": n, "status": s, "summary": t,
                    "problems": sum(1 for d in rep.details if d[0] == n)} for n, s, t in rep.checks]
    }, indent=2), encoding="utf-8")
    with open(out / "verify_details.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["check", "status", "where", "what"])
        w.writerows(rep.details)
    print("\n".join(lines))
    if not rep.checks:
        return 2
    return 1 if rep.failed() else 0


if __name__ == "__main__":
    sys.exit(main())
