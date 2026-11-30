# 13. Build day: one command

`scripts/build/teen_build.py` runs every build step in order and **stops at the first
problem** with a plain explanation. The game is never started.

## Once

1. Copy `scripts/build/build-config.example.json` to `scripts/build/build-config.json` and set the
   paths (MO2, profile, FO4Edit's `Edit Scripts`, and the optional tool inputs). Steps whose inputs
   aren't set are **skipped and listed as skipped**, never silently.
2. The scanner's word lists must be on the PC in `spoilers/wordlists/` (not in the public repo:
   Claude copies them over the tunnel). The first step checks.

## Each build

```
python scripts\build\teen_build.py --config scripts\build\build-config.json
```

| # | Step | You | What it checks |
|---|---|---|---|
| 1 | preflight | — | Paths, profile, word lists; the game is closed |
| 2 | backup | — | Teen Patch, Teen mods and profile backed up and verified |
| 3 | baseline | — | The original game folder is unchanged |
| 4 | inputs | — | Scripts and lists copied into `Edit Scripts` |
| 5 | export | **FO4Edit: ExportText** | The text as it is *before* the patch (what the mute plan needs) |
| 6 | scan | — | Mute plan, subtitle and text edits |
| 7 | patch | **FO4Edit: the 10 Teen Patch scripts, in the order shown; save TeenPatch.esp** | The patch was really saved and updated, then moved into its own mod |
| 8 | voice | — | Lines muted, then every window measured silent |
| 9 | gore | — | Gore materials blanked (shared ones skipped and reported) |
| 10 | undergarments | — | White undergarments built |
| 11 | blankart | — | Failing perk animations → thumbs-up |
| 12 | survey | **FO4Edit: Survey + ExportText** | A fresh survey and export *with* the patch |
| 13 | verify | — | Every change checked independently (`verify_summary.txt`) |
| 14 | reports | — | Remaining list + confidence report (`environment\reports\`) |
| 15 | prelaunch | — | Pre-launch check, **check only** |

For the **FO4Edit** steps it waits for Enter, then checks that the output file is **newer than
the step**: an old or missing file stops the build ("did the script run without errors?").

- **List the steps:** `--list`. **Resume** after fixing something: `--from <step>`. **One step:** `--only <step>`.
- **Log:** `environment\build-<time>.log`.
- With the tunnel up, Claude can run everything except the FO4Edit steps.

Tests: `python3 -I scripts/build/test_teen_build.py`, 7 tests with stand-ins for every command
and for you running FO4Edit:
- a full run in order, skipping what isn't configured and saying so
- the scanner runs on the "before" export and the checker on the "after" one
- the game is never started
- it stops at the first failure, and nothing after it runs
- an FO4Edit output that wasn't refreshed stops the build
- missing word lists stop the first step
- non-interactive mode stops at FO4Edit
- resuming at a step
