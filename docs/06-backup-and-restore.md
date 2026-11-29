# 6. Backup and restoration guide

## 6.1 What exists and where

| What | Original location (Windows) | Backed up by |
|---|---|---|
| Original saves | `Documents\My Games\Fallout4\Saves\` | `Backup-Fallout4UserData.ps1` |
| Original INIs | `Documents\My Games\Fallout4\*.ini` | same |
| Original load order | `%LOCALAPPDATA%\Fallout4\plugins.txt`, `DLCList.txt` | same |
| Original game folder | `<library>\steamapps\common\Fallout 4\` | **Not copied** (Steam can re-download it). Its state is recorded by the baseline manifest. Optional full copy: §6.5 |
| Mod-manager instance | MO2 portable folder | §6.3 |
| Teen profile (load order, INIs, saves) | `<MO2>\profiles\Teen Conversion\` | §6.3 |
| Downloaded archives | MO2 `downloads\` | Kept (hashes in the inventory) |
| Project records | this folder | Copy or put in git |

Linux paths: same layout under the Proton prefix (`docs/platform-notes.md`).
The Linux scripts take the same steps.

## 6.2 Backing up the original user data (Gate 1, and again whenever you like)

Windows:
```powershell
.\scripts\windows\Backup-Fallout4UserData.ps1
```
Linux:
```bash
python3 scripts/linux/backup_userdata.py
```
Writes `backups/userdata-<timestamp>/` with a `MANIFEST.sha256` file. The script
hashes the copy against the original and stops if anything differs. It never
deletes or overwrites anything (a new folder every time).

Baseline of the game folder:
```powershell
.\scripts\windows\Baseline-Manifest.ps1 -Mode Create -IncludeArchives
.\scripts\windows\Baseline-Manifest.ps1 -Mode Verify
```
```bash
python3 scripts/linux/baseline_manifest.py create --include-archives
python3 scripts/linux/baseline_manifest.py verify
```

## 6.3 Backing up the Teen profile (before each stage)

1. Close the game and MO2.
2. Back up the profile folder (it holds `plugins.txt`, `loadorder.txt`, `modlist.txt`,
   the profile INIs and saves), checked the same way as the user data:
   ```powershell
   .\scripts\windows\Backup-Fallout4UserData.ps1 -SkipUserData -Label profile-S3 -ExtraPath '<MO2>\profiles\Teen Conversion'
   ```
   ```bash
   python3 scripts/linux/backup_userdata.py --skip-userdata --label profile-S3 --extra '<MO2>/profiles/Teen Conversion'
   ```
3. Copy `<MO2>\ModOrganizer.ini` alongside it.
4. Note the backup id in `01-installation-report.md` §1.3.

`modlist.txt` + `plugins.txt` + the downloads folder (and the hashes in the
inventory) are enough to rebuild the whole set-up.

## 6.3b Automatic and build-time backups

- **Saves, every session:** `Start-TeenFallout4.ps1 -Launch` copies the profile's `saves`
  folder to `backups/saves-<time>/` and checks every file before starting the game. If the
  copy doesn't verify, the game isn't started. Nothing is ever deleted (a note appears past 5 GB).
- **Before each build session** (any FO4Edit script, voice mutes, gore blanks):
  `Backup-TeenMods.ps1` → `backups/teen-mods-<time>/` (Teen Patch, Teen Voice Mutes, Teen Gore
  Blanks, the profile), with `MANIFEST.sha256`.
- **Rebuild from scratch:** the scripts and their lists are in git, so `TeenPatch.esp` can be
  rebuilt by running them in order on a fresh patch (`scripts/fo4edit/README.md`).

## 6.4 Rollback procedures

⚠ Restoring overwrites what's there now. Each restore starts by **backing up the
current state** (so a rollback can itself be rolled back) and needs your OK.

**Roll back one stage (most common).** Close MO2 → rename the current profile
folder to `Teen Conversion.failed-<date>` → copy the backup from §6.3 back as
`Teen Conversion` → in MO2, disable (don't delete) the stage's mods → reload. In
the inventory, set those rows to `status = disabled` with the reason.

**Roll back the whole project.** Nothing to undo in the original game when the
Stock Game approach is used: delete (⚠) the Stock Game copy and the MO2 instance,
or just stop launching them. With the in-place approach: remove the script-extender
files listed in the inventory from the game root, then run baseline Verify.

**Restore the original saves/INIs** (only if something touched them, which it
shouldn't): back up the current folder, copy back from `backups/userdata-<timestamp>/`,
check against its `MANIFEST.sha256`.

**Original game files changed** (baseline Verify reports changes): Steam →
Fallout 4 → Properties → Installed Files → *Verify integrity of game files*. This
restores the changed/missing official files. It does **not** remove extra files;
the Verify report lists those for manual removal. Run baseline Verify again afterwards.

## 6.5 Optional extra protection

- A full copy of the game folder (it is also your Stock Game source).
- A system image or snapshot of the PC before Gate 2.
- Steam Cloud keeps its own copy of the original saves. MO2 profile saves are
  **not** synced, so back them up yourself (§6.3).

## 6.6 Restore log

| Date | What was restored | From backup | Why | Verified |
|---|---|---|---|---|
