# Voice mutes (decision 10)

Mutes the estimated window around each swear, slur, blasphemy or sexual word in voiced
lines (mild language included: decision 19) and writes the results as a new MO2 mod,
**Teen Voice Mutes**. The game's archives are only read. Subtitles get matching `--`
edits through `scripts/fo4edit/TeenPatch_Subtitles.pas`.

## Tools on the PC (official sources)

| Tool | From | Why |
|---|---|---|
| Python 3 | python.org (tick "Add to PATH") | Runs `voicemute.py` |
| xWMAEncode.exe | Microsoft DirectX SDK (June 2010), Microsoft's download centre: `Utilities\bin\x86\xWMAEncode.exe` | Decodes and re-encodes the game's xWMA audio |
| BSArch | zilav's page on Nexus (Fallout New Vegas section, mod 64745; works for Fallout 4) | Unpacks the voice archives |

## Order

1. **Export and scan** (already built): `TeenPatch_ExportText.pas` → `textscan.py` →
   `spoilers/scans/mute_plan.csv` + `subtitle_edits.tsv`. Run the export **with the
   Language Filter installed**, so lines it already fixed don't come up again.
2. **Unpack the voice archives** for the version's add-ons, read-only on the game:
   ```
   BSArch.exe unpack "C:\Games\SteamLibrary\steamapps\common\Fallout 4\Data\Fallout4 - Voices.ba2" C:\Modding\work\voices -mt
   ```
   (plus each v1 add-on's `* - Voices*.ba2`, if it has one).
3. **Dry run** (lists what would be muted, changes nothing):
   ```
   python voicemute.py --plan mute_plan.csv --voices C:\Modding\work\voices --out "C:\Modding\MO2\mods\Teen Voice Mutes" --override "C:\Modding\MO2\mods\Fallout 4 Language Filter" --dry-run
   ```
4. **Real run**: the same with `--xwma C:\Modding\Tools\xWMAEncode.exe` instead of `--dry-run`.
4b. **Check**: the same with `--check` added: decodes every finished file and measures each mute window (`voicemute_check.csv`); must say every file is silent.
5. In MO2: enable **Teen Voice Mutes**, priority **above** the Language Filter.
6. FO4Edit: `TeenPatch_Subtitles.pas` (with `subtitle_edits.tsv` in `Edit Scripts`).

## How a line is changed

- File: `Sound\Voice\<plugin>\<voice type>\00<INFO id>_<response>.fuz`; every voice type's copy gets muted.
- `.fuz` = `FUZE` header + the line's **lip-sync data (kept as it is)** + xWMA audio.
- Audio window = the word's position in the subtitle × the line's length, plus
  **0.30 s + 6% of the line** each side, with 10 ms fades. Mutes closer than 0.15 s are
  joined, so no sliver of a word is left between them. A short or mostly-swearing
  line is muted whole. The length never changes, so lips and timing stay in step.
- Output is a loose `.fuz` with the original's exact path: loose files override the
  game's archives (the standard rule), and MO2 priority decides between mods.

## Status

`python3 -I test_voicemute.py`: 13 tests, passing 2026-11-29, on synthetic files, with
a stand-in for xWMAEncode (Windows-only). The first real run on the PC tests the real
encoder: check `voicemute_report.csv` (no ERROR rows) before enabling the mod.
