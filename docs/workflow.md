# Workflow — stage gates

> **No-play rule (decision 2):** the game is not launched, tested or played at any
> gate before Final gate B. Every check up to then works on files only: the mod
> manager, LOOT, FO4Edit, archive listings, hash manifests.
>
> **Spoiler-free rule (decision 3):** nothing written for you contains story
> details. They go in `spoilers/` and reports point to them by id.

The gates run once per version: see `08-release-plan.md`.

Each gate ends with a line in `decisions/decision-log.md`. Nothing moves to the
next gate without it. ⚠ marks steps that need your explicit approval first.

## Gate 0 — Inspect (read-only)

- [ ] Run `Inspect-Fallout4.ps1` / `inspect_fallout4.py` on the gaming PC.
- [ ] Record in `docs/01-installation-report.md` §1: OS, store/platform, exe
      version and game generation, DLC present, Creation Club / Creations
      content present, any **existing** mods, script extender, ENB/ReShade.
- [ ] Note anything that blocks modding (for example, the Microsoft Store /
      Game Pass build and F4SE support; see `platform-notes.md`).
- **Decision:** platform (Windows / Linux), mod manager, install approach (Gate 2).

## Gate 1 — Back up and take a baseline (read-only on the originals)

- [ ] `Backup-Fallout4UserData.ps1` / `backup_userdata.py` → saves, INIs, plugins.txt into `backups/`.
      Verify the copy (the script hashes both sides).
- [ ] `Baseline-Manifest.ps1` / `baseline_manifest.py` **Create** → hash manifest of the game folder
      (`-IncludeArchives` is slow but recommended once).
- [ ] Turn off automatic game updates for this game (Steam: *Only update this
      game when I launch it*, and always launch the modded profile through the
      mod manager). Record the current build id.
- [ ] Recommended: a system-level backup or snapshot of the PC (your call).

## Gate 2 — Isolated mod setup ⚠ (decided: B, in place: decision 7)

Choose one (recommendation in `platform-notes.md` §"Isolation"):

- **A. Stock Game copy** (recommended): copy the game folder to a separate
  location and point the mod manager at the copy. The original is never touched,
  and Steam updates can't change the copy's version under you. Needs the free disk space.
- **B. In place with a virtual file system** (MO2 on Windows): Data is
  virtualised, but script-extender files have to go in the game root.

Then:
- [ ] Portable MO2 instance outside the game folder, a new profile
      **`Teen Conversion`** with *profile-specific saves* and *profile-specific
      INIs* turned on.
- [ ] Check the profile **from its files, without launching**: profile-specific
      saves and INIs on in `profiles\Teen Conversion\settings.ini`, the profile's own
      INIs present, the instance's game path pointing at the Stock Game copy.
- [ ] `Baseline-Manifest.ps1` / `baseline_manifest.py` **Verify** → no changes to the original install.

## Gate 3 — Review the mod list ⚠

For every mod on the list you send:
- [ ] Copy `reviews/_TEMPLATE.md` → `reviews/<NNN>-<slug>.md` and fill it in
      **before** downloading: source, author, version, game-version needs,
      requirements, patches, known issues (posts, bugs and changelog tabs), permissions,
      what content it changes, what it does **not** change. Mod pages often
      describe the story: the review says only *what type of content* in *which
      DLC*. Anything more specific goes in `spoilers/reviews/<id>.md`.
- [ ] Add a row to `inventory/mods.csv` with `review_status = pending`.
- [ ] Map each mod to the audit areas it covers (`04-content-audit-checklist.md`).
      Gaps are listed in the compatibility report as "uncovered".
- **Decision:** approve / reject each mod; install order and stages.

## Gate 4 — Download and verify

- [ ] Download only from the source named in the review (Nexus Mods, Bethesda
      Creations, the author's official page). No re-uploads or mirrors.
- [ ] Each archive goes in its own folder under `quarantine/`. Record SHA-256 and size
      in the inventory. Look inside before installing: unexpected `.exe`/`.dll`
      or root files are a stop.

## Gate 5+ — Install in stages

One stage at a time, in this order (adjusted to the approved list):

| Stage | Content |
|---|---|
| S0 | Empty profile set up (Gate 2), not launched |
| S1 | Frameworks: script extender, Address Library, crash logger |
| S2 | Community bug fixes (only if approved; many content mods need them) |
| S3 | Violence/gore presentation |
| S4 | Language and dialogue |
| S5 | Substances |
| S6 | Sexual content and romance |
| S7 | Mature themes, quests, environmental storytelling |
| S8 | DLC-specific changes |
| S9 | Compatibility patches |

Per stage:
- [ ] Install in the mod manager only. Update the inventory (`install_stage`, priority, load order).
- [ ] LOOT sort and a FO4Edit conflict check → `03-compatibility-report.md`.
- [ ] Back up the profile (`06-backup-and-restore.md` §3).
- [ ] Run the stage's **offline** checks (`tests/stages/`) → `05-testing-report.md`. No launching.
- [ ] `Baseline-Manifest.ps1` / `baseline_manifest.py` **Verify**.
- **Decision:** stage accepted, or roll back.

## Final gate A: offline audit complete (still no launching)

- [ ] Lanes A and B of `04-content-audit-checklist.md` run on the full modded
      profile (base game, every DLC, Creations). Every hit is fixed, or listed.
- [ ] Generate the two documents (`docs/12-pre-launch-reports.md`): the remaining list and
      the confidence report. The verdict must say **READY FOR YOUR DECISION**.
- [ ] You get the **remaining list**, spoiler-free: everything above the Teen line
      that is still there, each item with its id, type, base game or DLC, kind of place,
      group (removed / softened / avoidable / unavoidable) and why it couldn't be
      removed. Exact names and places are in `spoilers/remaining.md`.
- **Decision (yours):** is the remaining list acceptable? If not, back to Gate 3
  for more mods or patches. The game stays closed until you're satisfied.

## Final gate B: first launch ⚠ (only with your explicit go-ahead)

- [ ] Only now: stability checks (`05-testing-report.md` §5.2) and Lane C in game.
      If you'd rather, someone else can do this first.
- [ ] Anything found in game goes back to fixing. You decide whether to carry on.
- [ ] The final report states what was checked and how, not "the game is clean".
