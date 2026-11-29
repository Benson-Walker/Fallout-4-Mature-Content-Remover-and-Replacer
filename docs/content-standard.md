# Content standard — what "Teen" means here

**Status: DRAFT, needs your sign-off.** Decision 4 set V2, S5, D1, D2 and D5; the goal is "a comfortable T most parents would accept" (record it in `decisions/decision-log.md`).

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

| # | Area | Proposed level | Notes / your call |
|---|---|---|---|
| V1 | Combat itself (shooting humans, robots, creatures) | Keep | It's the core of the game |
| V2 | Blood (hit spray, decals, screen splatter) | **Remove** (decision 4) | |
| V3 | Dismemberment, exploding bodies, gibs, "Bloody Mess" | Remove | |
| V4 | Kill-cams / slow-motion death close-ups (VATS, criticals) | Reduce | Gameplay setting vs mod |
| V5 | Gore set dressing (body parts, meat bags, hung corpses, head piles) | Remove | Placed everywhere, base game and every DLC |
| V6 | Cannibalism (Cannibal perk, related content) | Remove | |
| V7 | Torture / sadism | Remove | |
| V8 | Execution of non-hostile NPCs by player choice | Flag | Quest-critical in places |
| L1 | Strong profanity in subtitles / text | Remove | Changeable in plugins |
| L1m | Mild language (damn, hell, crap) | **Remove** (decision 19) | Muted and `--` like strong language |
| L2 | Strong profanity in **voiced audio** | **Mute** the estimated window around each word (decision 10) | Every DLC included |
| L3 | Slurs | Remove | |
| L4 | Graffiti and sign textures | Reduce | Textures |
| S1 | Romance with companions | Reduce | Affinity ending without "sleep together" lines? |
| S2 | Sexual dialogue / innuendo (incl. Charisma flirt checks) | Reduce | |
| S3 | Implied sexual encounters (fade-to-black, "Lover's Embrace") | Remove | |
| S4 | Suggestive posters, pin-ups, magazine covers, skeleton set-ups | Reduce | Textures + placed refs |
| S5 | Revealing or skimpy outfits | **Replace** (decision 4) | Swap for modest clothing |
| S6 | Unclothed bodies (after looting/trading) | **Replace** the painted-on underwear with white undergarments (decision 20) | Humans m/f, children, non-feral ghouls if needed |
| D1 | Chems: names, icons, use animations/sounds | **Keep** (decision 8) | Fictional names, judged harmless |
| D2 | Chem addiction and withdrawal | **Keep** (decision 8) | Shows the downside of drug use |
| D3 | Alcohol and tobacco (items, NPC smoking idles) | **Rename** with your names (decision 9); smoking idles **off** where possible | `docs/teen-patch-chem-names.md` |
| D5 | Drunk effects and alcohol addiction | **Keep** (decision 9) | Discourages drinking |
| D4 | Drug-use dialogue and quest content | **Remove where possible** (decision 8) | Story-critical parts get flagged |
| T1 | Slavery, child endangerment, suicide references, abuse back-stories | Reduce / Flag | Some are required by the story; removing them breaks quests |
| T2 | Terminal and holotape text with mature material | Reduce | Text, so it can be scanned |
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
