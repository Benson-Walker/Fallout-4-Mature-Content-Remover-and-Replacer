#!/usr/bin/env python3
"""Hide gore baked into merged scenery when its material is shared with normal things.

gore_blank.py refuses materials that normal models also use (corpse props share skin
materials with living people). But merged ("precombined") scenery only ever contains
STATIC objects, never characters, so inside one area's merged scenery a shared material
may well be used by gore only. For each such area and material this tool:

  1. proves it: every object in that area's merged scenery whose model uses the material
     is a gore model (TeenSurvey_precombined_members.csv + the unpacked models);
     if anything normal there uses it (a statue, a mannequin...), the area is SKIPPED and reported
  2. writes an invisible copy of the material under a new name of EXACTLY the same length
     (Materials\\...\\<name ending _G>.bgsm)
  3. writes copies of that area's merged-scenery files with the material reference swapped
     to the copy (same length, so the file stays valid; shapes unchanged, so the area's
     visibility data stays valid)

The original material is untouched: living people and lootable corpses look as before.
Output goes into the Teen Gore Blanks mod; precombine_report.csv lists every decision.

  python precombine_blank.py --shared blank_report.csv --gore-refs TeenSurvey_gore_refs.csv
      --members TeenSurvey_precombined_members.csv --gore-meshes gore-meshes.txt
      --materials <unpacked materials> --meshes <unpacked meshes>
      --precombined Fallout4.esm=<unpacked meshes with Meshes\\PreCombined> [--precombined DLC...=...]
      --out "C:\\Modding\\MO2\\mods\\Teen Gore Blanks" [--dry-run]
"""

import argparse
import csv
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "undergarments"))
import bgsm  # noqa: E402
import nifpaths  # noqa: E402
from gore_blank import INVISIBLE_TEX, find_ci, material_users, norm, read_list  # noqa: E402

TAG = "_G"


def read_csv(p):
    with open(p, encoding="utf-8-sig", errors="replace", newline="") as f:
        return list(csv.DictReader(f))


def model_path(m):
    """Survey model paths are relative to Meshes\\ (as FO4Edit shows them): normalise to meshes/..."""
    m = norm(m)
    return m if m.startswith("meshes/") else "meshes/" + m


def cell_key(cid):
    """'Fallout4.esm:01F1A2' -> ('fallout4.esm', '01f1a2')"""
    plugin, _, lid = cid.strip().lower().rpartition(":")
    return plugin, lid.zfill(6)


def precombined_files(roots, plugin, lid):
    """Merged-scenery files for a cell: Meshes/PreCombined/[xx]<local id>_*.nif in that plugin's archive."""
    root = roots.get(plugin)
    if root is None:
        return None
    base = Path(root)
    for part in ("meshes", "precombined"):
        nxt = next((c for c in base.iterdir() if c.name.lower() == part), None) if base.is_dir() else None
        if nxt is None:
            return []
        base = nxt
    rx = re.compile(rf"^(?:[0-9a-f]{{2}})?{lid}_.*\.nif$", re.I)
    return sorted(p for p in base.iterdir() if p.is_file() and rx.match(p.name))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shared", required=True, help="gore_blank.py's blank_report.csv")
    ap.add_argument("--gore-refs", required=True)
    ap.add_argument("--members", required=True)
    ap.add_argument("--gore-meshes", required=True)
    ap.add_argument("--materials", required=True)
    ap.add_argument("--meshes", required=True)
    ap.add_argument("--precombined", action="append", default=[], help="plugin=unpacked meshes root")
    ap.add_argument("--out", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)

    out = Path(a.out)
    for src in [a.materials, a.meshes] + [p.split("=", 1)[1] for p in a.precombined if "=" in p]:
        if Path(src).resolve() == out.resolve() or Path(src).resolve() in out.resolve().parents:
            sys.exit("--out must not be inside an unpacked game folder")
    roots = {}
    for p in a.precombined:
        plugin, _, root = p.partition("=")
        roots[plugin.strip().lower()] = Path(root)

    shared = sorted({norm(r["material"]) for r in read_csv(a.shared) if r["status"].startswith("skipped: shared")})
    gore_models = {model_path(m) for m in read_list(a.gore_meshes)}
    users = material_users(a.meshes, shared)                        # material -> models using it
    cells = sorted({r["cell_id"] for r in read_csv(a.gore_refs)
                    if r.get("in_precombine") == "yes" and r.get("cell_id")})
    members = {}
    for r in read_csv(a.members):
        members.setdefault(r["cell_id"], set()).add(model_path(r.get("model", "")))

    report = [["cell", "material", "status", "detail"]]
    written_mats, n_files, n_skipped = set(), 0, 0
    for cid in cells:
        plugin, lid = cell_key(cid)
        files = precombined_files(roots, plugin, lid)
        for m in shared:
            here = sorted(members.get(cid, set()) & users[m])
            if not here:
                continue                                            # this material isn't in this area's merged scenery
            normal = [x for x in here if x not in gore_models]
            if normal:
                n_skipped += 1
                report.append([cid, m, "skipped: normal objects use it here",
                               "; ".join(normal[:5]) + (f" (+{len(normal) - 5})" if len(normal) > 5 else "")])
                continue
            if files is None:
                report.append([cid, m, "skipped", f"no --precombined folder given for {plugin}"])
                n_skipped += 1
                continue
            new_m = nifpaths.same_length_name(m, TAG)
            if find_ci(a.materials, Path(new_m)) is not None:
                sys.exit(f"{new_m} already exists in the game; pick another tag")
            changed = 0
            written_as = None
            for f in files:
                data = f.read_bytes()
                as_written = nifpaths.material_paths(data).get(nifpaths.norm(m))
                if as_written is None:
                    continue
                new_m = nifpaths.same_length_name(as_written, TAG)      # keep the file's own spelling
                written_as = written_as or new_m
                new, count = nifpaths.swap_material(data, m, new_m)
                if count and not a.dry_run:
                    dst = out / "Meshes" / "PreCombined" / f.name
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    # an earlier material may already have been swapped in this file
                    base = dst.read_bytes() if dst.exists() else data
                    new2, _ = nifpaths.swap_material(base, m, new_m)
                    dst.write_bytes(new2)
                changed += 1 if count else 0
            if not changed:
                report.append([cid, m, "skipped", "no merged-scenery file of this area mentions it"])
                n_skipped += 1
                continue
            if written_as.lower() not in written_mats:
                src = find_ci(a.materials, Path(m))
                if src is None:
                    sys.exit(f"material not found in the unpacked materials: {m}")
                if not a.dry_run:
                    dst = out / "Materials" / Path(written_as)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(bgsm.make_invisible(src.read_bytes(), INVISIBLE_TEX))
                written_mats.add(written_as.lower())
            n_files += changed
            report.append([cid, m, "would hide" if a.dry_run else "hidden", f"{changed} merged-scenery file(s)"])

    if not a.dry_run and written_mats:
        tex = out / "textures" / Path(INVISIBLE_TEX.lower())
        if not tex.exists():
            tex.parent.mkdir(parents=True, exist_ok=True)
            tex.write_bytes(bgsm.transparent_dds())
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "precombine_report.csv", "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows(report)
    print(f"{'Would hide' if a.dry_run else 'Hid'} shared-material gore in {n_files} merged-scenery file(s), "
          f"{len(written_mats)} invisible material(s); {n_skipped} area/material pair(s) skipped -> "
          f"{out / 'precombine_report.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
