#!/usr/bin/env python3
"""Build the "Teen Undergarments" mod (decision 20): a white copy of a garment, used as
what an unclothed body looks like.

Two steps, both read-only on the game's unpacked archives:

  plan   python build_undergarments.py plan --garment male=Meshes\\Clothes\\X\\M.nif
             --garment female=... [--garment child=...] --meshes <unpacked> --materials <unpacked>
             --out "C:\\Modding\\MO2\\mods\\Teen Undergarments"
         -> lists the textures to export as full-size PNGs (undergarment_textures.txt)

  build  python build_undergarments.py build --out ... --png <folder with those PNGs>
             [--texconv C:\\Modding\\Tools\\texconv.exe]
         -> writes into --out:
            Meshes\\TeenPatch\\Undergarments\\<label>.nif   copy of the garment model, its
                                                          material paths swapped (same length)
            Materials\\...\\<name ending _W>.bgsm         copy of each material, pointing at
                                                          the white texture
            Textures\\TeenPatch\\Undergarments\\*_W_d.dds  the whitened artwork (texconv), or
            _white_png\\...                               the whitened PNGs if no --texconv
            teen-undergarments-models.txt                 label = model path, for FO4Edit
The real garment keeps its look: its own model and material are never changed.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "gore"))
sys.path.insert(0, str(HERE.parent / "imagereview"))
import nifpaths  # noqa: E402
import bgsm  # noqa: E402
import contact_sheet as png  # noqa: E402
from gore_blank import find_ci  # noqa: E402

PLAN = "undergarment_plan.json"
TEX_LIST = "undergarment_textures.txt"
MODEL_DIR = "Meshes/TeenPatch/Undergarments"
TEX_DIR = "TeenPatch/Undergarments"          # relative to Textures/


def whiten_rows(rows, keep=0.35):
    """Plain white with the garment's shading kept (folds, seams): grey = luminance, then
    lifted towards white. Alpha unchanged."""
    out = []
    for r in rows:
        o = bytearray(len(r))
        for i in range(0, len(r), 4):
            lum = 0.299 * r[i] + 0.587 * r[i + 1] + 0.114 * r[i + 2]
            v = int(round(255 - (255 - lum) * keep))
            o[i] = o[i + 1] = o[i + 2] = max(0, min(255, v))
            o[i + 3] = r[i + 3]
        out.append(o)
    return out


def cmd_plan(a):
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    garments, textures = {}, []
    for g in a.garment:
        label, _, nif_rel = g.partition("=")
        if not nif_rel:
            sys.exit(f"--garment must be label=path, got {g!r}")
        nif = find_ci(a.meshes, Path(nif_rel.replace("\\", "/")))
        if nif is None:
            sys.exit(f"model not found in the unpacked meshes: {nif_rel}")
        mats = []
        for key, m in sorted(nifpaths.material_paths(nif.read_bytes()).items()):
            src = find_ci(a.materials, Path("materials") / m)
            if src is None:
                sys.exit(f"{label}: material {m} not found in the unpacked materials")
            info = bgsm.parse(src.read_bytes())
            new_mat = nifpaths.same_length_name(m)
            if find_ci(a.materials, Path("materials") / new_mat) is not None:
                sys.exit(f"{label}: {new_mat} already exists in the game; pick another tag")
            stem = Path(info["diffuse"].replace("\\", "/")).stem
            new_tex = f"{TEX_DIR}/{stem}_W_d.dds"
            mats.append({"material": m, "source": str(src), "new_material": new_mat,
                         "diffuse": info["diffuse"], "new_diffuse": new_tex})
            textures.append("Textures\\" + info["diffuse"].replace("/", "\\"))
        garments[label] = {"model": str(nif), "materials": mats,
                           "new_model": f"{MODEL_DIR}/{label}.nif"}
    (out / PLAN).write_text(json.dumps(garments, indent=2))
    (out / TEX_LIST).write_text("\n".join(sorted(set(textures))) + "\n")
    n = sum(len(g["materials"]) for g in garments.values())
    print(f"{len(garments)} garments, {n} materials. Export these textures at FULL size as PNG:")
    print(f"  {out / TEX_LIST}")
    print("  e.g. Export-ReviewImages.ps1 -TexturesRoot <unpacked> -List <that file> -FullSize -Out <png folder> -Texconv ...")
    return 0


def cmd_build(a):
    out = Path(a.out)
    plan = json.loads((out / PLAN).read_text())
    png_root = Path(a.png)
    lines, done_tex = [], set()
    for label, g in plan.items():
        data = Path(g["model"]).read_bytes()
        for m in g["materials"]:
            data, count = nifpaths.swap_material(data, m["material"], m["new_material"])
            if count == 0:
                sys.exit(f"{label}: {m['material']} wasn't found in the model when swapping")
            mat = bgsm.with_diffuse(Path(m["source"]).read_bytes(), m["new_diffuse"])
            dst = out / "Materials" / m["new_material"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(mat)
            if m["new_diffuse"] not in done_tex:
                done_tex.add(m["new_diffuse"])
                src_png = find_ci(png_root, Path(m["diffuse"].replace("\\", "/")).with_suffix(".png")) \
                    or find_ci(png_root, Path("textures") / Path(m["diffuse"].replace("\\", "/")).with_suffix(".png"))
                if src_png is None:
                    sys.exit(f"PNG for {m['diffuse']} not found under {png_root}")
                w, h, rows = png.read_png(src_png.read_bytes())
                white = out / "_white_png" / Path(m["new_diffuse"]).with_suffix(".png")
                white.parent.mkdir(parents=True, exist_ok=True)
                white.write_bytes(png.write_png_rgba(w, h, whiten_rows(rows)))
                if a.texconv:
                    tex_dir = out / "Textures" / Path(m["new_diffuse"]).parent
                    tex_dir.mkdir(parents=True, exist_ok=True)
                    r = subprocess.run([a.texconv, "-nologo", "-y", "-ft", "dds", "-f", "BC3_UNORM", "-m", "0",
                                        "-o", str(tex_dir), str(white)], capture_output=True, text=True)
                    if r.returncode != 0:
                        sys.exit(f"texconv failed for {white}: {r.stdout} {r.stderr}")
                    produced = tex_dir / white.name.replace(".png", ".dds")
                    produced.replace(tex_dir / Path(m["new_diffuse"]).name)
        dst = out / g["new_model"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        lines.append(f"{label} = {g['new_model'].replace('/', chr(92))}")
    (out / "teen-undergarments-models.txt").write_text("\n".join(lines) + "\n")
    print(f"Built {len(plan)} models, {len(done_tex)} white textures -> {out}")
    if not a.texconv:
        print("No --texconv: white textures left as PNGs in _white_png\\ (convert them on the PC).")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--garment", action="append", required=True)
    p.add_argument("--meshes", required=True)
    p.add_argument("--materials", required=True)
    p.add_argument("--out", required=True)
    b = sub.add_parser("build")
    b.add_argument("--out", required=True)
    b.add_argument("--png", required=True)
    b.add_argument("--texconv")
    a = ap.parse_args(argv)
    for src in (getattr(a, "meshes", None), getattr(a, "materials", None)):
        if src and Path(src).resolve() in Path(a.out).resolve().parents:
            sys.exit("--out must not be inside an unpacked game folder")
    return cmd_plan(a) if a.cmd == "plan" else cmd_build(a)


if __name__ == "__main__":
    sys.exit(main())
