# Content standard — what "Teen" means here

**Status: decided** (decisions 4, 8-10, 14-16, 18-20, 23-25). The goal: "a comfortable T most parents would accept". Tier 1 / Tier 2: see below (record it in `decisions/decision-log.md`).

ESRB Teen generally allows violence, some blood, crude humour, minimal
suggestive themes, simulated gambling and/or infrequent strong language.
Fallout 4 is rated **Mature 17+**; the ESRB lists **Blood and Gore, Intense Violence,
Strong Language and Use of Drugs** (esrb.org/ratings/39880, checked 2026-11-29; no sexual-content
or nudity descriptor). This project goes further than the rating on romance and suggestive
content by choice. So the job is to **reduce** these, not to remove
all combat. Each line below needs a level:

- **Keep**: leave as is
- **Reduce**: tone down (less frequent, less graphic, less explicit)
- **Remove**: take out where technically possible
- **Flag**: can't be changed reliably; document it and accept or avoid it

| # | Area | Level | Notes |
|---|---|---|---|
| V1 | Combat itself (shooting humans, robots, creatures) | Keep | It's the core of the game |
| V2 | Blood (hit spray, decals, screen splatter) | **Remove** (decision 4) | |
| V3 | Dismemberment, exploding bodies, gibs, "Bloody Mess" | **Remove** | Gore setting; Bloody Mess keeps its bonus (decision 15) and shows the thumbs-up (25) |
| V4 | Kill-cams / slow-motion death close-ups (VATS, criticals) | **Remove** (decision 14: M018) | Slow motion itself stays |
| V5 | Gore set dressing (body parts, meat bags, hung corpses, head piles) | Remove | Placed everywhere, base game and every DLC |
| V6 | Cannibalism (Cannibal perk, related content) | **Remove** | Perk stripped and locked as "Impossible Antics" (16), thumbs-up picture (25) |
| V7 | Torture / sadism | Remove | |
| V8 | Execution of non-hostile NPCs by player choice | Flag | Quest-critical in places |
| L1 | Strong profanity in subtitles / text | Remove | Changeable in plugins |
| L1m | Mild language (damn, hell, crap) | **Remove** (decision 19) | Muted and `--` like strong language |
| L2 | Strong profanity in **voiced audio** | **Mute** the estimated window around each word (decision 10) | Every DLC included |
| L3 | Slurs | Remove | |
| L4 | Graffiti and sign textures | **Remove** words above the line (decision 18, Tier 1) | Image review; such materials made invisible with `scripts/gore/gore_blank.py` (same tool, any material) |
| S1 | Romance with companions | **Remove** (hidden) | Flirt/romance options hidden; Lover's Embrace unreachable |
| S2 | Sexual dialogue / innuendo (incl. Charisma flirt checks) | **Remove** where found (Tier 1); mild innuendo without keywords is Tier 2 (decision 18) | Scanner + reading pass |
| S3 | Implied sexual encounters (fade-to-black, "Lover's Embrace") | Remove | |
| S4 | Suggestive posters, pin-ups, magazine covers, skeleton set-ups | **Remove** (Tier 1) | Image review; poster mods or material blanking |
| S5 | Revealing or skimpy outfits | **Replace** (decision 4) | Swap for modest clothing |
| S6 | Unclothed bodies (after looting/trading) | **Replace** the painted-on underwear with white undergarments (decision 20) | Humans m/f, children, non-feral ghouls if needed |
| D1 | Chems: names, icons, use animations/sounds | **Keep** (decision 8) | Fictional names, judged harmless |
| D2 | Chem addiction and withdrawal | **Keep** (decision 8) | Shows the downside of drug use |
| D3 | Alcohol and tobacco (items, NPC smoking idles) | **Rename** with your names (decision 9); smoking idles **off** where possible | `docs/teen-patch-chem-names.md` |
| D5 | Drunk effects and alcohol addiction | **Keep** (decision 9) | Discourages drinking |
| D4 | Drug-use dialogue and quest content | **Remove where possible** (decision 8) | Story-critical parts get flagged |
| T1 | Slavery, child endangerment, suicide references, abuse back-stories | Reduce / Flag | Some are required by the story; removing them breaks quests |
| T2 | Terminal and holotape text with mature material | **Remove** Tier 1 words (text edits); themes Tier 2 | `TeenPatch_TextEdits.pas` |
| T3 | Horror / disturbing imagery | Keep / Reduce | Teen allows some |

## Two tiers (decision 18)

**Tier 1: must be gone.** Checked with the scanner + targeted reading + image review.
Anything left in Tier 1 blocks the first launch until it's fixed or you accept it by name.
- Slurs; swearing, strong and mild (voice and text, decision 19)
- Sexual or strongly suggestive content: dialogue, romance/flirting, images, outfits that reveal
- Graphic gore: dismemberment, body parts, gore props, torture, cannibalism, kill cameras
- Graphic videos and perk/stat animations

**Tier 2: reduced, a few leftovers OK.**
- Mild innuendo with no keywords (mild language itself is removed: decision 19)
- Small blood stains, minor props, a stray poster that isn't suggestive
- Dark themes and tone (softened, never removed)

## Principles

1. **Quest-critical content is flagged, not ripped out**, unless a mod handles it
   cleanly and the review shows it doesn't break progression.
2. **Prefer renaming/re-texturing over deleting records.** Deleting placed
   references or base records is a common cause of crashes and broken quests.
3. **Voiced lines**: options are (a) keep the audio and soften the subtitle (they
   don't match), (b) a mod that skips or replaces the line, (c) flag it. Decided
   per line group, not globally.
4. **Coverage is proven, not assumed.** One gore mod doesn't cover placed gore;
   one texture swap doesn't cover the same thing in a DLC's own archives.
