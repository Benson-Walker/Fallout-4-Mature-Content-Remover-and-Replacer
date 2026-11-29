# 5. Testing report

Status: **no tests run yet.**

## 5.1 Offline checks for every stage (no launching: decision 2)

1. **Mod manager**: no missing-master or missing-requirement warnings; every
   file conflict is intended (`03-compatibility-report.md` §3.5).
2. **LOOT**: sorted; every message dealt with (§3.6).
3. **FO4Edit**: the whole load order loads without errors; masters present and in
   order; conflicts reviewed (§3.4); no deleted navmeshes or unexpected deleted
   references from our mods.
4. **Plugin limits**: full plugins and light plugins within the engine's limits.
5. **Version match**: every script-extender plugin is the build for our exe version.
6. **Archives**: each mod's `.ba2` and loose files are what its review says.
7. **Content scans**: Lanes A and B re-run for the stage's areas (`04` §4.1).
8. **Baseline verify**: original install unchanged.

Results: `PASS` / `FAIL` / `PASS with notes`. A `FAIL` means rolling back the stage
(`06-backup-and-restore.md` §6.4) or fixing it, then re-checking.

## 5.2 In-game checks (only after Final gate B: your go-ahead)

1. Launches from the mod manager; main menu; no warnings.
2. New game through to the first save, then quit and reload.
3. Saves land in the profile, not in `Documents\My Games\Fallout4\Saves`.
4. Crash logs reviewed (if a crash logger is installed).
5. A 30-minute session without a crash.
6. Lane C of the content audit.

Not playing until the end means crashes or broken quests caused by a mod are found
late, all at once. Each stage's backup makes it possible to roll back to any stage.

## 5.3 Results by stage

| Stage | Date | Manager | LOOT | FO4Edit | Limits | Versions | Archives | Scans | Baseline | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| S0 | | | | | | | | | | |

## 5.4 Content-audit evidence

Links to the rows of `04-content-audit-checklist.md` with evidence: scan output
files, location visits (`spoilers/audit-locations.md`) and playthrough notes.

| Date | Area | Base/DLC | Method (scan/location/play) | Found | Result |
|---|---|---|---|---|---|

## 5.5 Crashes and issues (after Final gate B)

| Date | Stage | What happened | Crash log | Cause | Fix |
|---|---|---|---|---|---|
