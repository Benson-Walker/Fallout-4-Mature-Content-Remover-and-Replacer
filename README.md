# Fallout 4 Mature Content Remover and Replacer (AKA Fallout Cleaner)
# VERY EARLY IN DEVELOPMENT - USE AT YOUR OWN RISK
# YOU MUST HAVE FALLOUT 4 INSTALLED! COMPATIBILITY WITH DLCs IS LIMITED!

A tool for removing most mature content in Fallout 4 with the goal of bringing it down to more of a "T" level. Please note that the dark themes and tone of the game can only be softened, not removed.

Have you ever wanted to play Fallout 4 but don't want to deal with all of the messy gore, frequent language, and sexual themes?

Use this tool to remove and/or replace most of the Mature content in Fallout 4. It removes gore bags/piles and other gore decorations (switched off, or made invisible where they're baked into the scenery), turns off blood spatter, dismemberment, exploding heads/limbs and VATS Kill Cameras, and cleans up disturbing items from super mutant and raider camps. It removes profanity (strong and mild) from subtitles and mutes it in vocal lines, along with slurs and sexual lines. Romance and Flirting options in dialogue and most questlines tied to Romance are hidden, and Inneudo in dialogue is removed as much as possible, but some dialogue might slip past the filters. Revealing and/or skimpy outfits on NPCs are replaced with existing modest outfits, and when clothes are looted or traded away, bodies show plain white undergarments instead of underwear. Gory and/or Violent or innapropriate animations in perk animations and tutorial videos are removed. Some perks are taken out of play: the Cannibal perk is renamed "Impossible Antics", does nothing, and can't be picked, and Lover's Embrace can't be earned. Bloody Mess and Party Boy/Girl stay as they are (with gore off, nobody visibly explodes). "Chems" are kept as well as all addiction mechanics, but Alcohol and Tobacco products are renamed (drunk effects and alcohol addiction stay; the bottles and packs keep their original look). Smoking animations are removed where possible from characters. A pre-launch check makes sure the game only ever starts with everything in place, and your saves are backed up before every session.


# THIS IS A VERY ROUGH FIRST VERSION AND IS LARGELY INCOMPLETE. SOME CONTENT MAY SLIP PAST THE FILTERS. PLEASE USE AT YOUR OWN RISK!!!

It is reccomended that you use the provided external mods in tandem with this to remove VATs Killcams, most Gore Bags, etc. - Stuff that could easily slip through my scripts. 

Recommended external mods (reviewed in [`reviews/`](reviews/)):
- [Fallout 4 Language Filter](https://www.nexusmods.com/fallout4/mods/54) (High level)
- [1st Person No Cinematics or Slowmo VATS](https://www.nexusmods.com/fallout4/mods/97695) (the version that keeps slow motion)
- [No Wounds on Player Body](https://www.nexusmods.com/fallout4/mods/67236)
- [NO BLOOD](https://www.nexusmods.com/fallout4/mods/2749)

Intended for use on Windows 11 only. Built with limited Linux compatibility. 

Use with Mod Organizer 2!

## Current status

- **Version 1 covers the base game + the Wasteland, Contraptions and Vault-Tec Workshop add-ons.**
  Automatron, Far Harbor and Nuka-World come in later versions; until then, don't install them.
- **All of version 1's tools are written. Nothing has been run in the game yet.**

  | Part | State |
  |---|---|
  | Text scanner, voice muting, gore material blanking, white undergarments, image review, blank art, build verifier, report generator, build runner (Python) | Built; **80 tests passing** on sample data and a real Fallout 4 material file |
  | Teen Patch scripts (FO4Edit): renames, subtitles, other text, hidden dialogue, perks, smoking, outfits, gore, undergarments, loading screens, survey, text export | Written and structure-checked; first real run on a Windows PC |
  | Windows scripts (PowerShell): inspection, backups, baseline, profile settings, image export, pre-launch check | Written and reviewed; first real run on a Windows PC |

  The first runs happen on a Windows PC; see [`docs/10-pc-test-plan.md`](docs/10-pc-test-plan.md).
- **Start the game only through `scripts/windows/Start-TeenFallout4.ps1 -Launch`.** It checks the whole
  setup against the audited state, backs up your saves, and refuses to start if anything differs.
- The scanner's word lists aren't published here. See [`scripts/textscan/README.md`](scripts/textscan/README.md).

## How it all works

**The game's own files are never changed.** Everything is layered on top through Mod
Organizer 2, so switching a piece off in MO2 brings the original back.

### The layers

| Layer | What it is | What it does |
|---|---|---|
| Profile settings | Two lines in the Teen profile's INI (`Set-TeenProfileGore.ps1`) | Turns off dismemberment, combat blood and blood on the screen |
| External mods | The [recommended mods](#current-status), each reviewed in `reviews/` | Kill cameras, base-game swearing (voice + text), wound marks, leftover blood |
| **Teen Patch** (`TeenPatch.esp`) | One plugin, built by our FO4Edit scripts in `scripts/fo4edit/` | Renames alcohol and tobacco; subtitles and every other text (terminals, notes, names) with muted words as `--`; hides flirt and romance options; locks and empties the Cannibal perk; blocks smoking animations; swaps revealing clothing for modest clothing already in the game; switches off placed gore; points the game's "skins" (unclothed bodies) at the white undergarments |
| **Teen Voice Mutes** | Loose voice files, built by `scripts/voicemute/` | The same voice lines with a silent window where a swear, slur or sexual word was. Lip-sync and length unchanged |
| **Teen Gore Blanks** | Loose material and scenery files, built by `scripts/gore/` | Gore materials made invisible at their original paths, which also reaches gore baked into the game's merged scenery. Where a gore prop shares its material with normal things (like corpse props and living people's skin), it's hidden only inside the merged scenery of the areas where nothing normal uses it |
| **Teen Blank Art** | Loose files, built by `scripts/blankart/` and the player's own art | Replacements for the gory stat videos (Strength, Endurance, Luck) and the 5 blood/graphic perks' pictures: the Vault Boy thumbs-up, animated in the Pip-Boy and as a still on the perk chart |
| **Teen Undergarments** | White copies of an existing garment (model, material, texture), built by `scripts/undergarments/` | What an unclothed body looks like after looting or trading: plain white undergarments instead of painted-on underwear (adults, children, non-feral ghouls) |

### The pipeline

```
 1. SURVEY (read-only)     FO4Edit scripts count and list gore, clothing, smoking,
                           perks and dialogue                   -> TeenSurvey_*.csv
 2. EXPORT + SCAN          every line of game text is exported; the scanner flags
                           swearing, slurs, sexual and drug talk -> hits, mute plan,
                           subtitle edits
 3. REVIEW                 images (gore materials, posters, clothing, video and
                           perk-card frames) become numbered contact sheets; the
                           findings become the scripts' lists
 4. BUILD                  (steps 1-7 are run in order by scripts/build/teen_build.py)
                           FO4Edit scripts -> TeenPatch.esp
                           voicemute.py    -> Teen Voice Mutes
                           gore_blank.py   -> Teen Gore Blanks
                           build_undergarments.py -> Teen Undergarments
 5. CHECK (offline)        verify_build.py on a fresh export + survey: every change
                           landed; voicemute --check measures the silence; LOOT,
                           FO4Edit conflicts; baseline = original game unchanged
 6. REMAINING LIST         make_reports.py: what's still there, by type and place
                           (no spoilers), plus a confidence report with a verdict;
                           the player decides
 7. RECORD + PLAY          the audited state is recorded; Start-TeenFallout4.ps1
                           compares the PC with it before every session and
                           refuses to start the game on ANY difference
```

### Safety built in

- **Read-only on the game:** every script reads the game's files and archives and writes
  only to the patch, its own mod folders or this project. A hash manifest proves the
  original install is unchanged after every stage.
- **Nothing silent:** each script reports what it changed, and anything it couldn't
  match or decide on its own ("manual look").
- **Conservative defaults:** a gore material is never blanked if any normal model uses
  it too (it's hidden per area instead, only where the merged scenery proves only gore uses it);
  a gore container keeps its loot and just gets a harmless look; a placed object that a quest or script points at is never switched off; the
  voice-mute and gore tools write nothing without their safety checks.
- **Fail-closed launch:** the game starts only through `Start-TeenFallout4.ps1 -Launch`,
  after the checks pass and the player's written approval exists.
- **Progress is backed up:** the launcher copies (and verifies) the profile's saves before every
  session, and `Backup-TeenMods.ps1` copies the Teen Patch, the other Teen mods and the profile
  before each build session. The scripts only ever add to `TeenPatch.esp` (never recreate or
  wipe it), and the patch can be rebuilt from the scripts and lists in this repo.
- **Tests:** the Python tools have test suites (`test_*.py` in each tool's folder; 80 tests, passing). After every build, `scripts/verify/verify_build.py` checks each change independently (`docs/11-verification.md`). The FO4Edit and
  PowerShell scripts get tested on the first Windows run (`docs/10-pc-test-plan.md`).

### What it can't do

A word scan can't see meaning, so innuendo without keywords, or a dark scene told in
clean words, can slip through. Story themes are softened, not removed. That's why step 6
exists: the remaining list says what's left before anyone plays.

---

## About this repository

A separate, reversible, modded Fallout 4 setup that keeps the original game as
close to intact as possible while bringing mature content down toward what an
ESRB **Teen** rating usually allows. This is a target, **not** a certification.
The full brief is in [`docs/00-project-brief.md`](docs/00-project-brief.md).

Target platform: **Windows**, with the scripts also available for **Linux
(Steam/Proton)** ([`docs/platform-notes.md`](docs/platform-notes.md)).

## Ground rules (summary of the brief)

1. The original install and original saves are never modified. Every stage
   checks this against a hash manifest (`Baseline-Manifest.ps1` / `baseline_manifest.py`).
2. Nothing is downloaded until it has a review file in `reviews/`, and nothing
   is installed until that review is approved (`decisions/`).
3. Every installed file is recorded in `inventory/mods.csv`.
4. Stop and ask before anything destructive or irreversible.
5. No claim of "no mature content" without the testing in `docs/05-testing-report.md`
   to back it up.
6. **No-play rule (yours, 2026-11-28):** the game is not launched, tested or played
   until the offline audit shows the mature content is gone, and you then give the
   go-ahead. Every check before that works on files only. See `docs/workflow.md`.
7. **Spoiler-free reports (yours, 2026-11-28):** everything written for you (reports,
   checklists, summaries, chat replies) describes content by **type** (gore, strong
   language…), by **base game or DLC**, and by **kind of place** (a side quest, a
   companion, a hostile camp), with an item id. It never gives plot events, twists,
   endings, quest outcomes, character secrets, or what you'd find in a particular place.
   Names, locations and story details go only in `spoilers/`, which you never need to
   open. A report item points there by id if you ever want to look one up.

## Layout

| Path | What |
|---|---|
| `docs/00-project-brief.md` | The requirements, word for word |
| `docs/01-installation-report.md` | **Deliverable 1**: environment, what was done, per stage |
| `docs/02-mod-inventory.md` | **Deliverable 2**: readable inventory (source of truth: `inventory/mods.csv`) |
| `docs/03-compatibility-report.md` | **Deliverable 3**: dependencies, version needs, conflicts, LOOT/xEdit results |
| `docs/04-content-audit-checklist.md` | **Deliverable 4**: every content area × base game + each DLC |
| `docs/05-testing-report.md` | **Deliverable 5**: staged test results |
| `docs/06-backup-and-restore.md` | **Deliverable 6**: backups and rollback |
| `docs/07-candidate-mod-list.md` | Researched candidate mods + gaps (nothing approved yet) |
| `docs/08-release-plan.md` | Version 1 (base game + workshops), then the add-ons |
| `docs/09-pc-setup-guide.md` | New PC → ready Teen profile, step by step, game never started |
| `docs/13-build-day.md` | Build day in one command (`scripts/build/teen_build.py`) |
| `docs/12-pre-launch-reports.md` | The remaining list + confidence report read before the first launch (generated) |
| `docs/11-verification.md` | How each piece is proven to work (tests → PC checks → in game), with a log |
| `docs/10-pc-test-plan.md` | Every check on the PC, who runs it, rough times |
| `docs/content-standard.md` | What "Teen" means for this project |
| `docs/teen-patch-chem-names.md` | The alcohol and tobacco names |
| `docs/platform-notes.md` | Windows vs Linux: tools, paths, differences |
| `docs/workflow.md` | The stage gates, in order |
| `decisions/decision-log.md` | Every decision, dated |
| `inventory/mods.csv` | Machine-readable mod inventory (one row per mod) |
| `inventory/README.md` | Column meanings and allowed values |
| `reviews/_TEMPLATE.md` | Pre-download review, copied per mod |
| `tests/` | Stage checklists |
| `scripts/windows/` | PowerShell: inspect, baseline manifest, user-data backup, profile gore settings, **pre-launch check** (the only way to start the game) |
| `scripts/linux/` | Python 3 equivalents for Steam/Proton (and any Wine prefix) |
| `scripts/fo4edit/` | FO4Edit scripts that build the **Teen Patch** (renames, subtitles, hidden dialogue, perks, smoking) and read-only survey/export scripts |
| `scripts/textscan/` | Scans the exported game text and plans the voice mutes |
| `scripts/voicemute/` | Mutes the planned windows in voice files, as a separate mod |
| `scripts/gore/` | Makes gore materials invisible (reaches gore inside merged meshes), as a separate mod |
| `scripts/blankart/` | Blank videos and perk-card animations for anything failing the review |
| `scripts/undergarments/` | White undergarments for unclothed bodies, as a separate mod |
| `scripts/build/` | The build runner: every build step in order, stopping at the first problem |
| `scripts/report/` | Generates the remaining list and the confidence report |
| `scripts/verify/` | Checks independently that every change landed (fresh export + survey after the build) |
| `scripts/imagereview/` | Contact sheets (numbered thumbnails) for reviewing textures and video frames |
| `environment/`, `quarantine/`, `backups/` | Local outputs and downloads (contents not tracked) |

## First steps (on the gaming PC)

Clone or copy this repository to the PC. Keep it **outside** the game folder and outside
OneDrive/cloud-synced folders. Then:

**Windows** (PowerShell, no admin needed):
```powershell
cd <project>\scripts\windows
powershell -ExecutionPolicy Bypass -File .\Inspect-Fallout4.ps1
```

**Linux** (Python 3, which ships with nearly every distro, SteamOS included):
```bash
cd <project>/scripts/linux
python3 inspect_fallout4.py          # non-Steam: --game-path DIR --prefix WINEPREFIX
```

The report it writes to `environment/` covers requirement 1
(exact version, platform/store, DLC, OS). After that:
[`docs/workflow.md`](docs/workflow.md), Gate 1 (backup + baseline manifest).

All scripts **only read** from the game and user folders. They write only
inside this project (`environment/`, `backups/`).
