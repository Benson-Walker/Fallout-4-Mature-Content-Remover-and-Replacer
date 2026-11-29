#!/usr/bin/env python3
"""Build the "Teen Gore Blanks" mod: gore materials made invisible at their original paths.

Replacing a material file at its original path also changes objects baked into the
game's merged ("precombined") meshes, because those still point at that path. So this
reaches gore that switching objects off can't.

  python gore_blank.py --list gore-materials.txt --materials C:\\Modding\\work\\materials
                       --out "C:\\Modding\\MO2\\mods\\Teen Gore Blanks"
                       [--meshes C:\\Modding\\work\\meshes --gore-meshes gore-meshes.txt] [--dry-run]

--list         material paths to blank, one per line (e.g. Materials\\SetDressing\\X.bgsm),
               chosen after the image review. # = comment.
--materials    the game's material archive(s) unpacked with BSArch (read only).
--meshes       the mesh archive(s) unpacked (read only): every model that uses each
               material is found. A material that ANY model outside --gore-meshes uses is
               NOT blanked (it would hide ordinary things too: corpse props that share
               skin materials with living people are the classic case). Merged meshes
               (Meshes\\PreCombined\\) don't count: they contain everything.
--gore-meshes  model paths known to be gore (from the survey's TeenSurvey_gore_objects.csv).
Writes only into --out, plus blank_report.csv there.
"""

import argparse
import csv
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgsm  # noqa: E402

INVISIBLE_TEX = "TeenPatch/Invisible_d.dds"     # relative to Data\Textures


def norm(p):
    """Lower-case, forward slashes, no leading 'data/'."""
    p = p.strip().replace("\\", "/").lower()
    while p.startswith("/"):
        p = p[1:]
    if p.startswith("data/"):
        p = p[5:]
    return p


def read_list(path):
    out = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            out.append(norm(line))
    return out


def find_ci(root, rel):
    """root/rel matched case-insensitively, part by part."""
    cur = Path(root)
    for part in Path(rel).parts:
        nxt = cur / part
        if not nxt.exists():
            try:
                nxt = next((c for c in cur.iterdir() if c.name.lower() == part.lower()), None)
            except OSError:
                return None
            if nxt is None:
                return None
        cur = nxt
    return cur if cur.is_file() else None


def material_users(meshes_root, materials):
    """{material: set of mesh paths (normalised) whose bytes mention it}."""
    pats = {}
    for m in materials:
        short = m[len("materials/"):] if m.startswith("materials/") else m
        pats[m] = [short.encode("latin-1"), short.replace("/", "\\").encode("latin-1")]
    users = {m: set() for m in materials}
    root = Path(meshes_root)
    for nif in root.rglob("*"):
        if nif.suffix.lower() != ".nif" or not nif.is_file():
            continue
        low = nif.read_bytes().lower()
        rel = norm(str(nif.relative_to(root)))
        for m, ps in pats.items():
            if any(p in low for p in ps):
                users[m].add(rel)
    return users


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", required=True)
    ap.add_argument("--materials", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--meshes")
    ap.add_argument("--gore-meshes")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    out = Path(a.out)
    for src in (a.materials, a.meshes):
        if src and (out.resolve() == Path(src).resolve() or Path(src).resolve() in out.resolve().parents):
            sys.exit("--out must not be inside an unpacked game folder")
    wanted = read_list(a.list)
    gore_meshes = set(read_list(a.gore_meshes)) if a.gore_meshes else set()
    users = material_users(a.meshes, wanted) if a.meshes else None
    if users is None and not a.dry_run:
        print("No --meshes: shared materials can't be checked, so nothing will be written (dry run).")
        a.dry_run = True

    report = [["material", "status", "detail"]]
    n_ok = n_skip = 0
    for m in wanted:
        if not m.endswith(".bgsm"):
            report.append([m, "skipped", "not a .bgsm (effect materials are handled separately)"])
            n_skip += 1
            continue
        src = find_ci(a.materials, m)
        if src is None:
            report.append([m, "skipped", "not found in the unpacked materials"])
            n_skip += 1
            continue
        if users is not None:
            others = sorted(u for u in users[m]
                            if u not in gore_meshes and not u.startswith("meshes/precombined/"))
            if others:
                report.append([m, "skipped: shared", "also used by: " + "; ".join(others[:10]) +
                               (f" (+{len(others) - 10} more)" if len(others) > 10 else "")])
                n_skip += 1
                continue
        try:
            new = bgsm.make_invisible(src.read_bytes(), INVISIBLE_TEX)
        except ValueError as e:
            report.append([m, "skipped", f"unreadable material: {e}"])
            n_skip += 1
            continue
        if not a.dry_run:
            dst = out / Path(m)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(new)
        n_ok += 1
        used = len(users[m]) if users is not None else "not checked"
        report.append([m, "would blank" if a.dry_run else "blanked", f"models using it: {used}"])

    if not a.dry_run and n_ok:
        tex = out / "textures" / Path(INVISIBLE_TEX.lower())
        tex.parent.mkdir(parents=True, exist_ok=True)
        tex.write_bytes(bgsm.transparent_dds())
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "blank_report.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(report)
    if users is None:
        print("WARNING: --meshes not given: shared materials were NOT checked; nothing was written.")
    print(f"Materials {'to blank' if a.dry_run else 'blanked'}: {n_ok}  skipped: {n_skip}  "
          f"report: {out / 'blank_report.csv'}")
    return 0 if users is not None else 2


if __name__ == "__main__":
    sys.exit(main())
