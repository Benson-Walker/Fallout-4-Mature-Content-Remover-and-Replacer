# Videos, perk cards and loading screens that fail the review (decision 12)

Videos and art are fine **unless** they show gore, suggestive content or other above-T
material (decision 12). The review uses frames as contact sheets (`scripts/imagereview/`).
Every fix is a loose file in a new MO2 mod, **Teen Blank Art**, or a record edit in the
Teen Patch. The originals are untouched.

| What | Fix | Tool |
|---|---|---|
| The gory stat videos: **Strength, Endurance, Luck** (decision 24). They only play at startup, sometimes, instead of the logo. The other four stay | A 1-second black clip with the same name until the player's own video replaces it (`stat-videos-to-replace.txt`) | `blank_art.py video-frames --seconds 1`, then RAD Video Tools |
| Any other failing video (e.g. intro, endings) | A **black video of the same length, rate and size** with the original's name in `Video\` | `blank_art.py video-info` / `video-frames`, then RAD Video Tools (Bink 2, no audio) |
| A failing perk-card animation (Pip-Boy perk screen, and the few that game scripts show on screen) | A copy of the game's own harmless default clip (`PerkClip_Default.swf`, the thumbs-up) under the failing card's file name | `blank_art.py perk` |
| The blood/graphic perk pictures on the perk **chart** (inside `Interface\LevelUpMenu.swf`): Cannibal, Bloody Mess, Better Criticals, Critical Banker, Penetrator (decision 23, `perk-art-to-replace.txt`) | A still of the game's own Vault Boy thumbs-up replaces each of the 5 pictures, in a copy of the file, with JPEXS Free Flash Decompiler (decision 25; the chart shows still images, so the animated thumbs-up plays in the Pip-Boy) | JPEXS (manual, logged) |
| Loading-screen 3D models | Remove the model (tips and background stay), for the listed screens or all of them | `TeenPatch_LoadScreens.pas` + `teen-patch-loadscreens.txt` |

Sources for the facts above: the Fallout wiki (stat videos play at startup on PC); Nexus
forums (perk records name their clip in FNAM; loose clips override the Interface archive;
`PerkClip_Default.swf`; the chart art lives in LevelUpMenu.swf); MultimediaWiki and
vgmstream (Bink header); Nexus loading-screen mods (the NNAM model field).

Tests: `python3 -I scripts/blankart/test_blank_art.py`: 5 tests, passing 2026-11-30. They
cover reading a Bink 2 header (length, rate, size), refusing non-video files, black frames
of the same length and size, the perk clip copies under the failing names, and refusing a
non-Flash default.
