# 8. Release plan: version 1, then the add-ons

Status: **agreed (decision 13, 2026-11-29).**
Spoiler-free. Rules that apply to every version: no-play rule as amended by decision 11
(play only after an extensive offline audit, with Claude's confidence report and the
remaining list), spoiler-free reports, approval before anything destructive.

## The idea

Fallout 4's base game alone is a very long game. **Version 1 is the base game cleaned,
with the add-ons that hold the most remaining work switched off.** Each later version
adds add-ons back only after **their** offline audit is done. Add-ons are designed to
be added to an existing save, so a version 1 playthrough carries on into version 2.
(Removing an add-on from a save is what causes trouble, so we only ever add.)

| Version | Add-ons on | Why |
|---|---|---|
| **v1** | Base game + Wasteland Workshop + Contraptions Workshop + Vault-Tec Workshop + the 9 free Creation Club items (if they don't need the off add-ons) | The workshop add-ons are mostly building pieces; one has a short quest line, audited in v1 |
| **v2** | + Automatron + Far Harbor | Swearing in both is handled by the muting pipeline; their gore and themes get their own audit |
| **v3** | + Nuka-World | The single biggest share of the hardest content (an existing cleanup mod helps) |
| Later, optional | "Maximum" items | Rebuilding merged meshes for the last gore, a full read of all dialogue |

## Version 1: what's in it

**Set-up (Gates 0-2):** inspection, backups and baseline, MO2 profile, remote tunnel.

**Settings and existing mods** (each still needs its review and your OK):

| What | How |
|---|---|
| Combat gore, blood, blood on screen | `Set-TeenProfileGore.ps1` (profile INI) + NO BLOOD (M002) + No Wounds on Player Body (M003) |
| Kill cameras | 1st Person No Cinematics or Slowmo VATS (M018), slow motion kept; VATS Tweaks (M007) as fallback |
| Gore props (two common ones) | Remove Meat Bag… (M004): on hold, compared with our gore script after the survey |
| Suggestive posters / magazines, and graffiti or signs with swear words | Image review first; then 2287 (M012) / Alternative Magazine Covers (M013), or the material made invisible with `gore_blank.py` (it works on any material) |
| Base-game swearing (voice + text) | Fallout 4 Language Filter (M008), **High** level (decision 19) |

**Teen Patch, version 1 parts** (our scripts, built for the v1 load order):

| Part | Status |
|---|---|
| Alcohol and tobacco names (decision 9) | Scripts written |
| Characters smoking: off where possible | Draft written (list filled from the survey) |
| Cannibal and Lover's Embrace perks: out of reach | Draft written (Cannibal stripped; Lover's Embrace unreachable once romance is hidden; your names/descriptions) |
| Flirt and romance options: hidden | Draft written ("flirt" prompts + romance entries from the survey) |
| Unclothed bodies: white undergarments instead of painted-on underwear (decision 20) | Built: `scripts/undergarments/` (8 tests passing) + `TeenPatch_Undergarments.pas` (draft); the survey lists the skins. Garment chosen after the image review |
| Revealing outfits: swapped for modest vanilla clothes | Built: `TeenPatch_Outfits.pas` (draft) + image review tools. Swaps chosen from the review |
| Gore decorations: art swap + switch off copies outside merged meshes + per-area hiding of shared-material gore in merged scenery (`precombine_blank.py`, 5 tests) | Built: `TeenPatch_Gore.pas` (draft) + `scripts/gore/gore_blank.py` (10 tests passing). Lists filled from the survey + image review. Tier 1 leftovers → targeted mesh rebuild |
| Voice swearing the Language Filter misses, plus sexual lines, slurs and blasphemy: muted | Scanner, export and audio steps built and tested on synthetic files (`scripts/voicemute/`). First real run on the PC |
| Subtitles matching the mutes | Built (`TeenPatch_Subtitles.pas` + scanner output) |
| Swearing in terminals, notes, books, messages, names, prompts | Built (`TeenPatch_TextEdits.pas` + the scanner's `text_edits.tsv`). Gap found while building the checker |
| Independent check of every change | Built: `scripts/verify/verify_build.py` + `voicemute.py --check` (`docs/11-verification.md`) |
| Videos and perk-card art | Decided: Strength / Endurance / Luck stat videos replaced (decision 24); 5 blood/graphic perks show the Vault Boy thumbs-up, animated in the Pip-Boy and still on the chart (decisions 23, 25); failing Pip-Boy perk animations → thumbs-up. Story videos and cutscenes kept, judged by a person the player chooses (decision 22). Tools: `scripts/blankart/` (6 tests) |
| Loading screens: 3D models removed (listed ones, or all) | Built: `TeenPatch_LoadScreens.pas` (draft). Your call: all, or only those failing the review |

**Starting the game:** only through `Start-TeenFallout4.ps1 -Launch` (decision 17).

**Offline audit for v1:** Lanes A and B of `04-content-audit-checklist.md` over the v1
load order. Then the remaining list and the confidence report, your decision, and only
then the first launch, optionally with someone you trust playing the first stretch.

**Rough time once the PC is here and connected: 3-5 weeks.** It's longer than the
"2-3 weeks" first guessed, because v1 now includes outfits, the gore art swap and voice
muting. The survey will firm this up.

## How add-ons are switched off: by not installing them

Fallout 4 **always loads an official add-on whose files are present**, whatever the
load-order list says, so they can't be switched off in MO2. For v1, Steam simply doesn't
install Automatron, Far Harbor and Nuka-World (Properties → DLC, unticked). For v2/v3
they get ticked, Steam downloads them, and a new baseline is taken. If Steam doesn't
offer the checkboxes, the fallback is renaming their `.esm` files, which changes the
original install, so it needs your OK first.

## The catch: mods that need every add-on

A plugin that lists an add-on as a master won't load when that add-on is off.
- **The current Unofficial Patch (M001) requires all the add-ons**, so it's **not in v1**.
  Nothing on the v1 list needs it (only Start Me Up Redux does, and that's deferred).
  The game runs without it; it's a bug-fix collection, not a requirement. It can join in v3.
- Each mod's review checks its masters against the version's load order.
- **The Teen Patch is built separately for each version's load order**, so v1's patch
  doesn't depend on add-ons that are off.
- The 9 free Creation Club items: Gate 0 checks whether any needs an add-on that's off.

## Decided (decision 13)

- v1 add-ons as in the table (Far Harbor waits for v2).
- Mild language: **removed** after all (decision 19).
- The Unofficial Patch is **out of v1**.
