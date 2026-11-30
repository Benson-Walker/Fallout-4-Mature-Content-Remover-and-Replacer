# Decision log

Every approval, rejection and choice you make, newest at the bottom. Destructive
or irreversible steps are only taken after a line here.

| # | Date | Gate / item | Decision | By | Notes |
|---|---|---|---|---|---|
| 1 | 2026-11-28 | Project set-up | Primary platform Windows; keep Linux open | User | |
| 2 | 2026-11-28 | Testing | **No-play rule:** never launch, test or play the game until mature content is stripped out completely. All stage checks are offline (files only). First launch only after Final gate A, with explicit approval | User | Replaces the in-game stage tests |
| 3 | 2026-11-28 | Reporting | **Spoiler-free reports:** everything written for the user describes content by type, base game/DLC and kind of place, with an id; no story details. Names, locations, scan outputs and detailed notes go only in `spoilers/` | User | Applies to chat replies too |
| 4 | 2026-11-28 | Content | The original mod list is withdrawn (the mods didn't exist). New targets: remove gore, gore props, blood, dismemberment; replace revealing outfits; remove profanity, adult and sexual themes in dialogue; rename chems; remove addiction and drunk mechanics if possible. Goal: a T most parents would accept | User | Candidate list: `docs/07-candidate-mod-list.md` |
| 5 | 2026-11-28 | Platform | Windows, on a new PC (i5 9th gen, 16 GB, 240 GB SSD, integrated graphics, cheap GPU planned). Game not bought or installed yet; Gate 0 waits for it | User | Linux kept in the scripts, no longer the target |
| 6 | 2026-11-28 | Edition | Fallout 4 **Game of the Year Edition** (Steam): base game + 6 add-ons, no 150+ item Creations bundle | User | Audit covers base, 6 DLC and the 9 free Creation Club items only. Current build is 1.11.x, which suits the current Unofficial Patch (M001) |
| 7 | 2026-11-28 | Isolation | **Mod the Steam install in place** with MO2's virtual file system. No Stock Game copy. The rule is "preserve the original as much as possible, and keep everything reversible", not "never touch it" | User | Fits the 240 GB SSD. Reversal steps: `06-backup-and-restore.md` §6.4 |
| 8 | 2026-11-29 | Substances | **Keep** chem names and chem addiction ("it discourages drug use"). **Remove** drug-use dialogue and quest content where possible. **Rename** alcohol and tobacco products. Drunk effects and alcohol addiction come off, since the drinks become soft drinks | User | Replaces the chem part of decision 4 |
| 9 | 2026-11-29 | Alcohol / tobacco | **Keep** drunk effects and alcohol addiction ("it discourages drinking"). Rename alcohol and tobacco to the user's own names (`docs/teen-patch-chem-names.md`). Switch off characters smoking where possible | User | Replaces the drunk-effects part of decisions 4 and 8 |
| 10 | 2026-11-29 | Voice swearing | No precise bleeping: estimate where the word falls in the line (from its position in the subtitle), then **mute a window around it** with a safety margin. A line that's mostly swearing is muted whole | User | Makes voice swearing fixable for every DLC |
| 11 | 2026-11-29 | First play | The user will play once an extensive offline audit is done **and** Claude is confident it worked. The user does not want to be exposed to M content or distressed. Claude can't promise certainty, so it reports confidence with evidence per area, and the remaining list comes before any launch | User | Amends decision 2 |
| 12 | 2026-11-29 | Videos | Videos and cutscenes are fine **unless** they contain gore, suggestive content or other above-T material. Each is reviewed from exported frames; failing ones are blanked or skipped, reversibly | User | |
| 13 | 2026-11-29 | Release plan | **v1** = base game + Wasteland, Contraptions and Vault-Tec Workshops (+ the free Creation Club items that don't need the off add-ons). Automatron + Far Harbor in v2, Nuka-World in v3. **Unofficial Patch left out of v1.** **Mild language kept** (damn, hell, crap: not muted) | User | `docs/08-release-plan.md` |
| 14 | 2026-11-29 | Mods + perks | **Approved:** M003 No Wounds on Player Body, M008 Language Filter (Medium if offered), M018 1st Person No Cinematics or Slowmo VATS (slow motion kept), M002 NO BLOOD (with its conditions). **Rejected:** M006 AnnoyingObjects. Each approved mod still gets its file check at download (Gate 4) before install. Cannibal perk renamed **"Impossible Antics"**, description **"How'd you even get this? YOU CANT!"** (exact spelling) | User | Bloody Mess description pending |
| 15 | 2026-11-29 | Perks | **Bloody Mess keeps its original name and description** ("it doesn't hurt nobody"); no perk-file line needed. With gore off nobody visibly explodes; its damage bonus stays | User | |
| 16 | 2026-11-29 | Perks | **Impossible Antics** (Cannibal) is also **locked**: level requirement raised to the field's maximum plus a never-true condition, so it can't be picked | User | `strip-lock` in `teen-patch-perks.txt` |
| 17 | 2026-11-29 | Launching | Every play session starts **only** through `Start-TeenFallout4.ps1 -Launch`, which fails closed: it compares the PC with the recorded audited state and the key safety settings, and refuses to start on ANY difference. It also needs `decisions/first-launch-approved.txt` (written by the player after Final gate B). Fallout 4 is hidden in the Steam library. Claude never uses `-Launch` | User | "I don't want to run into ANYTHING" |
| 18 | 2026-11-29 | Tolerance | Some leftovers are OK **as long as nothing is super suggestive, gory or offensive**. Content splits into two tiers (`content-standard.md`): **Tier 1 must be gone**, checked with targeted reading and image review; **Tier 2 is reduced**, and a few leftovers are acceptable. No full "maximum" pass; merged-mesh rebuilds only where the survey shows Tier 1 gore left | User | Replaces the "maximum" proposal |
| 19 | 2026-11-29 | Mild language | **Mild language goes too** (damn, hell, crap, piss…): muted in voice, `--` in subtitles, Language Filter on **High**. Reverses the mild part of decision 13. Costs almost no time: the scanner already finds it | User | |
| 20 | 2026-11-29 | Unclothed bodies | **Looting clothes stays allowed.** What an unclothed body looks like (the game's "skin", e.g. `SkinNaked`) is changed from the painted-on underwear to **plain white undergarments**, based on an existing garment recoloured white (its own material copy, so the real item keeps its look). Shown only when nothing covers the body slot, instantly, no script. Covers adult humans (male and female models), children (precaution: they can't be killed or stripped in normal play) and non-feral ghouls if their skin needs it. Feral ghouls are left alone. Base garment chosen after the image review (Undershirt & jeans or the Athletic outfit suggested) | User | Replaces the "non-playable outfits" idea |

## Decisions 21-22 (2026-11-30)

| # | Date | Gate / item | Decision | By | Notes |
|---|---|---|---|---|---|
| 21 | 2026-11-30 | Loading screens / perk cards | **Remove the 3D model from every loading screen** (tips and background stay). **Failing perk-card animations are replaced by the Vault Boy thumbs-up** (the game's default clip) | User | `teen-patch-loadscreens.txt` = all |
| 22 | 2026-11-30 | Intro, endings, cutscenes | **Kept: essential to the story.** Not blanked by default. The player may have someone else watch them and judge their maturity; only that person's verdict can fail one. Stat videos and perk-chart thumbnails: **on hold** until the player has seen what's in them | User | Replaces the "blank failing videos" default for story videos |

| 23 | 2026-11-30 | Perk pictures | The **blood and graphic** perk pictures go: **Cannibal (Impossible Antics), Bloody Mess, Better Criticals, Critical Banker, Penetrator**. On the perk chart, the player's own replacement art (edited into `LevelUpMenu.swf` with JPEXS); their Pip-Boy animations use the Vault Boy thumbs-up (decision 21) unless the player's art is used there too. Mister Sandman, Lady Killer, Ghoulish and the rest stay | User | `scripts/blankart/perk-art-to-replace.txt` |
| 24 | 2026-11-30 | Stat videos | Only the gory ones go: **Strength, Endurance, Luck** get replaced (the player may make replacement videos; until then a 1-second black clip). The other four stay, so the "never play at startup" setting is **not** used. Each stat already has an in-game text description | User | Reverses that part of 21/22 |

| 25 | 2026-11-30 | Perk pictures | No player art: the 5 blood/graphic perks show the **Vault Boy thumbs-up** everywhere: animated in the Pip-Boy (the game's `PerkClip_Default.swf`), and on the perk chart (still images, so a still of the same thumbs-up, taken from the game's own art, replaces each picture in `LevelUpMenu.swf` with JPEXS) | User | Replaces the art part of decision 23 |

## Open decisions

- [ ] Base garment for the white undergarments (after the image review)
- [ ] (Optional) the player's own videos for Strength / Endurance / Luck; 1-second black clips until then


- [ ] Content standard levels (`docs/content-standard.md`)
- [ ] Mod manager
- [ ] Update handling
- [ ] Console use allowed in the test profile (for audit-location visits)
