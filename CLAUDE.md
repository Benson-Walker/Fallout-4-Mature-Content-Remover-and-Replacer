# CLAUDE.md — Fallout 4 Teen Conversion

Benson's project: a reversible, modded Fallout 4 (Steam, **Game of the Year Edition**)
reduced from M toward a comfortable T. Read `README.md`, `docs/workflow.md` and
`decisions/decision-log.md` first. They hold the current state and every decision.

## Hard rules (the user's, non-negotiable)

1. **No-play rule (decision 2).** Never launch, test or play the game: not
   `Fallout4.exe`, `Fallout4Launcher.exe`, `f4se_loader.exe`, nor Steam's Play button. That holds
   until the offline audit is done (workflow Final gate A) **and** the user explicitly
   approves the first launch. "Testing" means file-level checks only: MO2, LOOT,
   FO4Edit, BSArch, hash manifests, text scans.
2. **Spoiler-free (decision 3).** Everything written for the user (chat replies,
   reports, checklists, reviews) describes content by type, base game / DLC and kind of
   place, with an id. No plot events, twists, endings, quest outcomes, character
   secrets, or named places/characters tied to story. Details go only in `spoilers/`,
   and reports point there by id.
3. **Review before download; no unverified downloads.** Only from the source named in
   the mod's review (Nexus, Bethesda Creations, the author's own page). No mirrors or re-uploads.
4. **Approval before anything destructive or irreversible.** Log each approval in
   `decisions/decision-log.md`.
5. **Never claim the game is free of mature content.** Report what was checked and what remains.
6. **Never run `Start-TeenFallout4.ps1 -Launch`** and never write `decisions/first-launch-approved.txt`.
   Only the player does those (decision 17). Check-only and `-Record` are fine.

## Set-up decisions

- Windows PC: i5 9th gen, 16 GB, 240 GB SSD, budget GPU (decision 5).
- **Mod in place with Mod Organizer 2** (decision 7): mods stay in MO2's virtual file
  system; saves and INIs are profile-specific; the baseline manifest is checked every stage.
  **Never clean official masters in place** with FO4Edit; clean copies kept as an MO2 mod.
- Gore settings `bDisableAllGore=1` and `bBloodSplatterEnabled=0` go in the
  **Teen profile's** INI only, never the original. (The stat-video setting is NOT used: 24.)
- `spoilers/` and `docs/remote-access.md` are never pushed (public repo).
- Anything added through the in-game Creations menu stays out of the Teen profile until audited.

## Where things are

- Candidate mods and gaps: `docs/07-candidate-mod-list.md`; inventory: `inventory/mods.csv`.
- Teen Patch (FO4Edit scripts, `scripts/fo4edit/`): alcohol/tobacco renames (chems and
  ALL addiction and drunk effects KEPT: decisions 8-9), subtitles + all other text with
  Tier 1 words as `--` (mild language too: 19), flirt/romance hidden, Cannibal stripped and
  locked as "Impossible Antics" (16), Bloody Mess unchanged (15), smoking off, outfits
  swapped, gore props off, white undergarments for unclothed bodies (20), loading-screen
  models removed (21).
- Separate mods built by the Python tools: Teen Voice Mutes, Teen Gore Blanks, Teen
  Undergarments, Teen Blank Art (stat videos Strength/Endurance/Luck, thumbs-up perk art: 23-25).
- Story videos and cutscenes are KEPT unless a person the player chooses fails them (22).
- Tolerance (18): Tier 1 must be gone; Tier 2 a few leftovers OK. Version 1 = base game +
  3 workshop add-ons (13); Automatron/Far Harbor/Nuka-World are not installed until v2/v3.
- After every build: `scripts/verify/verify_build.py`, then `scripts/report/make_reports.py`.
  Always `git pull --rebase` before pushing (the player edits on GitHub too).
- Scripts: `scripts/windows/` (PowerShell 5.1, ASCII only), `scripts/linux/` (Python).
