#!/usr/bin/env python3
"""Blank replacements for videos and perk-card animations that fail the image review.

Everything goes into a new MO2 mod (default name "Teen Blank Art"), as loose files with
the original's exact path, so the original stays untouched and switching the mod off
brings it back.

  video-info   python blank_art.py video-info <file.bk2> [...]
               length, frame rate and size from a Bink 2 video's header
  video-frames python blank_art.py video-frames <original.bk2> --out <frames folder> [--seconds N]
               black PNG frames for a blank of the SAME length, rate and size, plus
               frames.txt with the rate to give RAD Video Tools ("Bink it!", Bink 2)
               when it turns them into <original name>.bk2 inside the mod's Video folder
  perk         python blank_art.py perk --default <PerkClip_Default.swf> --names failing.txt
                                        --out "C:\\Modding\\MO2\\mods\\Teen Blank Art"
               a copy of the harmless default perk animation (the thumbs-up) under each
               failing card's file name (Interface\\Components\\VaultBoys\\Perks\\<name>.swf)

Bink header (Bink 1 and 2 share it): 'KB2' + revision, u32 size, u32 frames, u32 largest
frame, u32 frames again, u32 width, u32 height, u32 fps numerator, u32 fps denominator,
u32 flags, u32 audio tracks (MultimediaWiki "Bink Container"; vgmstream bik.c).
"""

import argparse
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "imagereview"))
import contact_sheet as png  # noqa: E402

PERK_DIR = Path("Interface/Components/VaultBoys/Perks")


def bink_info(data):
    if len(data) < 44 or data[:3] not in (b"KB2", b"BIK"):
        raise ValueError("not a Bink video")
    size, frames, largest, frames2, w, h, num, den, flags, tracks = struct.unpack_from("<10I", data, 4)
    if frames != frames2 or not (0 < w <= 32767 and 0 < h <= 32767) or den == 0 or num == 0:
        raise ValueError("Bink header doesn't look right")
    fps = num / den
    return {"version": data[:4].decode("latin-1"), "frames": frames, "width": w, "height": h,
            "fps_num": num, "fps_den": den, "fps": fps, "seconds": frames / fps, "audio_tracks": tracks}


def cmd_video_info(a):
    for f in a.files:
        i = bink_info(Path(f).read_bytes()[:64])
        print(f"{Path(f).name}: {i['frames']} frames at {i['fps']:.3f} fps = {i['seconds']:.1f} s, "
              f"{i['width']}x{i['height']}, {i['version']}, {i['audio_tracks']} audio track(s)")
    return 0


def cmd_video_frames(a):
    i = bink_info(Path(a.video).read_bytes()[:64])
    if a.seconds:                      # e.g. a short black clip for a startup video
        i["frames"] = max(1, int(round(a.seconds * i["fps"])))
        i["seconds"] = i["frames"] / i["fps"]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    black = png.write_png(i["width"], i["height"], [bytearray(i["width"] * 3) for _ in range(i["height"])])
    first = out / "frame_00000.png"
    first.write_bytes(black)
    for n in range(1, i["frames"]):
        shutil.copyfile(first, out / f"frame_{n:05d}.png")
    (out / "frames.txt").write_text(
        f"source: {Path(a.video).name}\nframes: {i['frames']}\n"
        f"frame rate: {i['fps_num']}/{i['fps_den']} ({i['fps']:.3f} fps)\nsize: {i['width']}x{i['height']}\n"
        f"length: {i['seconds']:.2f} s\n"
        "RAD Video Tools: select frame_00000.png > Bink it! > Bink 2, frame rate as above,\n"
        f"no audio > save as Video\\{Path(a.video).name} in the Teen Blank Art mod.\n")
    print(f"{i['frames']} black frames ({i['width']}x{i['height']}, {i['fps']:.3f} fps, {i['seconds']:.1f} s) -> {out}")
    return 0


def cmd_perk(a):
    default = Path(a.default)
    data = default.read_bytes()
    if data[:3] not in (b"FWS", b"CWS", b"ZWS"):
        sys.exit(f"{default} isn't a Flash (.swf) file")
    out = Path(a.out) / PERK_DIR
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for line in Path(a.names).read_text(encoding="utf-8-sig").splitlines():
        name = line.split("#", 1)[0].strip()
        if not name:
            continue
        name = Path(name.replace("\\", "/")).name
        if not name.lower().endswith(".swf"):
            name += ".swf"
        if name.lower() == default.name.lower():
            continue
        (out / name).write_bytes(data)
        n += 1
    print(f"{n} perk animations replaced by the default one -> {out}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("video-info")
    v.add_argument("files", nargs="+")
    f = sub.add_parser("video-frames")
    f.add_argument("video")
    f.add_argument("--out", required=True)
    f.add_argument("--seconds", type=float, help="length of the blank (default: same as the original)")
    p = sub.add_parser("perk")
    p.add_argument("--default", required=True)
    p.add_argument("--names", required=True)
    p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return {"video-info": cmd_video_info, "video-frames": cmd_video_frames, "perk": cmd_perk}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
