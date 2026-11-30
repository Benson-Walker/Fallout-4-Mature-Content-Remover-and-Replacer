#!/usr/bin/env python3
"""Write the two documents read before a first launch (workflow Final gate A):

  remaining-list.md     what is still in the game above the Teen line, item by item:
                        id, type, base game or add-on, kind of place, status, why.
                        SPOILER-FREE: no names, no lines, no places.
  confidence-report.md  per Tier 1 area: what proved it, how confident that makes us,
                        and the verdict (READY FOR YOUR DECISION / NOT READY).
                        SPOILER-FREE.
  remaining-details.md  (into --spoilers-out) what each id actually is. Mature material.

  python3 make_reports.py --verify <verify_build out dir> --manual remaining-manual.csv
                          [--evidence evidence.csv] --out DIR --spoilers-out spoilers/scans

--manual    hand-kept items (columns: tier, type, dlc, place, group, why, details), e.g.
            the by-design items from remaining-manual.template.csv plus anything the
            reviews found. "details" is the only column that may name things.
--evidence  checks the tools can't run themselves (columns: area, evidence, status, date),
            e.g. the image reviews, the kill-camera mod's file check, the pre-launch test.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

DLC = {
    "fallout4.esm": "Base game", "dlcrobot.esm": "Automatron", "dlcworkshop01.esm": "Wasteland Workshop",
    "dlccoast.esm": "Far Harbor", "dlcworkshop02.esm": "Contraptions Workshop",
    "dlcworkshop03.esm": "Vault-Tec Workshop", "dlcnukaworld.esm": "Nuka-World",
}
KIND_PLACE = {
    "INFO": "a spoken line", "PROMPT": "a dialogue choice", "TERM": "a terminal", "BOOK": "a note or book",
    "NOTE": "a holotape or note", "MESG": "a message", "LSCR": "a loading screen", "QUST": "a quest's text",
    "NPC_": "a character's name", "WEAP": "an item name", "ARMO": "an item name", "MISC": "an item name",
    "ALCH": "an item name", "PERK": "a perk's text",
}
# verifier check (name prefix) -> (type, kind of place, spoiler-free reason)
CHECKS = [
    ("Text: no Tier 1", "Words in text", None, "a word above the Teen line is still in the text"),
    ("Alcohol and tobacco names", "Item names", "an item name", "not renamed yet"),
    ("Voice mutes", "Words in voice", "a spoken line (audio)", "the planned mute didn't land"),
    ("Perks", "Perks", "a perk", "not stripped, locked or renamed as planned"),
    ("Flirt options", "Flirting", "a dialogue choice", "still selectable"),
    ("Smoking", "Smoking", "an animation", "not blocked"),
    ("Revealing clothing", "Revealing clothing", "clothing", "still handed out"),
    ("Gore: listed props", "Gore props", "a placed object", "still visible"),
    ("Gore: materials that couldn't", "Gore in scenery", "scenery shared with normal models",
     "can't be blanked without hiding ordinary things too"),
    ("Gore: materials skipped", "Gore in scenery", "a scenery material", "skipped by the blanking tool"),
    ("Gore containers", "Gore containers", "a container", "still has its gore look"),
    ("Gore in merged scenery: shared materials hidden", "Gore in scenery", "merged scenery", "the hiding step didn't run for this area"),
    ("Gore in merged scenery: areas where normal", "Gore in scenery", "merged scenery shared with normal objects",
     "can't be hidden without hiding ordinary things in this area"),
    ("Unclothed bodies", "Unclothed bodies", "the look of an unclothed body", "still the painted-on underwear"),
]
# Tier 1 areas: (area, verifier checks it needs, hand-kept evidence it needs)
AREAS = [
    ("Swearing, slurs and sexual words in text", ["Text: no Tier 1"], []),
    ("Swearing, slurs and sexual words in voice lines", ["Voice mutes"], ["voice mute pilot"]),
    ("Flirting and romance", ["Flirt options"], ["romance entries hidden"]),
    ("Revealing clothing", ["Revealing clothing"], ["clothing image review"]),
    ("Unclothed bodies", ["Unclothed bodies"], ["undergarment models checked"]),
    ("Gore props and decorations", ["Gore: listed props", "Gore: materials that couldn't", "Gore: materials skipped",
                                    "Gore containers?", "Gore in merged scenery: shared?", "Gore in merged scenery: areas?"],
     ["gore image review"]),
    ("Combat gore, blood and kill cameras", [], ["profile gore settings", "kill-camera mod checked"]),
    ("Cannibalism", ["Perks"], []),
    ("Smoking", ["Smoking"], []),
    ("Videos, perk cards and loading screens", [], ["video and perk-card review", "loading screens handled"]),
    ("Alcohol and tobacco names", ["Alcohol and tobacco names"], []),
]
GROUP_ORDER = {"not fixed": 0, "flagged": 1, "avoidable": 2, "softened": 3, "unavoidable": 4, "by design": 5}


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check_info(check_name):
    for prefix, typ, place, why in CHECKS:
        if check_name.startswith(prefix):
            return typ, place, why
    return "Other", "unspecified", "see details"


def dlc_of(where):
    m = re.search(r"([\w\-]+\.es[mpl])", where or "", re.I)
    if not m:
        return "—"
    p = m.group(1).lower()
    return DLC.get(p, "Creation Club" if p.startswith("cc") else "Other plugin")


def remaining_items(details, manual):
    items = []
    merged = {}                       # one item per (check, place in the game), however many problems
    for d in details:
        key = (d["check"], d["where"])
        if key in merged:
            merged[key]["details"] += f" + {d['what']}"
            continue
        typ, place, why = check_info(d["check"])
        if place is None:                                   # text check: kind is the first word
            kind = (d["where"] or "").split(" ", 1)[0]
            place = KIND_PLACE.get(kind, "text")
            cat = (d["what"] or "").split(":", 1)[0]
            typ = {"strong-language": "Strong language", "mild-language": "Mild language", "blasphemy": "Blasphemy",
                   "slurs": "Slurs", "sexual": "Sexual words"}.get(cat, typ)
        group = "flagged" if d["status"] == "WARN" else "not fixed"
        item = {"tier": "1", "type": typ, "dlc": dlc_of(d["where"]), "place": place, "group": group,
                "why": why, "details": f"{d['check']} | {d['where']} | {d['what']}"}
        merged[key] = item
        items.append(item)
    for m in manual:
        items.append({"tier": (m.get("tier") or "2").strip(), "type": m.get("type", ""), "dlc": m.get("dlc", ""),
                      "place": m.get("place", ""), "group": (m.get("group") or "").strip().lower(),
                      "why": m.get("why", ""), "details": m.get("details", "")})
    items.sort(key=lambda i: (i["tier"], GROUP_ORDER.get(i["group"], 9), i["type"], i["dlc"], i["place"], i["details"]))
    for n, i in enumerate(items, 1):
        i["id"] = f"R{n:03d}"
    return items


def confidence(results, evidence):
    by_check = results.get("checks", [])
    ev = {}
    for e in evidence:
        if (e.get("status") or "").strip().upper() in ("PASS", "FAIL", "WARN"):   # blank = not done yet
            ev.setdefault(e["area"].strip().lower(), []).append(e)
    rows = []
    for area, needs, manual_needs in AREAS:
        proofs, missing, worst = [], [], "PASS"
        for prefix in needs:
            optional = prefix.endswith("?")            # only runs when there's something to check
            prefix = prefix.rstrip("?")
            got = [c for c in by_check if c["name"].startswith(prefix)]
            if not got and not optional:
                missing.append(f"automatic check not run ({prefix.rstrip(':')})")
            for c in got:
                proofs.append(f"{c['status']}: {c['name']}")
                worst = "FAIL" if c["status"] == "FAIL" else ("WARN" if c["status"] == "WARN" and worst != "FAIL" else worst)
        for need in manual_needs:
            got = [e for e in ev.get(need.lower(), [])]
            if not got:
                missing.append(f"{need}: not done yet")
            for e in got:
                st = e["status"].strip().upper()
                proofs.append(f"{st}: {need} ({e.get('date', '').strip() or 'no date'})")
                worst = "FAIL" if st == "FAIL" else ("WARN" if st == "WARN" and worst != "FAIL" else worst)
        if worst == "FAIL":
            level = "Low"
        elif missing:
            level = "Not yet checked"
        elif worst == "WARN":
            level = "Medium"
        else:
            level = "High"
        rows.append({"area": area, "level": level, "proofs": proofs, "missing": missing})
    return rows


def write_reports(items, conf, out, spoilers_out):
    out.mkdir(parents=True, exist_ok=True)
    spoilers_out.mkdir(parents=True, exist_ok=True)

    def table(rows):
        t = ["| Id | Type | Base game / add-on | Kind of place | Status | Why |", "|---|---|---|---|---|---|"]
        t += [f"| {i['id']} | {i['type']} | {i['dlc']} | {i['place']} | {i['group']} | {i['why']} |" for i in rows]
        return t if rows else ["None."]

    t1 = [i for i in items if i["tier"] == "1"]
    t2 = [i for i in items if i["tier"] == "2" and i["group"] not in ("by design", "unavoidable")]
    design = [i for i in items if i["tier"] == "2" and i["group"] in ("by design", "unavoidable")]
    lines = ["# Remaining list", "",
             "What is still in the game above the Teen line. Spoiler-free: each item says what *kind* of",
             "thing it is and where *kind of* place, never what happens. The id leads to the details",
             "(in `spoilers/`), only if you choose to look.", "",
             f"## Tier 1: must be gone ({len(t1)})", "",
             "Each one is fixed before the first launch, or you accept it by id (write it in the decision log)."]
    lines += [""] + table(t1)
    lines += ["", f"## Tier 2: reduced, a few leftovers OK ({len(t2)})", ""] + table(t2)
    lines += ["", f"## Part of the game by design or by your decisions ({len(design)})", ""] + table(design)
    (out / "remaining-list.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    blocked = [r for r in conf if r["level"] in ("Low", "Not yet checked")]
    open_t1 = [i for i in t1 if i["group"] == "not fixed"]
    flagged = [i for i in t1 if i["group"] == "flagged"]
    verdict = "READY FOR YOUR DECISION" if not blocked and not open_t1 else "NOT READY"
    c = ["# Confidence report", "",
         f"**Verdict: {verdict}.**", ""]
    if verdict == "NOT READY":
        if blocked:
            c.append(f"- {len(blocked)} Tier 1 area(s) not proven yet (Low or Not yet checked, below).")
        if open_t1:
            c.append(f"- {len(open_t1)} Tier 1 item(s) on the remaining list are not fixed.")
    else:
        c.append("Every Tier 1 area is proven and no Tier 1 item is open.")
        if flagged:
            c.append(f"{len(flagged)} flagged Tier 1 item(s) need your decision by id (remaining list).")
    c += ["", "Even at High, a word scan can't see meaning: mild innuendo or a dark scene in clean",
          "words can remain (Tier 2). This report says what was checked and how, never \"clean\".", "",
          "| Tier 1 area | Confidence | Evidence | Still to do |", "|---|---|---|---|"]
    for r in conf:
        c.append(f"| {r['area']} | **{r['level']}** | {'<br>'.join(r['proofs']) or '—'} | {'<br>'.join(r['missing']) or '—'} |")
    c += ["", "Levels: **High** = every automatic check and review passed. **Medium** = passed with",
          "something flagged. **Not yet checked** = a check or review hasn't been done. **Low** = a check failed."]
    (out / "confidence-report.md").write_text("\n".join(c) + "\n", encoding="utf-8")

    s = ["# Remaining list: details", "", "⚠ SPOILERS / MATURE MATERIAL. What each remaining-list id actually is.", "",
         "| Id | Details |", "|---|---|"]
    s += [f"| {i['id']} | {i['details'].replace('|', '/') or '—'} |" for i in items]
    (spoilers_out / "remaining-details.md").write_text("\n".join(s) + "\n", encoding="utf-8")
    return verdict


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verify", required=True)
    ap.add_argument("--manual", required=True)
    ap.add_argument("--evidence")
    ap.add_argument("--out", required=True)
    ap.add_argument("--spoilers-out", required=True)
    a = ap.parse_args(argv)
    v = Path(a.verify)
    if not (v / "verify_results.json").exists():
        sys.exit(f"No verify_results.json in {v}: run scripts/verify/verify_build.py first")
    results = json.loads((v / "verify_results.json").read_text())
    details = read_csv(v / "verify_details.csv") if (v / "verify_details.csv").exists() else []
    items = remaining_items(details, read_csv(a.manual))
    conf = confidence(results, read_csv(a.evidence) if a.evidence else [])
    verdict = write_reports(items, conf, Path(a.out), Path(a.spoilers_out))
    print(f"{verdict}: {len(items)} remaining items, reports in {a.out}")
    return 0 if verdict == "READY FOR YOUR DECISION" else 1


if __name__ == "__main__":
    sys.exit(main())
