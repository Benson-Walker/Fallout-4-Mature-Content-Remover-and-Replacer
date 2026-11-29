# Image review

Lets Claude review hundreds of images quickly (gore materials, posters, clothing, video
and perk-card frames) as numbered contact sheets, on the helper server. **The sheets can show
mature material: they live in `spoilers/scans/`, not for the player.**

1. **On the PC, make PNGs** (read-only on the game):
   - Textures: unpack the texture archives with BSArch, then
     `scripts/windows/Export-ReviewImages.ps1 -TexturesRoot … -Match … | -List … -Out … -Texconv …`
     (Microsoft's texconv from github.com/microsoft/DirectXTex/releases). For gore, `-List` comes
     from `scripts/gore/material_textures.py` (each gore material's real artwork).
   - Videos: RAD Video Tools → PNG frames. Perk cards: JPEXS Free Flash Decompiler → PNG frames.
2. **Contact sheets** (pure Python, no extra libraries):
   `python3 scripts/imagereview/contact_sheet.py <png folders> --out spoilers/scans/sheets/<topic>`
   → `sheet-001.png`… with numbered tiles on a checkerboard (transparency shows), plus `index.csv`
   (tile → file).
3. Claude reviews the sheets and turns the findings into the lists the scripts read
   (`gore-materials.txt`, `teen-patch-outfits.txt`, video and perk-card decisions). Reports to the
   player stay spoiler-free: type, base game or DLC, and an id.

Tests: `python3 -I scripts/imagereview/test_contact_sheet.py`: 7 tests, passing 2026-11-29
(every PNG colour type and row filter decodes pixel-perfect, sheet layout and index, transparency
checkerboard, tile numbers).
