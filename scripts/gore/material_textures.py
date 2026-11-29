#!/usr/bin/env python3
"""List the diffuse texture of each material, so the image review sees the real artwork.

  python3 material_textures.py --list gore-materials.txt --materials <unpacked materials> > gore-textures.txt

Output: one texture path per line (Textures\\...), ready for Export-ReviewImages.ps1 -List.
Materials that can't be read are reported on stderr.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bgsm  # noqa: E402
from gore_blank import find_ci, read_list  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", required=True)
    ap.add_argument("--materials", required=True)
    a = ap.parse_args(argv)
    seen = set()
    for m in read_list(a.list):
        src = find_ci(a.materials, m)
        if src is None:
            print(f"not found: {m}", file=sys.stderr)
            continue
        try:
            tex = bgsm.parse(src.read_bytes())["diffuse"]
        except ValueError as e:
            print(f"unreadable: {m}: {e}", file=sys.stderr)
            continue
        line = "Textures\\" + tex.replace("/", "\\")
        if tex and line.lower() not in seen:
            seen.add(line.lower())
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
