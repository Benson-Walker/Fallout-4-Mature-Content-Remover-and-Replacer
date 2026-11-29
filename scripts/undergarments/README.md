# White undergarments (decision 20)

What an unclothed body looks like is the game's "skin" (e.g. `SkinNaked`): its torso part
is the body model with underwear painted on. This replaces that torso part with a **white
copy of an existing garment**, for adult (male and female), child (precaution) and, if
needed, non-feral ghoul skins. It shows only when nothing covers the body slot, instantly,
with no script. Looting clothes stays allowed. The real garment keeps its look.

## Pieces

| Piece | Tool | Writes |
|---|---|---|
| White model copies (material paths swapped in place, same length) | `build_undergarments.py plan` / `build` | new MO2 mod **Teen Undergarments** (`Meshes\TeenPatch\Undergarments\…`) |
| Material copies pointing at a white texture | same | `Materials\…\<name>_W.bgsm` in the mod |
| White texture (luminance kept for folds, colour washed out) | same (+ texconv on the PC) | `Textures\TeenPatch\Undergarments\…` |
| Skins use the new parts | `scripts/fo4edit/TeenPatch_Undergarments.pas` + `teen-patch-undergarments.txt` | `TeenPatch.esp` only (one new addon record per skin) |

## Order (on the PC)

1. Survey → `TeenSurvey_skins.csv` (skins and torso parts); image review → pick the garment.
2. Unpack the mesh, material and texture archives with BSArch (read only).
3. `python build_undergarments.py plan --garment male=<garment male .nif> --garment female=<…> [--garment childm=… --garment childf=…] --meshes … --materials … --out "C:\Modding\MO2\mods\Teen Undergarments"`
4. Export the listed textures at full size: `Export-ReviewImages.ps1 -List <out>\undergarment_textures.txt -FullSize …`
5. `python build_undergarments.py build --out … --png … --texconv C:\Modding\Tools\texconv.exe`
6. Fill `teen-patch-undergarments.txt`, run `TeenPatch_Undergarments.pas` in FO4Edit.
7. Checks: the new models open in a mesh viewer (NifSkope) with the `_W` materials; the
   materials parse; every skin points at a new part (re-run the survey).

## Tests

`python3 -I scripts/undergarments/tests/test_undergarments.py`: 8 tests, passing 2026-11-29.
They cover finding material paths in model files, including the edge case where a length
byte is itself a printable character; the same-length swap, which keeps the file size,
the prefix and the slash style and leaves other materials alone; refusing a swap of a
different length; the white recolour, which keeps shading and alpha; a full plan + build
on synthetic models with a real Fallout 4 material; and refusing a name that already exists
in the game. Not testable here: real model files and the look on a moving body (first launch).
