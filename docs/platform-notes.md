# Platform notes — Windows (primary) and Linux (kept open)

Version numbers and tool support change. Everything below marked **(verify)**
gets checked against the tool's current page at Gate 0/3 before we rely on it.

## Game versions that matter for modding

The exe version decides which script-extender and plugin builds work. The
inspection scripts read it from `Fallout4.exe`.

| Exe version | Common name | Notes |
|---|---|---|
| 1.10.163.0 | "Old-Gen" (pre-2024) | Most older mods target this. |
| 1.10.980.0 / 1.10.984.0 | "Next-Gen" (April–May 2024) | Needs NG builds of F4SE, Address Library, the crash logger and so on. |
| 1.11.x | Anniversary-era (2025+) | Bundles a lot of Creations content. Plugin support lags behind each update. **(verify)** |

Steam updates the game whenever it likes unless that's turned off. An update
can break every script-extender plugin overnight. So: turn off automatic
updates, and/or use a Stock Game copy (below). We don't use downgrade tools
without your approval (⚠: they rewrite game files).

## Store / platform

| Store | Modding | Notes |
|---|---|---|
| Steam (app 377160) | Full | Best supported, on Windows and on Linux/Proton. |
| GOG | Good **(verify)** | Check F4SE and plugin support for the exact GOG build. |
| Epic | **(verify)** | Check F4SE support. |
| Microsoft Store / Game Pass | Limited **(verify)** | Historically no F4SE. Plugin mods only. That rules out many mods. |

## Isolation (requirement 2)

**Decided (decision 7): in place, with MO2.** The aim is to preserve the original as
much as possible and keep every change reversible. Rules that keep it that way:

- Mods live in MO2's folder, never in `Data`. The baseline manifest checks that every stage.
- Saves and INIs are **profile-specific**, so the original saves and INIs are never written.
- **Never clean the official masters in place.** FO4Edit's "Quick Auto Clean" rewrites
  the file you clean, and the usual advice is to clean the DLC masters. If cleaning is
  needed, it's done on copies kept as an MO2 mod (removable) and logged in the inventory.
- Script-extender files (only if an approved mod needs them) are the one addition to
  the game folder. Each is listed in the inventory, so it can be deleted.
- Steam: *Only update this game when I launch it*.

The Stock Game copy below stays as the option if a second SSD is added.

**Not chosen (kept as an option): Stock Game copy.** Copy the whole game folder (for example
`D:\Modding\FO4-Teen\Stock Game\`) and point the mod manager at that copy. The
original folder and its saves are then never touched: no root files, no
Creation Kit writes, no updates changing it. The cost is disk space: the size
of the game folder, which the inspection script reports. Steam has to be running to
launch the Steam build from a copy. That can only be confirmed at the first launch
(Final gate B, no-play rule); before that we check the copy is complete against the
baseline manifest.

**Alternative: in place.** MO2's virtual file system keeps `Data` clean, but
F4SE's loader and DLLs (and an ENB, if used) have to sit in the game root. That's
an addition, not an overwrite, but it's still a change to the original install.

The baseline manifest catches unintended changes either way.

## Storage plan (planned PC: 240 GB SSD)

Sizes are estimates until the game is installed. Console listings for the
Anniversary Edition are ~61-64 GB; the PC install is probably similar or larger.

| Item | Rough size |
|---|---|
| Windows + updates + apps | 40-60 GB |
| Fallout 4 with all DLC and included Creations | ~65-90 GB (unconfirmed) |
| High Resolution Texture Pack | ~58 GB (from memory, unconfirmed). **Skip it**: needs much more video memory than a budget card has |
| Stock Game copy | Same as the game again |
| MO2 downloads + installed mods + backups | 10-30 GB |

The game **plus** a Stock Game copy on 240 GB leaves almost nothing free. Options:
1. **Add a second SSD** (1 TB is cheap) and put the Stock Game copy, MO2 and backups on it. Keeps the recommended isolation.
2. **In place, without the copy**: MO2's virtual Data folder keeps `Data` clean; the
   baseline manifest proves it. Only script-extender root files (if any mod needs
   them) would be added to the game folder.

## Windows toolchain

| Tool | Purpose |
|---|---|
| Mod Organizer 2 (portable instance) | Mod manager: virtual Data folder, profiles, profile-specific saves/INIs |
| LOOT | Load-order sorting and plugin warnings (dirty edits, missing masters, incompatibilities) |
| FO4Edit (xEdit) | Conflict review, text export for the content audit, cleaning |
| Archive2 (Creation Kit) or BAE | Looking inside `.ba2` archives |
| F4SE + Address Library + a crash logger | Only if the approved mods need them; builds must match the exe |
| 7-Zip, PowerShell `Get-FileHash` | Archive inspection and hashing |

Paths:
- Saves / INIs: `%USERPROFILE%\Documents\My Games\Fallout4\` (can be redirected
  to OneDrive: the inspection script warns if so)
- Load order: `%LOCALAPPDATA%\Fallout4\plugins.txt`, `DLCList.txt`
- Steam game: `<library>\steamapps\common\Fallout 4\`

## Linux toolchain (Steam + Proton)

| Tool | Notes **(verify all)** |
|---|---|
| MO2 under Proton/Wine (community installer scripts) | Closest to the Windows setup. Profiles and profile saves behave the same. |
| Limo (native) | Deploys by linking files into the game's Data folder, so it **needs** a Stock Game copy to meet requirement 2. |
| LOOT (native / Flatpak) | Fine |
| FO4Edit under Wine/Proton | Works. Point it at the Proton prefix's AppData. |
| F4SE under Proton | Works, but has to be the launch target |

Linux-specific risks: case-sensitive file systems (`Textures/` vs `textures/` loose
files may not override); Proton version changes; Flatpak Steam paths
(`~/.var/app/com.valvesoftware.Steam/...`).

Paths (Steam/Proton):
- Game: `<library>/steamapps/common/Fallout 4/`
- Prefix: `<library>/steamapps/compatdata/377160/pfx/`
- Saves / INIs: `<prefix>/drive_c/users/steamuser/Documents/My Games/Fallout4/`
- Load order: `<prefix>/drive_c/users/steamuser/AppData/Local/Fallout4/plugins.txt`

## Decided

- Platform: **Windows** (decision 5). The Linux scripts stay in the repo.
- Mod manager: **MO2**, portable instance.
- Isolation: **in place** with MO2's virtual file system (decision 7).
- Updates: Steam set to "only update when I launch it"; the game is only ever started through
  the pre-launch check (decision 17).
