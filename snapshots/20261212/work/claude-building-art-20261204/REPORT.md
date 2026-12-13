# Building art fill stage: 2026-12-04

STAGE ONLY. Nothing was written to the Steam mod. `install.py` has not been run. Its `--dry-run` found 1038 new files and no clashes.

**Rebuild at 23:40Z:** greek donor is now eastern_european first (Orthodox art), then northern_european. The base-level fallback (tier d) fills all 20 faith-variant levels. 0 levels are still missing.

## What was done
- Parsed `export_descr_buildings.txt`: 388 distinct level ids. I read culture access from each level's `factions { }` clause and `not factions { }` clause. Faction ids map to cultures through `descr_sm_factions.txt`. No unknown tokens.
- A file counts as **present** if it is loose in MOD, **or** if the same culture's file is in the vanilla packs, because the game already reads it from there (n/s/e European and middle_eastern get 415–483 files each that way). Without this rule the stage would have overridden about 1,800 vanilla pictures with other cultures' art.
- Kinds checked: icon `#C_L.tga`, card `#C_L_constructed.tga`, `construction\#C_L.tga`.
- Source order for each missing file:
  1. a. Another culture's art for the same level, as the game shows it (loose MOD file, else that culture's vanilla pack file), in donor order: african→middle_eastern; steppe→middle_eastern, eastern_european; nativeindian→mesoamerican; mesoamerican→nativeindian, southern_european; greek→eastern_european, northern_european; other European→northern_european; then any culture.
  2. a2. **Added:** the original DLV art in `Documents\DLVA\Sources` (DLVBB 4.36, then 4.35, then 6.0). This is where the axe, mace and spear smiths' guilds and the Velnias temple art came from.
  3. b. Loose Kingdoms art in `GAME\data\ui` and `GAME\mods\{americas,crusades,british_isles,teutonic}`: used 0 times, because every gap it could fill was already filled by tier a.
  4. c. The vanilla packs.
  5. d. Faith variant → the base level's picture (`masjid_sh`→`masjid`, `jama_ib`→`jama`, `church_o_or`→`church_o`, `h_church`→`church`). The target culture's own base art is used first, then the normal donor search.
  6. A construction picture is made from the icon when nothing else exists (9 files).

## Pack extraction: worked
The game's `tools\unpacker\unpacker.exe` opens a SEGA terms prompt, so I did not run it. I wrote a small reader instead: `tools\packreader.py` and `tools\lzo1x.py`, pure Python. Format v3 is: header, offset table, chunk-size table, index, then 64 KB LZO1X chunks. Building art is in data_2.pack (n/e/m European) and data_3.pack (southern_european). The packs have **no greek, steppe, african or nativeindian building art at all**. Only files that were used were extracted, into `vanilla-extract\` (54 MB).

## Counts per culture (files staged)
| culture | files | levels | from mod | from DLV source | from packs | base-level | from icon |
|---|---|---|---|---|---|---|---|
| northern_european | 27 | 9 | 0 | 27 | 0 | 0 | 0 |
| southern_european | 30 | 10 | 0 | 27 | 0 | 3 | 0 |
| eastern_european | 27 | 9 | 0 | 27 | 0 | 0 | 0 |
| greek | 480 | 160 | 0 | 27 | 432 (all eastern_european) | 21 | 0 |
| middle_eastern | 71 | 27 | 0 | 27 | 8 | 36 | 0 |
| mesoamerican | 150 | 52 | 135 | 0 | 12 | 0 | 3 |
| nativeindian | 150 | 52 | 135 | 0 | 12 | 0 | 3 |
| steppe | 44 | 18 | 0 | 36 | 8 | 0 | 0 |
| african | 59 | 25 | 0 | 27 | 8 | 21 | 3 |
| **total** | **1038** | | 270 | 198 | 480 | 81 | 9 |

Kingdoms loose art: used 0 times. Still missing: 0 levels.

Sizes checked: cards 300x245, icons 78x62 (15 are 76x62 from donors), construction 64x51 or 78x62.

The mesoamerican and nativeindian "from mod" files are mostly landmark cards (Alhambra, Krak, Hagia-type wonders…) copied from the southern and northern European folders, so captured landmarks show a card.

## Levels still missing art everywhere
None after the base-level fallback. The 20 faith variants that had no art of their own are listed in `stage-manifest.json` with tier `base-level:<base>`. The `_o_or` churches for greek and african use southern_european `*_o` vanilla pictures, because no culture has `_o` art in eastern_european or northern_european form.

## Points to check
- Greek uses eastern_european vanilla pictures for 144 levels. Vanilla never shipped greek building art. It is worth looking at a greek settlement after install.
- Rebuild before installing if MOD art changes: `py -3.13 tools\build.py` (about 15 s). It never writes outside this folder.

## Files
- `stage\data\ui\<culture>\buildings\...`: 1038 files, 108 MB
- `stage-manifest.json`: each staged file with its level, building, kind, tier, donor culture and source path
- `build-data.json`: level → cultures table, stats, still-missing list
- `install.py`: `--dry-run` | (install) | `--rollback`. It refuses to start if any target exists or the game is running. It verifies the hash of every copy and writes `INSTALL-RECEIPT.json`. Rollback deletes exactly the receipt files whose hash still matches. It only adds files, so there is nothing to back up.
- `tools\`: build.py, packreader.py, lzo1x.py
