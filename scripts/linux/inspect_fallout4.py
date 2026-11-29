#!/usr/bin/env python3
"""Read-only inspection of Fallout 4 installs on Linux (Steam/Proton, or any path you give).

Writes environment/inspection-<timestamp>.json and .md in the project. Reads nothing else
of yours and changes nothing in the game, the prefix or the saves.

  python3 inspect_fallout4.py                       # find Steam installs
  python3 inspect_fallout4.py --game-path DIR --prefix PFX   # GOG/Heroic/Lutris
  python3 inspect_fallout4.py --no-hash --redact
"""

import argparse
import datetime
import getpass
import json
import os
import platform
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fo4common as c  # noqa: E402


def os_info():
    info = {"kernel": platform.release(), "machine": platform.machine()}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            k, _, v = line.partition("=")
            if k in ("PRETTY_NAME", "ID", "VERSION_ID", "VARIANT_ID"):
                info[k.lower()] = v.strip('"')
    except OSError:
        pass
    info["steam_deck_or_steamos"] = info.get("id") == "steamos"
    return info


def read_lines(p, limit=2000):
    try:
        return Path(p).read_text(errors="replace").splitlines()[:limit]
    except OSError:
        return None


def inspect_install(inst, do_hash):
    g = Path(inst["game_path"])
    r = {"store": inst["store"], "source": inst["source"], "game_path": str(g),
         "exists": g.is_dir()}
    if not g.is_dir():
        return r
    exe = next((p for p in g.iterdir() if p.name.lower() == "fallout4.exe"), None)
    r["exe_found"] = exe is not None
    if exe:
        st = exe.stat()
        v = c.pe_file_version(exe)
        r["exe"] = {
            "file_version": v,
            "generation": c.generation(v),
            "size": st.st_size,
            "modified": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
            "sha256": c.sha256_file(exe) if do_hash else None,
        }

    size, count = c.tree_size(g)
    r["folder_size"] = size
    r["folder_size_h"] = c.human(size)
    r["file_count"] = count
    du = shutil.disk_usage(g)
    r["disk_free"] = du.free
    r["disk_free_h"] = c.human(du.free)

    root_files = sorted(p.name for p in g.iterdir() if p.is_file())
    r["root_files"] = root_files
    r["root_mod_indicators"] = [n for n in root_files
                                if any(re.search(pat, n, re.I) for pat in c.ROOT_MOD_PATTERNS)]
    ccc = next((p for p in g.iterdir() if p.name.lower() == "fallout4.ccc"), None)
    r["fallout4_ccc"] = read_lines(ccc) if ccc else None

    data = next((p for p in g.iterdir() if p.is_dir() and p.name.lower() == "data"), None)
    if data:
        plugins = {"official": [], "creations": [], "unrecognised": []}
        archives, loose = [], []
        for p in sorted(data.iterdir(), key=lambda x: x.name.lower()):
            low = p.name.lower()
            if p.is_file() and low.endswith((".esm", ".esp", ".esl")):
                st = p.stat()
                row = {"name": p.name, "size": st.st_size,
                       "modified": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")}
                if low in c.OFFICIAL_PLUGINS:
                    row["dlc"] = c.OFFICIAL_PLUGINS[low]
                    plugins["official"].append(row)
                elif low.startswith("cc"):
                    plugins["creations"].append(row)
                else:
                    plugins["unrecognised"].append(row)
            elif p.is_file() and low.endswith(".ba2"):
                archives.append({"name": p.name, "size": p.stat().st_size})
            elif p.is_dir():
                s, n = c.tree_size(p)
                loose.append({"folder": p.name, "files": n, "size": s})
        r["plugins"] = plugins
        present = {x["name"].lower() for x in plugins["official"]}
        r["dlc"] = {name: (plug in present) for plug, name in c.OFFICIAL_PLUGINS.items()}
        r["archives"] = archives
        r["archive_count"] = len(archives)
        r["data_subfolders"] = loose

    sm = inst.get("steam_manifest")
    if sm:
        lu = sm.get("LastUpdated")
        r["steam"] = {
            "buildid": sm.get("buildid"),
            "target_buildid": sm.get("TargetBuildID"),
            "last_updated": datetime.datetime.fromtimestamp(int(lu)).isoformat() if lu and lu.isdigit() else lu,
            "auto_update_behavior": sm.get("AutoUpdateBehavior"),
            "auto_update_meaning": c.AUTO_UPDATE.get(sm.get("AutoUpdateBehavior", ""), "unknown") + " (verify in Steam)",
            "state_flags": sm.get("StateFlags"),
            "manifest": str(inst.get("steam_manifest_path")),
        }

    cd = inst.get("compatdata")
    if cd:
        r["proton"] = {
            "compatdata": str(cd),
            "config_info": (read_lines(cd / "config_info") or [])[:3],
            "version_file": (read_lines(cd / "version") or [None])[0],
        }

    mygames, local = c.user_dirs(inst)
    r["user_data"] = inspect_user_data(mygames, local)
    return r


INI_KEYS = re.compile(r"^\s*(bInvalidateOlderFiles|sResourceDataDirsFinal|sLocalSavePath|"
                      r"sResourceIndexFileList|sResourceStartUpArchiveList|bEnableFileSelection)\s*=",
                      re.I)


def inspect_user_data(mygames, local):
    u = {"my_games": str(mygames) if mygames else None, "local_appdata": str(local) if local else None}
    if mygames and mygames.is_dir():
        inis, ini_mod_lines = [], []
        for p in sorted(mygames.glob("*.ini")):
            inis.append({"name": p.name, "size": p.stat().st_size, "sha256": c.sha256_file(p)})
            for line in read_lines(p) or []:
                if INI_KEYS.match(line):
                    ini_mod_lines.append(f"{p.name}: {line.strip()}")
        u["inis"] = inis
        u["ini_modding_settings"] = ini_mod_lines
        saves = mygames / "Saves"
        if saves.is_dir():
            fos = sorted(saves.glob("*.fos"), key=lambda p: p.stat().st_mtime)
            u["saves"] = {
                "count": len(fos),
                "total_size_h": c.human(sum(p.stat().st_size for p in saves.iterdir() if p.is_file())),
                "newest": fos[-1].name if fos else None,
                "newest_modified": datetime.datetime.fromtimestamp(fos[-1].stat().st_mtime).isoformat(timespec="seconds") if fos else None,
            }
    if local and local.is_dir():
        u["plugins_txt"] = read_lines(local / "plugins.txt") or read_lines(local / "Plugins.txt")
        u["dlclist_txt"] = read_lines(local / "DLCList.txt")
    return u


def mod_managers():
    home = Path.home()
    hits = {}
    for label, p in {
        "MO2 global instances (Wine/Proton paths vary)": home / ".local/share/ModOrganizer",
        "Limo config": home / ".local/share/limo",
        "Limo (Flatpak)": home / ".var/app/io.github.limo_app.limo",
    }.items():
        if p.exists():
            hits[label] = str(p)
    return hits


def to_markdown(rep):
    L = [f"# Fallout 4 inspection — {rep['generated']}", "",
         f"- OS: {rep['os'].get('pretty_name', '?')} (kernel {rep['os']['kernel']}, {rep['os']['machine']})",
         f"- Steam roots: {', '.join(rep['steam_roots']) or 'none found'}",
         f"- Mod managers seen: {', '.join(rep['mod_managers']) or 'none'}",
         f"- Game running during inspection: {rep['game_running']}", ""]
    if not rep["installs"]:
        L += ["**No Fallout 4 install found.** Re-run with `--game-path` (and `--prefix`)."]
    for i, r in enumerate(rep["installs"], 1):
        L += [f"## Install {i}: {r['store']}", "", f"- Path: `{r['game_path']}`"]
        if not r.get("exists"):
            L += ["- **Folder missing**", ""]
            continue
        e = r.get("exe") or {}
        L += [f"- Fallout4.exe: **{e.get('file_version')}** — {e.get('generation')}",
              f"- Exe SHA-256: `{e.get('sha256')}`",
              f"- Folder: {r['folder_size_h']} in {r['file_count']} files; free on that disk: {r['disk_free_h']}"]
        if r.get("steam"):
            s = r["steam"]
            L += [f"- Steam build {s['buildid']} (target {s['target_buildid']}), updated {s['last_updated']}",
                  f"- Auto-update: {s['auto_update_meaning']}"]
        if r.get("proton"):
            L += [f"- Proton: {' / '.join(x for x in r['proton']['config_info'] if x) or '?'}"]
        L += ["", "### DLC", ""]
        for name, ok in (r.get("dlc") or {}).items():
            L.append(f"- [{'x' if ok else ' '}] {name}")
        pl = r.get("plugins") or {}
        L += ["", f"### Creations / CC plugins ({len(pl.get('creations', []))})", ""]
        L += [f"- {p['name']}" for p in pl.get("creations", [])] or ["- none"]
        ccc = r.get("fallout4_ccc")
        L += ["", f"- Fallout4.ccc: {str(len([x for x in ccc if x.strip()])) + ' entries' if ccc else 'not present'}"]
        L += ["", "### Possible existing mods", ""]
        warn = []
        for p in pl.get("unrecognised", []):
            warn.append(f"- Plugin not recognised as official: `{p['name']}`")
        for n in r.get("root_mod_indicators", []):
            warn.append(f"- Root file that usually belongs to a mod/injector: `{n}`")
        for d in r.get("data_subfolders", []):
            if d["folder"].lower() != "video":
                warn.append(f"- Loose folder in Data: `{d['folder']}` ({d['files']} files)")
        u = r.get("user_data") or {}
        for line in u.get("ini_modding_settings", []):
            warn.append(f"- INI setting: `{line}`")
        L += warn or ["- none seen"]
        L += ["", "### User data", "",
              f"- My Games: `{u.get('my_games')}`",
              f"- Saves: {u.get('saves')}",
              f"- INIs: {', '.join(x['name'] for x in u.get('inis', [])) or 'none'}",
              f"- plugins.txt: {u.get('plugins_txt')}", ""]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game-path", help="game folder (for non-Steam installs)")
    ap.add_argument("--prefix", help="Wine prefix for --game-path (the folder holding drive_c)")
    ap.add_argument("--no-hash", action="store_true", help="skip hashing Fallout4.exe")
    ap.add_argument("--redact", action="store_true", help="replace your username/home in the report")
    a = ap.parse_args()

    installs = c.find_installs(a.game_path, a.prefix)
    rep = {
        "generated": datetime.datetime.now().isoformat(timespec="seconds"),
        "script": "inspect_fallout4.py",
        "os": os_info(),
        "steam_roots": [str(x) for x in c.steam_roots()],
        "mod_managers": mod_managers(),
        "game_running": c.game_running(),
        "installs": [inspect_install(i, not a.no_hash) for i in installs],
    }
    js = json.dumps(rep, indent=2, default=str)
    md = to_markdown(rep)
    if a.redact:
        for s in (str(Path.home()), getpass.getuser()):
            js, md = js.replace(s, "<redacted>"), md.replace(s, "<redacted>")
    c.ENV_DIR.mkdir(exist_ok=True)
    base = c.ENV_DIR / f"inspection-{c.stamp()}"
    Path(f"{base}.json").write_text(js)
    Path(f"{base}.md").write_text(md)
    print(md)
    print(f"Written: {base}.json and {base}.md")


if __name__ == "__main__":
    main()
