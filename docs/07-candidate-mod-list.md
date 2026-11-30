# 7. Candidate mod list (research, 2026-11-28)

Status: **candidates only, nothing approved or downloaded.** Each one still needs its
full review (`reviews/M0xx.md`) at Gate 3. Spoiler-free. Two names are kept in
`spoilers/candidates.md`.

**How they were checked:** every mod below was confirmed to have a live Nexus
Mods page with that title and mod ID (search index). Nexus blocks direct page reads
from the project's server (HTTP 403), so versions, requirements and known issues
come from search snippets and still have to be confirmed from the page itself at review.

## Settings, no download needed

| Setting | Where | Covers | Doesn't cover |
|---|---|---|---|
| `[General] bDisableAllGore=1` | The **Teen profile's** `Fallout4.ini` (never the original) | Dismemberment, combat blood; reportedly also ash/goo death piles | Gore placed in the world as decoration |
| `[ScreenSplatter] bBloodSplatterEnabled=0` | same | Blood on the screen when hurt | — |

The mod "No Gore and Blood" (22423) is just these two lines, so it doesn't need downloading.

## Candidates

| Id | Mod | Covers | Base / DLC | Risks and notes |
|---|---|---|---|---|
| M001 | [Unofficial Fallout 4 Patch](https://www.nexusmods.com/fallout4/mods/4598) | Bug fixes; required by M011 | All | Current version reportedly needs game 1.11.221 or newer, and no older versions are offered. Whether we can use it depends on your game version |
| M002 | [NO BLOOD](https://www.nexusmods.com/fallout4/mods/2749) | Combat blood → sparks/smoke | ? | Belt-and-braces with the INI. Author says a little blood still shows |
| M003 | [No Wounds on Player Body](https://www.nexusmods.com/fallout4/mods/67236) | Wound marks on your character | Base | Tiny texture mod |
| M004 | [Remove Meat Bag and Executed Raider's Body](https://www.nexusmods.com/fallout4/mods/21303) | Two of the commonest gore props | Base | From 2017. Reports of leftover floating props. Gore built into other models stays |
| M005 | [Nuka-World Raider Clutter Cleanup](https://www.nexusmods.com/fallout4/mods/61531) | Gore decorations | Nuka-World only | Done properly (regenerated precombines) |
| M006 | [AnnoyingObjects](https://www.nexusmods.com/fallout4/mods/26762) | Unremovable settlement stains | Base + DLC | Mud and puddles more than blood. Optional |
| M007 | [VATS Tweaks](https://www.nexusmods.com/fallout4/mods/1064) | Slow-motion kill and critical cameras off | Base | Pick the right plugin variant |
| M008 | [Fallout 4 Language Filter](https://www.nexusmods.com/fallout4/mods/54) | Swearing: **voice audio and text**, by cutting lines together | Base (full); Far Harbor (light only) | **No Automatron or Nuka-World coverage.** Doesn't add bleeps or new lines. Needs archive invalidation. Clashes with M011's voice edits |
| M009 | [No Drunk Player Comments](https://www.nexusmods.com/fallout4/mods/10308) | Your character's drunk lines | Base | |
| M010 | [Monogamy - Break the Romance Loop](https://www.nexusmods.com/fallout4/mods/39765) | Lets you shut romance down for good with a friendly answer | Base | Doesn't remove romance. Author says largely untested |
| M011 | [Start Me Up Redux](https://www.nexusmods.com/fallout4/mods/56984) | Alternate start: skips the opening sequence | Base | Needs M001. Changes many quests; mixed stability reports. **Decide later** |
| M012 | [2287 - Billboards and Posters](https://www.nexusmods.com/fallout4/mods/28267) | Replaces most posters; can hide generic ones | Base | Need to check it covers the suggestive ones |
| M013 | [Alternative Magazine Covers and more](https://www.nexusmods.com/fallout4/mods/20374) | Replaces some magazine art | Base | Pin-up coverage unclear |
| M014 | (name in `spoilers/candidates.md`) | Removes the Cannibal perk from the chart | Base | Recent |
| M015 | [Practical Health Mechanics](https://www.nexusmods.com/fallout4/mods/94421) | Lower addiction odds, chems **and** alcohol | Base | Lowers, doesn't remove. Changes other health rules too. Only if we don't build our own (below) |

**Not usable:** *Super Mutant and Raider Gore Remover* (69868) was exactly what's
needed for gore decorations, but its author hid it in November 2023, and
unofficial copies break the "no unverified downloads" rule.

## What no mod covers (searched for, nothing found)

| Need | Status |
|---|---|
| Family-friendly chem names | Every rename mod found goes the other way (real drug names) |
| Removing addiction completely | Mods only lower or decay it |
| Removing drunk effects | Only a beer-only tweak exists |
| Removing flirt options and romance | Only "stop asking" mods |
| The romance perk | Nothing |
| Covering revealing outfits | No modesty mod; outfit mods add skin more often than not |
| Gore decorations in the base game (beyond M004), Far Harbor, Automatron | Only single-location cleanups (`spoilers/candidates.md`) |
| Swearing in Automatron and Nuka-World | Nothing |

## Recommendation: a custom "Teen Patch" for the gaps

Most of the gaps are plain record edits that need **no new art and no new voice**.
I can write them as FO4Edit scripts; you run them on your PC, offline, and the result
is one plugin listed in the inventory like any other mod:

| Part | How | Difficulty |
|---|---|---|
| Rename chems (and alcohol, if wanted) | Change item names | Easy |
| Addiction off | Addiction chance to 0 on every chem and drink | Easy |
| Drunk effects off | Strip the effects from alcohol | Easy–medium |
| Romance perk and Cannibal off | Remove from the perk chart / make unreachable | Medium |
| Flirt options and romance hidden | Impossible conditions on those dialogue options (a known Creation Kit method) | Medium; needs care not to break scenes |
| Revealing outfits | Swap the outfits characters wear for modest vanilla clothes. Edits only, no new models | Medium |
| Subtitle swearing in Automatron / Nuka-World | Edit the text. **The audio would still have the words** | Medium |
| Gore decorations | Disable placed objects. Breaks "precombined" meshes, which costs performance unless they're rebuilt per area. That's why the good mods do one area at a time | **Hard**: the biggest job |

A rough estimate of where this leaves things, before any review: **combat gore and blood,
kill cams, chem names, addiction, drunk effects and the romance/cannibal perks look fully
solvable.** Gore decorations, flirting/romance and outfits look solvable with work.
Swearing in **voice audio** for two DLCs stays a known gap (subtitles only).

## Reviews (2026-11-29): version 1 candidates

| Id | Mod | Recommendation |
|---|---|---|
| M002 | NO BLOOD | Approve with conditions (check its files and masters at download) |
| M003 | No Wounds on Player Body | Approve |
| M004 | Remove Meat Bag… | On hold: compare with our gore script after the survey |
| M006 | AnnoyingObjects | Reject for v1: removes dirt, not mature content |
| M007 | VATS Tweaks | Fallback only |
| M008 | Fallout 4 Language Filter | Approved: **High** level (decision 19: mild language goes too) |
| M012 | 2287 - Billboards and Posters | On hold until the image review |
| M013 | Alternative Magazine Covers | On hold until the image review |
| M018 | 1st Person No Cinematics or Slowmo VATS | **New.** Approve, the version that keeps slow motion. Replaces M007 |

Full reviews: `reviews/M0xx.md`.
