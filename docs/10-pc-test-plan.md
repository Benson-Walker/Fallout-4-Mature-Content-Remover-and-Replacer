# 10. Checks on the PC, with rough times

Everything here runs **without starting the game** (no-play rule). Times are estimates:
"hands-on" is you at the keyboard, "wait" is the PC working on its own. 🔌 = I can run
it myself once the tunnel (step 7) is up, and you only need to keep the tunnel open.

| # | Check | Who | Hands-on | Wait | Pass when |
|---|---|---|---|---|---|
| 1 | Steam: the add-on checkboxes exist; auto-update set to "when I launch it"; three add-ons + HD textures unticked | You | 5 min | download 1-3 h | Steam shows them unticked; the game isn't started |
| 2 | Inspection script | You (🔌 later) | 5 min | 2 min | Report shows 1.11.x, the right add-ons, no existing mods |
| 3 | User-data backup | You / 🔌 | 2 min | 1 min | "Verified: every copied file matches" |
| 4 | Baseline of the game folder (with archives) | You / 🔌 | 2 min | 15-45 min | Manifest written |
| 5 | MO2 portable instance + Teen profile, from its files | You | 20 min | — | Profile has its own saves/INIs; no game launch |
| 6 | Gore settings in the profile INI | 🔌 | 2 min | — | Script reports both settings set; original INIs untouched |
| 7 | Remote tunnel: set up + first connection | You | 20-30 min | — | I can reach the PC; closing the window cuts me off |
| 8 | FO4Edit through MO2: first load (builds its reference info) | You | 5 min | 5-15 min | "Background Loader: finished" |
| 9 | Survey script | You (🔌 if FO4Edit runs headless) | 2 min | 10-30 min | `TeenSurvey_summary.txt` has non-zero gore counts |
| 10 | Alcohol/tobacco list → names fixed → rename → save `TeenPatch.esp` | You + me | 15 min | 2 min | Every name matched; nothing NOT FOUND |
| 11 | Text export | You / 🔌 | 2 min | 10-30 min | `TeenText_export_before.tsv` written (mode "before") |
| 12 | Scanner (runs on the helper server) | Me | — | 1-5 min | `summary.txt` counts; mute plan written |
| 13 | Voice tools: Python, xWMAEncode (DirectX SDK), BSArch | You | 20-30 min | — | Each runs (version/help text) |
| 14 | Unpack the voice archives | 🔌 | 2 min | 10-20 min | Voice folder full of `.fuz` files (a few GB) |
| 15 | Voice mutes: dry run, then a 5-line pilot I check by measuring the audio | 🔌 | — | 10 min | Silence exactly in the windows; lip data unchanged; no ERROR rows |
| 16 | Voice mutes: full run | 🔌 | — | 15-60 min | Report has no ERROR rows |
| 17 | Subtitle edits into the patch | You / 🔌 | 5 min | 5 min | Counts match the mute plan; nothing NOT FOUND |
| 18 | Dialogue-hide, perks, smoking drafts (after their lists are filled from the survey) | You / 🔌 | 10 min each | 5 min each | Counts as expected; "manual look" items listed |
| 18b | Gore: unpack material + mesh archives (incl. each plugin's merged scenery); `gore_blank.py --dry-run`, then real run; `precombine_blank.py --dry-run`, then real run; open one blanked material in Material Editor; `TeenPatch_Gore.pas` | 🔌 / You | 15 min | 20-40 min | Report: shared materials skipped, the rest blanked; material shows alpha test on; counts as expected |
| 18c | White undergarments: every skin listed by the survey; garment has male + female models; model copies' material paths swapped; material and white texture present; skins point at the new parts | 🔌 / You | 10 min | 5 min | All skins covered; files check out (mesh viewer); in-game look confirmed at the first launch |
| 19b | Blank art: `blank_art.py video-info` on the videos; black frames + RAD for any failing one; `blank_art.py perk` for failing cards; `TeenPatch_LoadScreens.pas` | 🔌 / You | 15 min | 10-30 min | Blanks have the original's length/size; perk copies in place; loading screens cleared as decided |
| 19 | Video frames (RAD Video Tools) + perk-card frames (JPEXS Free Flash Decompiler, from its GitHub) + texture PNGs (`Export-ReviewImages.ps1`, Microsoft texconv); contact sheets built on the helper server | You / 🔌 | 15 min | 20-40 min | Frame folders I can review |
| 20 | Each install stage: LOOT sort + FO4Edit conflict check | You / 🔌 | 10-20 min per stage | — | No errors; every conflict explained |
| 22 | Pre-launch check: `Start-TeenFallout4.ps1` (check only) during set-up, then `-Record` once the audit is done | 🔌 | 1 min | 1-3 min | During set-up it lists what's still missing; after `-Record`, **ALL CHECKS PASSED** |
| 23 | Pre-launch check catches problems: switch off one mod in MO2, run the check: must say **BLOCKED**; switch it back: must pass | 🔌 | 5 min | 2 min | Blocks on the change, passes after |
| 24 | After each build: fresh text export + survey, then `verify_build.py` (helper server); `voicemute.py --check` on the PC | 🔌 | 2 min | 15-40 min | `verify_summary.txt` RESULT: PASS; every mute window silent |
| 25 | Final gate A: generate the remaining list + confidence report (`make_reports.py`, helper server) | Me | — | 1 min | Verdict READY FOR YOUR DECISION; you read both |
| 26 | Build runner: `teen_build.py --list`, then a full run (`docs/13-build-day.md`) | You + 🔌 | the FO4Edit steps | 1-2 h | Every step OK or listed as skipped; ends with the reports |
| 21 | Baseline verify (after set-up and after every stage) | 🔌 | 1 min | 15-45 min | **UNCHANGED** |

**Roughly:** 3-4 hours of your hands-on time, plus 3-6 hours of the PC working on its
own, spread over several days. Once the tunnel works, most of the 🔌 rows drop to
"keep the tunnel open". The FO4Edit rows depend on whether FO4Edit can run its scripts
without a window (to be tried at step 9).

What these checks can't do is play the game. The first launch comes only after the
offline audit, my confidence report and your decision (decision 11).
