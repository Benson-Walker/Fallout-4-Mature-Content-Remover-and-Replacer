# 11. Verification: how each piece is proven to work

Spoiler-free. The rule: **a script saying it worked is not proof.** Each piece is checked by
something *other* than the script that made it, and the result is logged here with a date.
Nothing in this table is verified yet: the PC hasn't arrived (2026-11-30).

## Evidence levels

| Level | Meaning |
|---|---|
| **T** | Automated tests on this project's helper server (sample data; some real Fallout 4 file formats) |
| **F** | Checked offline on the PC, against the real game files, by an independent check |
| **G** | Seen in the game: only at the first launch (decision 11), Tier 1 already checked offline |

## Per piece

| Piece | What proves it | Pass when | T | F | G |
|---|---|---|---|---|---|
| Original game untouched | `Baseline-Manifest.ps1 -Mode Verify` after every stage | UNCHANGED | — | ☐ | — |
| Gore + screen blood settings | `Start-TeenFallout4.ps1` reads the profile INI (and the other INIs can't undo it) | Both set; no override | — | ☐ | ☐ blood/dismemberment absent in combat |
| Alcohol/tobacco names | `verify_build.py` on a **fresh** text export | Every old name gone, every new name present | ✅ | ☐ | — |
| Subtitles (`--`) | `verify_build.py`: re-scan of the fresh export | No Tier 1 word left in any spoken line | ✅ | ☐ | — |
| Other text: terminals, notes, books, messages, names, prompts | `verify_build.py`: same re-scan | No Tier 1 word left anywhere | ✅ | ☐ | — |
| Voice mutes | `voicemute.py --check`: decodes every finished file and measures the windows; `verify_build.py`: every planned line processed | Every window silent; no line missing or errored | ✅ | ☐ | ☐ pilot lines heard as silent |
| Flirt and romance options | `verify_build.py` on a fresh survey (`blocked=yes`) | Every flirt option blocked | ✅ | ☐ | — |
| Impossible Antics (Cannibal) | `verify_build.py` on a fresh survey | No effects, locked, level ≥ 255, renamed | ✅ | ☐ | ☐ can't be picked |
| Smoking animations | `verify_build.py` on a fresh survey | Every listed animation blocked | ✅ | ☐ | — |
| Revealing clothing | `verify_build.py` on a fresh survey | No listed item left in any outfit | ✅ | ☐ | ☐ |
| Gore props (outside merged meshes) | `verify_build.py` on a fresh survey | None of the listed props still on (except the "manual look" list) | ✅ | ☐ | ☐ |
| Gore materials (inside merged meshes) | `gore_blank.py` report + one blanked material opened in Material Editor | Blanked, or listed as shared | ✅ | ☐ | ☐ invisible in the scenery |
| Shared-material gore in merged scenery | `precombine_blank.py` report; `verify_build.py` ("Gore in merged scenery" checks); one edited scenery file reopened in NifSkope | Hidden in every area where only gore uses it; the rest WARNed for your decision | ✅ | ☐ | ☐ |
| White undergarments | `verify_build.py` on a fresh survey; models opened in a mesh viewer (NifSkope) | Every listed skin uses the new part; models open with the `_W` materials | ✅ | ☐ | ☐ look on a moving body |
| Videos and perk cards | Replacement files present in the Teen Blank Art mod (covered by the pre-launch check's audited state); JPEXS-edited `LevelUpMenu.swf` reopened and the 5 pictures checked; story videos judged by the player's chosen person | Every decided replacement in place | ✅ (tools) | ☐ | ☐ |
| Loading screens | FO4Edit: listed (or all) loading screens have no model in the winning version | No model left where decided | — | ☐ | — |
| External mods | Review file + file check at download (contents, masters) + LOOT/FO4Edit conflicts | No missing masters; every conflict explained | — | ☐ | — |
| Pre-launch check | Test plan row 23: switch one mod off → must BLOCK; switch back → must pass | Blocks, then passes | — | ☐ | — |
| Save backups | `-Launch` output + compare a backup folder with the saves | Every file matches | — | ☐ | — |

## Running the build check

After each build session, export the text and run the survey again (FO4Edit, Teen
profile, **with** the Teen Patch loaded), then on the helper server:

```
python3 scripts/verify/verify_build.py --out spoilers/scans/verify \
    --export spoilers/scans/TeenText_export_after.tsv --survey spoilers/scans/survey-after \
    --names scripts/fo4edit/teen-patch-names.txt --perks scripts/fo4edit/teen-patch-perks.txt \
    --smoking scripts/fo4edit/teen-patch-smoking.txt --outfits scripts/fo4edit/teen-patch-outfits.txt \
    --gore scripts/fo4edit/teen-patch-gore.txt --gore-manual <manual-look ids> --gore-report <blank_report.csv> \
    --undergarments scripts/fo4edit/teen-patch-undergarments.txt \
    --mute-plan spoilers/scans/mute_plan.csv --voice-report <voicemute_report.csv>
```

`verify_summary.txt` is counts only (spoiler-free, fine for you to read): one line per
check, `[PASS]`, `[FAIL]` or `[WARN]`, and an overall RESULT. Running it with no inputs
says **NOTHING CHECKED**, which is never a pass. Details go to `verify_details.csv`
(mature material, stays in `spoilers/`).

Tests: `python3 -I scripts/verify/test_verify_build.py`. Three scenarios, each running all
11 checks: everything landed → all PASS; every change failed → every check FAILs (or
WARNs); no inputs → NOTHING CHECKED. They also confirm the summary contains no words or ids.

## Log

| Date | Piece | Level | Result | Notes |
|---|---|---|---|---|
