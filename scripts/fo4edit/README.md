# Teen Patch: FO4Edit scripts

Untested so far (written 2026-11-29, before the PC exists). The first run on the PC
is their test. Neither script starts the game.

| File | What it does | Writes |
|---|---|---|
| `TeenPatch_ListAlcoholTobacco.pas` | Step 1: lists every alcohol and tobacco item with its exact name, plugin and id | `TeenPatch_alcohol_tobacco.csv` only. **Changes nothing in the game data** |
| `TeenPatch_Rename.pas` | Step 2: gives them the names in `teen-patch-names.txt` | `TeenPatch.esp` only (created if missing). Never touches the game's own files |
| `teen-patch-names.txt` | The rename list (decision 9) | — |
| `TeenPatch_ExportText.pas` | Read-only: exports every dialogue line, prompt and text field for the scanner (`scripts/textscan/`) | `TeenText_export_before.tsv` / `_after.tsv` (**mature material**: to `spoilers/scans/` unopened). Changes nothing |
| `TeenPatch_Subtitles.pas` | Puts the scanner's `--` subtitle edits (matching the voice mutes) into the patch | `TeenPatch.esp` only. Messages show ids and counts, no dialogue text |
| `TeenPatch_HideDialogue.pas` + `teen-patch-hide-dialogue.txt` | DRAFT: hides flirt/romance options (never-true condition) | `TeenPatch.esp` only |
| `TeenPatch_Perks.pas` + `teen-patch-perks.txt` | DRAFT: strips Cannibal's effects, new names/descriptions for perks you pick | `TeenPatch.esp` only |
| `TeenPatch_NoSmoking.pas` + `teen-patch-smoking.txt` | DRAFT: blocks smoking animations, switches off smoking markers/furniture outside merged meshes | `TeenPatch.esp` only |
| `TeenPatch_Gore.pas` + `teen-patch-gore.txt` | DRAFT: switches off placed gore outside merged meshes (skips anything something else points at) | `TeenPatch.esp` only |
| `TeenPatch_Outfits.pas` + `teen-patch-outfits.txt` | DRAFT: swaps revealing clothing for modest vanilla clothing in outfits, leveled lists, characters, containers and placed copies | `TeenPatch.esp` only |
| `TeenPatch_Undergarments.pas` + `teen-patch-undergarments.txt` | DRAFT: skins (unclothed bodies) use the white undergarment models (decision 20) | `TeenPatch.esp` only (one new addon record per skin) |
| `TeenPatch_TextEdits.pas` | Puts the scanner's `--` edits into every OTHER text field (terminals, notes, books, messages, names, prompts) | `TeenPatch.esp` only |
| `TeenPatch_LoadScreens.pas` + `teen-patch-loadscreens.txt` | DRAFT: removes loading screens' 3D models (all, or the listed ones) | `TeenPatch.esp` only |
| `TeenPatch_Survey.pas` | Read-only survey: sizes the gore, outfits, smoking, perks and dialogue jobs | `TeenSurvey_summary.txt` (**counts only, spoiler-free**) + `TeenSurvey_*.csv` detail files (**spoilers**: move to `spoilers/scans/` unopened). Changes nothing |

## How to run (on the PC, through MO2's Teen profile)

**On build days, use the build runner** (`scripts/build/teen_build.py`, `docs/13-build-day.md`): it
copies each script's inputs into `Edit Scripts`, tells you which script to run when, and checks
its output. The steps below are the renames, by hand, for reference.

0. **Back up first:** `scripts\windows\Backup-TeenMods.ps1` (copies the Teen Patch and the profile, verified).

1. Copy the `.pas` and `.txt` files into FO4Edit's `Edit Scripts` folder.
2. Start FO4Edit **from MO2** with the `Teen Conversion` profile, so it sees exactly that load order.
3. **Step 1:** right-click any plugin → *Apply Script* → `TeenPatch_ListAlcoholTobacco`.
   Check the CSV: every old name in `teen-patch-names.txt` should appear with that exact spelling.
   Put the two quest wines in by id (`form:<plugin>:<id> => …`).
4. **Step 2:** *Apply Script* → `TeenPatch_Rename`. The Messages tab shows each
   rename and every list line that matched **nothing**. Fix those and run it again (safe to repeat).
5. Close FO4Edit, tick **only** `TeenPatch.esp` to save. In MO2 it lands in *Overwrite*:
   move it into a new mod called **Teen Patch**, then put it in the inventory.

## What it changes

Only the **name** of each item. Effects, drunk effects, addiction, models, labels
on the bottles and voiced lines are all left as they are (decisions 8–9).

## Things to check on the first run

- `AddNewFileName(name, True)` creates an ESL-flagged plugin in recent FO4Edit
  versions. If FO4Edit complains about it, create `TeenPatch.esp` by hand and run again.
- The tobacco/ashtray items are junk (`MISC`) records. Step 1 shows whether their
  in-game names match the list.

Characters smoking will be handled in a separate script (idle animations, not names).
