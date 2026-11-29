#!/usr/bin/env python3
"""Record the state of the original game folder, and later check it hasn't changed.

  python3 baseline_manifest.py create [--include-archives] [--game-path DIR]
  python3 baseline_manifest.py verify [--manifest FILE] [--game-path DIR]

create  writes environment/baseline-<timestamp>.manifest.csv (never overwrites one).
        Every file gets size + modified time; every file except .ba2 gets a SHA-256.
        --include-archives hashes the .ba2 archives too (slow: tens of GB).
verify  compares the folder with the newest manifest (or --manifest). Reads only.
        Exit code 0 = unchanged, 1 = changes found.
"""

import argparse
import csv
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fo4common as c  # noqa: E402

FIELDS = ["rel_path", "size", "mtime_ns", "sha256"]


def pick_game(path):
    if path:
        return Path(path).expanduser().resolve()
    found = [i for i in c.find_installs() if Path(i["game_path"]).is_dir()]
    if len(found) != 1:
        sys.exit(f"Found {len(found)} installs; pass --game-path.")
    return Path(found[0]["game_path"])


def walk(game):
    for dirpath, dirs, files in os.walk(game):
        dirs.sort()
        for n in sorted(files):
            p = Path(dirpath) / n
            yield p, p.relative_to(game).as_posix()


def create(game, include_archives):
    c.ENV_DIR.mkdir(exist_ok=True)
    out = c.ENV_DIR / f"baseline-{c.stamp()}.manifest.csv"
    if out.exists():
        sys.exit(f"{out} already exists")
    files = list(walk(game))
    with open(out, "x", newline="") as f:
        w = csv.writer(f)
        w.writerow(["#game_path", str(game)])
        w.writerow(FIELDS)
        for i, (p, rel) in enumerate(files, 1):
            st = p.lstat()
            h = "" if (rel.lower().endswith(".ba2") and not include_archives) else c.sha256_file(p)
            w.writerow([rel, st.st_size, st.st_mtime_ns, h])
            if i % 200 == 0 or i == len(files):
                print(f"\r{i}/{len(files)} files", end="", flush=True)
    print(f"\nWritten {out}")


def latest_manifest():
    ms = sorted(c.ENV_DIR.glob("baseline-*.manifest.csv"))
    if not ms:
        sys.exit("No baseline manifest yet. Run: create")
    return ms[-1]


def verify(game, manifest):
    with open(manifest, newline="") as f:
        r = csv.reader(f)
        head = next(r)
        if head and head[0] == "#game_path" and Path(head[1]) != game:
            print(f"Note: manifest was taken of {head[1]}, checking {game}")
        next(r)
        old = {row[0]: row for row in r}
    added, removed, changed, touched = [], [], [], []
    now = {}
    for p, rel in walk(game):
        now[rel] = p
        if rel not in old:
            added.append(rel)
            continue
        _, size, mtime, h = old[rel]
        st = p.lstat()
        if h:
            if st.st_size != int(size) or c.sha256_file(p) != h:
                changed.append(rel)
            elif st.st_mtime_ns != int(mtime):
                touched.append(rel)
        elif st.st_size != int(size) or st.st_mtime_ns != int(mtime):
            changed.append(rel + "  (size/time; not hashed in baseline)")
    removed = [k for k in old if k not in now]
    print(f"Baseline: {manifest.name}  ({len(old)} files)")
    for title, items in (("ADDED", added), ("REMOVED", removed), ("CHANGED", changed),
                         ("Same content, new timestamp", touched)):
        print(f"{title}: {len(items)}")
        for x in items[:200]:
            print(f"  {x}")
        if len(items) > 200:
            print(f"  … {len(items) - 200} more")
    ok = not (added or removed or changed)
    print("RESULT:", "UNCHANGED" if ok else "CHANGES FOUND")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["create", "verify"])
    ap.add_argument("--game-path")
    ap.add_argument("--include-archives", action="store_true")
    ap.add_argument("--manifest")
    a = ap.parse_args()
    game = pick_game(a.game_path)
    if a.mode == "create":
        create(game, a.include_archives)
    else:
        sys.exit(verify(game, Path(a.manifest) if a.manifest else latest_manifest()))


if __name__ == "__main__":
    main()
