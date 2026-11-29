"""Shared helpers for the Linux (Steam/Proton) scripts. Read-only on the game and its data."""

import hashlib
import mmap
import os
import re
import struct
import time
from pathlib import Path

APP_ID = "377160"
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_DIR = PROJECT_ROOT / "environment"
BACKUP_DIR = PROJECT_ROOT / "backups"

OFFICIAL_PLUGINS = {
    "fallout4.esm": "Base game",
    "dlcrobot.esm": "Automatron",
    "dlcworkshop01.esm": "Wasteland Workshop",
    "dlccoast.esm": "Far Harbor",
    "dlcworkshop02.esm": "Contraptions Workshop",
    "dlcworkshop03.esm": "Vault-Tec Workshop",
    "dlcnukaworld.esm": "Nuka-World",
    "dlcultrahighresolution.esm": "High Resolution Texture Pack",
}

# Root files that usually mean a script extender, ENB, ReShade or another injector.
ROOT_MOD_PATTERNS = [
    r"^f4se_", r"^enb", r"^reshade", r"^d3d11\.dll$", r"^dxgi\.dll$",
    r"^d3d9\.dll$", r"^dinput8\.dll$", r"^opengl32\.dll$",
]


def steam_roots():
    home = Path.home()
    cands = [
        home / ".steam/steam",
        home / ".steam/root",
        home / ".local/share/Steam",
        home / ".var/app/com.valvesoftware.Steam/data/Steam",
        home / ".var/app/com.valvesoftware.Steam/.local/share/Steam",
        home / "snap/steam/common/.local/share/Steam",
    ]
    seen, out = set(), []
    for c in cands:
        try:
            r = c.resolve()
        except OSError:
            continue
        if r.is_dir() and (r / "steamapps").is_dir() and r not in seen:
            seen.add(r)
            out.append(r)
    return out


def steam_libraries(root):
    libs = [root]
    for vdf in (root / "steamapps/libraryfolders.vdf", root / "config/libraryfolders.vdf"):
        if vdf.is_file():
            text = vdf.read_text(errors="replace")
            for m in re.finditer(r'"path"\s+"([^"]*)"', text):
                p = Path(m.group(1).replace("\\\\", "\\"))
                if p.is_dir():
                    libs.append(p.resolve())
    seen, out = set(), []
    for lib in libs:
        if lib not in seen:
            seen.add(lib)
            out.append(lib)
    return out


def parse_acf(path):
    """Flat key -> value of a Steam .acf (first occurrence of each key wins)."""
    out = {}
    for line in Path(path).read_text(errors="replace").splitlines():
        m = re.match(r'^\s*"([^"]+)"\s+"([^"]*)"', line)
        if m and m.group(1) not in out:
            out[m.group(1)] = m.group(2)
    return out


AUTO_UPDATE = {
    "0": "Always keep this game updated",
    "1": "Only update this game when I launch it",
    "2": "High priority",
}


def find_installs(extra_game_path=None, extra_prefix=None):
    """Every Fallout 4 install we can see: [{store, game_path, prefix, steam_manifest, source}]."""
    found = []
    for root in steam_roots():
        for lib in steam_libraries(root):
            acf = lib / "steamapps" / f"appmanifest_{APP_ID}.acf"
            if not acf.is_file():
                continue
            info = parse_acf(acf)
            game = lib / "steamapps/common" / info.get("installdir", "Fallout 4")
            prefix = None
            for l2 in steam_libraries(root):
                pfx = l2 / "steamapps/compatdata" / APP_ID
                if pfx.is_dir():
                    prefix = pfx
                    break
            found.append({
                "store": "Steam",
                "game_path": game,
                "compatdata": prefix,
                "steam_manifest": info,
                "steam_manifest_path": acf,
                "source": f"Steam library {lib}",
            })
    if extra_game_path:
        found.append({
            "store": "Manual (--game-path)",
            "game_path": Path(extra_game_path).expanduser().resolve(),
            "compatdata": None,
            "prefix_override": Path(extra_prefix).expanduser().resolve() if extra_prefix else None,
            "steam_manifest": None,
            "source": "command line",
        })
    seen, out = set(), []
    for f in found:
        key = str(f["game_path"]).lower()
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


def user_dirs(install):
    """(My Games/Fallout4, AppData/Local/Fallout4) inside the Wine/Proton prefix, if known."""
    pfx = install.get("prefix_override")
    if pfx is None and install.get("compatdata"):
        pfx = install["compatdata"] / "pfx"
    if pfx is None:
        return None, None
    users = Path(pfx) / "drive_c/users"
    user = users / "steamuser"
    if not user.is_dir() and users.is_dir():
        for u in users.iterdir():
            if u.name.lower() not in ("public",) and (u / "Documents/My Games/Fallout4").is_dir():
                user = u
                break
    return user / "Documents/My Games/Fallout4", user / "AppData/Local/Fallout4"


def pe_file_version(path):
    """File version from VS_FIXEDFILEINFO in a PE file, or None."""
    with open(path, "rb") as f:
        mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            sig = b"\xbd\x04\xef\xfe"
            i = mm.find(sig)
            while i != -1:
                if i + 24 <= len(mm):
                    _, struc, ms, ls, _, _ = struct.unpack_from("<6I", mm, i)
                    if struc == 0x00010000:
                        return f"{ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
                i = mm.find(sig, i + 1)
        finally:
            mm.close()
    return None


def version_tuple(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except (AttributeError, ValueError):
        return None


def generation(v):
    t = version_tuple(v)
    if not t or len(t) < 3:
        return "Unknown: check"
    if t[:3] == (1, 10, 163):
        return "Old-Gen (1.10.163)"
    if t[:2] == (1, 10) and t[2] >= 980:
        return "Next-Gen (1.10.98x)"
    if t[0] == 1 and t[1] >= 11:
        return "Anniversary-era (1.11.x)"
    if t < (1, 10, 163):
        return "Older than final Old-Gen: update or downgrade decision needed"
    return "Unknown: check"


def sha256_file(path, chunk=4 * 1024 * 1024):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def tree_size(path):
    total, count = 0, 0
    for dirpath, _, files in os.walk(path):
        for n in files:
            try:
                total += os.lstat(os.path.join(dirpath, n)).st_size
                count += 1
            except OSError:
                pass
    return total, count


def human(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024
    return str(n)


def game_running():
    """True if a Fallout4.exe process is visible (Proton runs it as a Linux process).

    Matches the process name or the program itself, not any command line that merely
    mentions the file (an editor or a copy command would otherwise count).
    """
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/comm", "rb") as f:
                if f.read().strip().lower() == b"fallout4.exe":
                    return True
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                argv0 = f.read().split(b"\0", 1)[0]
            if re.split(rb"[\\/]", argv0)[-1].lower() == b"fallout4.exe":
                return True
        except OSError:
            pass
    return False


def stamp():
    return time.strftime("%Y%m%d-%H%M%S")
