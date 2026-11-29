# `mods.csv`: columns

One row per mod (one row per *file* when a mod page ships several files we install
separately, such as a main file and a patch). Lists in a cell are separated by `;`.

| Column | Meaning / allowed values |
|---|---|
| `id` | `M001`, `M002`… Never reused, even after removal |
| `name`, `author` | As on the source page |
| `source_site` | `nexus` / `creations` / `author-site` / `other` (other needs a reason in notes) |
| `source_url` | The mod's page (not a mirror) |
| `file_name` | Exact archive name downloaded |
| `version` | As on the page / in the file name |
| `download_date` | `YYYY-MM-DD` |
| `sha256`, `size_bytes` | Of the downloaded archive, taken in `quarantine/` |
| `game_versions` | What the author supports: `OG` (1.10.163) / `NG` (1.10.98x) / `AE` (1.11.x) / `any` (plugin-only, no exe dependency) |
| `requires` | Inventory ids or names (masters, frameworks, DLC: `DLC:FarHarbor`) |
| `required_by` | Filled in from other rows' `requires`. **Checked before any removal** |
| `optional_patches` | Patches offered and whether we use them |
| `plugins` | `.esp/.esm/.esl` files it adds |
| `plugin_types` | `esm` / `esp` / `esl` / `esp-esl-flagged` |
| `archives` | `.ba2` files it adds |
| `loose_files` | `Y` / `N`: loose meshes/textures/sounds/scripts |
| `root_files` | `Y` / `N`: anything that has to go in the game root (F4SE, DLLs, ENB) |
| `scripts` | `none` / `papyrus` / `f4se-plugin` |
| `category` | `framework` / `fix` / `violence` / `language` / `substances` / `sexual` / `themes` / `environment` / `companions` / `quests` / `dlc` / `patch` / `utility` |
| `audit_areas` | Codes from `docs/content-standard.md` (`V3;V5`) |
| `dlc_coverage` | `base;automatron;wasteland;farharbor;contraptions;vaulttec;nukaworld;creations`, whatever the mod actually covers |
| `review_file` | `reviews/M001-slug.md` |
| `review_status` | `pending` / `approved` / `rejected` / `on-hold` |
| `approved_on` | Date of your approval (matches `decisions/decision-log.md`) |
| `install_stage` | `S1`…`S9` |
| `install_date` | `YYYY-MM-DD` |
| `mo2_priority` | Position in MO2's left pane |
| `load_order_index` | Position in `plugins.txt` after LOOT (blank if no plugin) |
| `tested` | Stage test result reference (`S3 PASS 2026-12-04`) |
| `status` | `not-installed` / `active` / `disabled` / `removed` |
| `notes` | Anything else |
