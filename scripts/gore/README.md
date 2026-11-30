# Gore decorations (Tier 1, decision 18)

Two halves, because merged ("precombined") meshes can't be switched off object by object:

| Half | Tool | Reaches | Writes |
|---|---|---|---|
| Switch off placed gore **outside** merged meshes | `scripts/fo4edit/TeenPatch_Gore.pas` + `teen-patch-gore.txt` | Each placed copy that nothing else points at | `TeenPatch.esp` only (Initially Disabled) |
| Make gore **materials** invisible at their original paths | `scripts/gore/gore_blank.py` | Every object using that material, **including inside merged meshes** (they point at the original path) | A new MO2 mod, **Teen Gore Blanks** |

| Hide gore **inside merged meshes whose material is shared** with normal things (corpse props using the skin material of living people) | `scripts/gore/precombine_blank.py` | Same mod: an invisible copy of the material under a same-length name (`…_G.bgsm`), and copies of only that area's merged-scenery files pointing at it |

### Why the third step is safe

Merged scenery only ever contains **static objects, never characters**: living people and
lootable corpses are never in it. For each area and shared material, the tool first proves
that **every** object in that area's merged scenery using the material is gore
(`TeenSurvey_precombined_members.csv` from the survey). If anything normal uses it there,
like a statue or a mannequin, that area is **skipped and reported**, never guessed. Only the
reference inside that area's merged-scenery files changes (same length, so the file stays
valid; shapes unchanged, so the area's visibility data stays valid). The original material is
untouched. Skipped areas go on the remaining list, or get a targeted rebuild of that area only.

## Safety rules

- A material is **never blanked if any non-gore model also uses it** (e.g. corpse props
  that share skin materials with living people). The tool searches every model for it; merged
  meshes don't count. Without `--meshes` it writes nothing.
- A placed object that **anything else points at** (quest, script, enable-parent link) is
  left alone and listed for a manual look.
- A gore **container** (it may hold loot) is never switched off: it gets a harmless model from
  the game (`form:… => Meshes\….nif` in `teen-patch-gore.txt`), keeping its place, its contents
  and how it opens. Listed without a model, it's left alone and flagged. The build check confirms
  each swap.
- Copies inside merged meshes are never switched off (that would break the area's
  performance). They're left to the material blanking.
- What neither half can reach goes on the remaining list. If it's Tier 1, merged meshes are
  rebuilt for that area only (decision 18).

## Order (on the PC)

1. Survey → `TeenSurvey_gore_objects.csv` (in `spoilers/scans/`).
2. Unpack the material and mesh archives with BSArch (read only on the game).
3. Image review of the candidate gore materials (contact sheets) → `gore-materials.txt` +
   `gore-meshes.txt` (the gore models' paths, from the survey).
4. `python gore_blank.py --list gore-materials.txt --materials <unpacked> --meshes <unpacked>
   --gore-meshes gore-meshes.txt --out "C:\Modding\MO2\mods\Teen Gore Blanks" --dry-run`,
   check `blank_report.csv`, then the same without `--dry-run`.
5. FO4Edit: `TeenPatch_Gore.pas` with `teen-patch-gore.txt`.

## How a material is made invisible

`bgsm.py`: alpha 0, alpha test on (threshold 255) and the diffuse texture pointed at a fully
transparent 4×4 texture (`Textures\TeenPatch\Invisible_d.dds`, written by the tool). Every
other field is kept byte for byte. Format from ousnius' Material Editor (MIT).

## Tests

`python3 -I scripts/gore/tests/test_gore.py`: 10 tests, passing 2026-11-29.
`python3 -I scripts/gore/tests/test_precombine.py`: 5 tests, passing 2026-11-30: an area where only gore uses
the shared material is hidden, with the file the same size and other materials untouched; an area where a
statue shares it is skipped and reported; gore outside merged scenery is left to the switch-off script; the
originals are untouched; a dry run writes nothing; a missing folder is reported; a name already in the game
is refused. They use a real
Fallout 4 (version 2) material, the default one from Material Editor's test files (MIT), plus
synthetic models: shared materials are skipped, the game files untouched, no writes without
the shared check. Not yet tested in the game itself: that alpha-tested materials really
vanish inside merged meshes is what the material format and the community reports say. The
first real check is offline, on the PC: a blanked material reopened and inspected in Material Editor.
