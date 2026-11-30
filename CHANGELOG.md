# Changelog

Nothing here has been run in the game yet: the tools are written and the Python ones tested
(80 tests); the first real runs happen on a Windows PC. See the README's "Current status".

## Unreleased: version 1 tooling (2026-11-28 to 2026-11-30)

Version 1 covers the base game + the Wasteland, Contraptions and Vault-Tec Workshop add-ons.

### Setup and safety
- Read-only inspection, backups and a hash baseline of the original game (Windows + Linux).
- Pre-launch check: the only way to start the game; refuses on any difference from the audited
  state; backs up saves before every session.
- One-command build runner (`scripts/build/teen_build.py`) that stops at the first problem.

### Content
- Gore and blood: profile settings; kill cameras off (external mod); gore props switched off;
  gore materials made invisible (reaches merged scenery); gore that shares its material with
  normal things hidden per area inside merged scenery, only where nothing normal uses it;
  gore containers keep their loot with a harmless look; loading-screen 3D models removed.
- Language: strong and mild swearing, slurs, blasphemy and sexual words found in every text
  field and replaced by `--`; voice lines muted in a window around each word.
- Sexual content: flirt and romance options hidden; revealing clothing swapped for modest
  clothing; unclothed bodies show plain white undergarments.
- Perks: Cannibal stripped, locked and renamed "Impossible Antics"; the five blood/graphic perk
  pictures show the Vault Boy thumbs-up.
- Alcohol and tobacco renamed (chems, addiction and drunk effects kept by design); smoking
  animations off where possible.
- Stat videos Strength, Endurance and Luck replaced; story videos and cutscenes kept.

### Checking
- Independent build checker, voice-silence measurement, and the two pre-launch documents
  (remaining list + confidence report with a verdict).

### Fixed while building
- Swearing in terminals, notes, names and prompts was flagged but never fixed (now text edits).
- The voice-mute plan now comes from the text *before* the patch (muted lines still need audio).
- Mutes closer than 0.15 s are joined; no write without the shared-material check.
