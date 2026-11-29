#!/usr/bin/env python3
"""Copy Fallout 4's saves, INIs and load order into backups/, and check the copy.

  python3 backup_userdata.py [--prefix PFX] [--extra DIR ...] [--label NAME] [--skip-userdata]

Writes backups/<label>-<timestamp>/ (default label "userdata"), never overwrites or
deletes anything, and writes MANIFEST.sha256 (sha256sum format) for the copy.
--extra adds folders (e.g. an MO2 profile) to the same backup.
Check a backup later with:  cd backups/<folder> && sha256sum -c MANIFEST.sha256
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fo4common as c  # noqa: E402


def files_under(root):
    for dirpath, dirs, files in os.walk(root):
        dirs.sort()
        for n in sorted(files):
            yield Path(dirpath) / n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game-path")
    ap.add_argument("--prefix")
    ap.add_argument("--extra", nargs="*", default=[])
    ap.add_argument("--label", default="userdata")
    ap.add_argument("--skip-userdata", action="store_true", help="only back up the --extra folders")
    a = ap.parse_args()

    if c.game_running():
        sys.exit("Fallout 4 is running. Close it first so saves aren't copied half-written.")

    sources = {}
    mg = la = None
    if a.skip_userdata:
        pass
    elif a.game_path or a.prefix:
        inst = {"prefix_override": Path(a.prefix).expanduser() if a.prefix else None, "compatdata": None}
        mg, la = c.user_dirs(inst)
    else:
        found = [i for i in c.find_installs() if i.get("compatdata")]
        if len(found) > 1:
            sys.exit("More than one install found; pass --prefix.")
        mg, la = c.user_dirs(found[0]) if found else (None, None)
    if mg and mg.is_dir():
        sources["MyGames_Fallout4"] = mg
    if la and la.is_dir():
        sources["LocalAppData_Fallout4"] = la
    for x in a.extra:
        p = Path(x).expanduser().resolve()
        if not p.is_dir():
            sys.exit(f"Not a folder: {p}")
        sources[f"extra_{p.name}"] = p
    if not sources:
        sys.exit("Nothing found to back up. Pass --prefix (the folder holding drive_c) or --extra.")

    label = "".join(ch for ch in a.label if ch.isalnum() or ch in "-_") or "userdata"
    dest = c.BACKUP_DIR / f"{label}-{c.stamp()}"
    dest.mkdir(parents=True, exist_ok=False)

    lines, bad = [], []
    for name, src in sources.items():
        print(f"Copying {src} -> {dest / name}")
        shutil.copytree(src, dest / name, symlinks=True)
        for f in files_under(src):
            rel = f.relative_to(src)
            copy = dest / name / rel
            h1 = c.sha256_file(f)
            h2 = c.sha256_file(copy) if copy.is_file() else None
            if h1 != h2:
                bad.append(str(rel))
            lines.append(f"{h1}  {name}/{rel.as_posix()}")
    (dest / "MANIFEST.sha256").write_text("\n".join(lines) + "\n")
    (dest / "SOURCES.txt").write_text("\n".join(f"{k}\t{v}" for k, v in sources.items()) + "\n")
    print(f"{len(lines)} files backed up to {dest}")
    if bad:
        print("MISMATCH (copy differs from original):", *bad, sep="\n  ")
        sys.exit(1)
    print("Verified: every copied file matches its original.")


if __name__ == "__main__":
    main()
