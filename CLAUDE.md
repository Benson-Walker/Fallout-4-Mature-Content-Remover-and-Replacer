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
  **Teen profile's** INI only, never the original.
- Anything added through the in-game Creations menu stays out of the Teen profile until audited.

## Where things are

- Candidate mods and gaps: `docs/07-candidate-mod-list.md`; inventory: `inventory/mods.csv`.
- Planned custom "Teen Patch" (FO4Edit scripts): chem renames, addiction off,
  drunk effects off, romance/Cannibal perks off, flirt options hidden, modest outfits,
  DLC subtitle swearing, gore decorations (art swap + disabling refs that aren't precombined).
- Scripts: `scripts/windows/` (PowerShell 5.1, ASCII only), `scripts/linux/` (Python).
