# 4. Content-audit checklist

Status: **template**. Levels for each area come from `content-standard.md`
(codes V1–T3). Nothing is ticked until it has evidence: a scan result, a test
location visited, or a playthrough note in `05-testing-report.md`.

> This checklist is spoiler-free (decision 3). Specific leads (named places,
> characters, quests) are in `spoilers/leads.md`; scan outputs are in
> `spoilers/scans/`. Findings are reported here by id and type only.

## 4.1 Method: three lanes, so nothing hides behind "one mod fixed it"

**Lane A: data scan (text and records).** Export from FO4Edit, with the full
profile loaded (base + all DLC + Creations + our mods), every record type that
carries player-visible text or mature content. Then scan the exports with word
lists for each category. Run it twice: on vanilla (to find everything) and on
the modded profile (to see what's still there).

| Record | What it holds | Areas |
|---|---|---|
| `INFO` (under `DIAL`) | Every dialogue line's subtitle (voiced or not) | Language, sexual, substances, themes, companions |
| `QUST` | Quest names, objectives, stage log entries | Optional quests, themes |
| `TERM` | Terminal menus and body text | Environmental storytelling |
| `NOTE` / `BOOK` | Holotapes, notes, magazines, books | Environmental storytelling |
| `MESG` / `LSCR` | Messages, pop-ups, loading-screen text | All |
| `ALCH` / `MGEF` / `SPEL` / `PERK` | Chems, alcohol, addiction effects, perks (Cannibal, Lover's Embrace, Party Boy/Girl…) | Substances, violence, sexual |
| `NPC_` / `WEAP` / `ARMO` / `MISC` / `CELL` | Names | Language |
| `IPDS` / `IPCT` / `TXST` / `BPTD` / `EXPL` / `CAMS` | Blood impacts, decals, dismemberment, explosions, kill cameras | Violence |
| `STAT` / `MSTT` / `SCOL` / `PKIN` / `FURN` / `IDLE` + their placed refs | Set dressing (gore, posters, skeleton set-ups), smoking/drinking idles | Visual, environment, substances |

**Lane B: asset scan (archives and loose files).** List the textures, meshes and
voice files in every `.ba2` (base, each DLC, each Creation) and in every mod.
Check that gore/poster/graffiti replacements also cover the **DLC's own archives**,
which ship their own copies.

**Lane C: in game. Only after Lanes A and B are clear and you approve the first
launch** (no-play rule; `workflow.md` Final gate B). Visit the test locations in `spoilers/audit-locations.md`
(console `coc` in the test profile only), play through each companion's
affinity scenes and each faction/DLC questline, and spot-check combat gore
with every damage type (ballistic, energy, explosive, melee, VATS criticals).

## 4.2 Coverage matrix

Each cell: `—` not checked · `S` scanned · `T` tested in game · `✓` meets the
standard · `✗` still present (see notes) · `F` flagged/accepted · `n/a`.

| Area | Base | Automatron | Wasteland WS | Far Harbor | Contraptions | Vault-Tec WS | Nuka-World | Creations |
|---|---|---|---|---|---|---|---|---|
| Language: subtitles/text | — | — | — | — | — | — | — | — |
| Language: voiced audio | — | — | — | — | — | — | — | — |
| Language: graffiti/signs | — | — | — | — | — | — | — | — |
| Graphic visuals: set dressing | — | — | — | — | — | — | — | — |
| Violence: blood/impacts | — | — | — | — | — | — | — | — |
| Violence: dismemberment/gibs | — | — | — | — | — | — | — | — |
| Violence: kill cams/criticals | — | — | — | — | — | — | — | — |
| Mature themes | — | — | — | — | — | — | — | — |
| Substances: items/names/icons | — | — | — | — | — | — | — | — |
| Substances: mechanics | — | — | — | — | — | — | — | — |
| Substances: idles/animations | — | — | — | — | — | — | — | — |
| Sexual: dialogue/romance | — | — | — | — | — | — | — | — |
| Sexual: images/posters/poses | — | — | — | — | — | — | — | — |
| Optional quests | — | — | — | — | — | — | — | — |
| Environmental storytelling | — | — | — | — | — | — | — | — |
| Companion dialogue | — | — | — | — | — | — | — | — |

## 4.3 Detailed checklist

### Language and dialogue (L1–L4)
- [ ] Vanilla subtitle scan done; hit count per word list recorded
- [ ] Modded subtitle scan done; remaining hits reviewed one by one
- [ ] Voiced lines with strong language listed (from the subtitle hits) and each group decided: keep audio / skip line / flag
- [ ] Generic NPC barks (every enemy and settler type): combat taunts and idle chatter
- [ ] Radio (every station): host lines and songs
- [ ] Names: NPCs, items, weapons, locations, settlement objects
- [ ] Terminals, holotapes, notes, magazines
- [ ] Loading-screen text, perk descriptions, perk animations (the Pip-Boy perk cards)
- [ ] Graffiti and sign textures (base + each DLC archive): image review (`Export-ReviewImages.ps1 -Match 'graffiti|sign|decal'`); any with Tier 1 words → material made invisible (`gore_blank.py`)
- [ ] Player dialogue options (the player's own voiced lines and sarcastic options)

### Graphic visual content (V5, S4, T3)
- [ ] Gore set dressing: body-part piles, meat bags, hung/impaled corpses, blood pools and trails (static and placed decals)
- [ ] Every kind of hostile camp and lair, in the base game and each DLC
- [ ] Skeleton set-ups that imply suicide, violence or sexual situations
- [ ] Posters, pin-ups, magazine covers, paintings
- [ ] Horror imagery in Vaults and experiments (decide per Vault)
- [ ] The Pip-Boy perk-card art and loading-screen models

### Cutscenes and videos
- [ ] Pre-rendered videos (`Data\Video\*.bk2`, base and DLC): frames exported (RAD Video Tools on the PC) and **reviewed as images** by Claude, one decision per video: keep / replace with a blank video (MO2 mod, reversible) / skip via the profile INI
- [ ] Scripted in-engine scenes with violence: listed from the quest/scene data, each one: softened by the gore settings / avoidable / flagged with a spoiler-free heads-up
- [ ] Pip-Boy perk-card animations and loading-screen art: reviewed as images
- [ ] Strength / Endurance / Luck stat videos replaced (decision 24); the 5 blood/graphic perk-chart pictures replaced (decision 23); failing Pip-Boy perk animations use the thumbs-up; every loading-screen model removed (decision 21); story videos and cutscenes judged by the player's chosen person (decision 22)
- Leads from the seven stat videos' narration (fallout.wiki transcripts, visuals still to check): Strength may end with a crushing gag (Game Informer); Endurance jokes about limb loss and eating people; Charisma has a drinking segment; Luck mentions a "bloody mess"; Perception jokes about stealing; Agility and Intelligence have cartoon fighting. No swearing in any of them

### Violence presentation (V1–V8)
- [ ] Blood: impact effects for every weapon type, screen blood, decals on surfaces and bodies
- [ ] Dismemberment and explosions of bodies: every damage type, criticals, explosives, melee, power-attacks
- [ ] Perk effects: Bloody Mess, Cannibal, Ghoulish/others with gory visuals
- [ ] VATS and critical kill cams (camera, slow motion)
- [ ] Scripted violence in quests and cut-scenes
- [ ] Executions and kills of non-hostile NPCs as quest choices
- [ ] Creature death effects (blood, gibs, glowing-ash/goo piles)

### Mature themes (T1–T3)
- [ ] Slavery (found by scan)
- [ ] Child endangerment and abuse (found by scan)
- [ ] Suicide references (terminals, notes, skeleton set-ups)
- [ ] Torture and sadism
- [ ] Organised crime and murder: mostly Teen-compatible, check for detail
- [ ] Story-critical choices with violent outcomes: expected Flag

### Substance-related references (D1–D4)
- [ ] Chem items: names, descriptions, icons, world models, use sound/screen effects
- [ ] Crafted chems at the Chemistry Station
- [ ] Addiction and withdrawal: mechanics, Pip-Boy status, doctor dialogue
- [ ] Alcohol: items, bar scenes, drunk effects, perks
- [ ] Tobacco: cigarette items, NPC smoking idles and furniture
- [ ] Chem dealers and vendors; chem-related quests
- [ ] Companion reactions to chem use (likes/dislikes)
- [ ] DLC substances (DLC chems and drinks)

### Sexual content (S1–S4)
- [ ] Companion romance: every romanceable companion's affinity scenes, flirt and "sleep together" options
- [ ] The romance perk and the "slept with" well-rested variant
- [ ] Charisma / persuasion flirt lines with non-companions
- [ ] Innuendo in NPC dialogue, terminals, holotapes (scan)
- [ ] Suggestive images, posters, mannequin poses, skeleton poses
- [ ] Unclothed bodies (decision 20): every skin (adult m/f, child, non-feral ghoul) points at the white-undergarment models; none left on the painted-on underwear
- [ ] DLC companions and their romance options

### Optional quests
- [ ] Export all `QUST` records; mark each: main / faction / companion / side / misc / radiant / DLC
- [ ] For each non-main quest: scan its dialogue, terminals and notes; note anything above the standard
- [ ] Decide per quest: keep / mod-changed / flag / avoid in play
- [ ] Settlement radiant quests

### Environmental storytelling
- [ ] Terminals (all `TERM`): scanned, hits reviewed
- [ ] Holotapes and notes (all `NOTE`/`BOOK`): scanned, hits reviewed
- [ ] Placed scenes (bodies arranged to tell a story): from test locations and the playthrough
- [ ] Vault-specific stories (every Vault, base game and DLC)

### Companion dialogue
One line per companion (by id; who each id is: `spoilers/companions.md`), all
affinity levels, their personal quest, romance, reactions (likes/dislikes), idle
chatter and combat lines.

| Companion | From | Affinity scenes | Personal quest | Romance | Reactions | Idle/combat | Status |
|---|---|---|---|---|---|---|---|
| C01–C13 | Base | | | | | | |
| C14–C16 | DLC | | | | | | |
| C17+ (if any) | Creations | | | | | | |

### DLC and Creations
- [ ] Each DLC's archives included in every texture/mesh replacement check (Lane B)
- [ ] Each DLC's records included in every data scan (Lane A)
- [ ] The 9 free Creation Club items that come with every copy (GOTY, decision 6) listed at Gate 0 and audited like DLC. Anything bought later through the in-game Creations menu stays **out** of the Teen profile until audited
- [ ] Mods that say "base game only" are noted in the gap list (`03-compatibility-report.md` §3.7)

## 4.4 What is NOT covered (honest list)

Generated: the remaining list (`docs/12-pre-launch-reports.md`): everything still above
the standard, by type and kind of place, with the details behind an id in `spoilers/`.
