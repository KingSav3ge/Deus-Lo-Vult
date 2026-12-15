# Reusing existing content for DLVA's gaps (2026-12-05)

Ian's standing rule: strip-mine the sources for content before making anything new.
Searched: `Documents\DLVA\Sources` (DLV 6.0, DLV BB 4.35, 4.36, clean M2EX), the ROCSS_om library in
`Documents\DLVA\Medieval 2 Total War Modding\ROCSS_om`, the four Kingdoms campaign packs and the base-game
packs (pack contents listed with M2EX `tools\pack.exe`; the Kingdoms packs and base packs 1 and 3 are extracted to
`D:\DLVA-pack-extract-20261205` for copying, 8.9 GB, safe to delete afterwards). DLVA itself was searched too,
because many gaps are art that already exists in another faction's folder.

## What the sources hold
| Source | unit cards | unit info | portraits | event pics | building pics | fe buttons | loading logos | music | menu art | unit models | strat models |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DLV 6.0 | 3104 | 945 | 2616 | 3018 | 1021 | 259 | 34 | 85 | 27 | 3948 | 395 |
| DLV BB 4.35 | 4117 | 1376 | 2616 | 1288 | 1150 | 319 | 34 | 0 | 26 | 5083 | 418 |
| DLV BB 4.36 | 4078 | 1376 | 2616 | 1288 | 1150 | 319 | 34 | 0 | 24 | 4957 | 418 |
| ROCSS_om | 16199 | 10609 | 9440 | 1579 | 3379 | 378 | 9 | 216 | 17 | 7022 | 3732 |
| Base game packs | 3230 | 1501 | 3583 | 833 | 2557 | 300 | 22 | 0 | 77 | 4280 | 1075 |
| Kingdoms Americas | 204 | 198 | 1060 | 233 | 152 | 56 | 0 | 0 | 10 | 4431 | 192 |
| Kingdoms Britannia | 536 | 292 | 0 | 19 | 12 | 41 | 0 | 0 | 10 | 4729 | 158 |
| Kingdoms Crusades | 408 | 326 | 0 | 32 | 18 | 23 | 2 | 0 | 10 | 4802 | 153 |
| Kingdoms Teutonic | 382 | 261 | 100 | 5 | 61 | 48 | 0 | 0 | 10 | 4920 | 180 |

Mechanics and scripts: DLV BB 4.36 `campaign_script.txt` (50,178 lines) and `descr_events.txt` (106 historic events);
ROCSS `script/` (core, modules, ui) and `eopData` (EOP chronicle/imperium tooling). Not mapped yet.

## Matches against DLVA's gaps
"Gap" = a path DLVA's own data asks for that is in neither the mod, the base `data` folder nor the base packs.

| Gap | Size | Reusable now | Package | Owner |
|---|---|---|---|---|
| Unit cards + info pictures | 719 paths (185 cards, 534 info) | **645**: 570 from the same unit in another DLVA faction folder (incl. old-name folders like byzantium, kiev, hedjaz), 47 from DLV BB 4.36, 28 from ROCSS | `unit-cards\` (SUPERSEDED: Builds and Units installs its own stage, `work\claude-unit-art-gaps-20261205`) | Builds and Units |
| Unit cards still unmatched | 35 units | 34 are `DLVA_Sig_*` signature units (use their base unit's card), plus Monaspa_Lancers | - | Builds and Units |
| Front-end faction buttons | 564 paths (93 factions x 8) | **220** from ROCSS (64), DLVA old-name files (52), Kingdoms packs (76), DLV BB (28) | `fe-buttons\` (staged, 220 files; Builds and Units installs it, don't run it here) | Builds and Units installs |
| Faction buttons with no source | 43 factions | none in any source; could be drawn from each faction's current logo | - | Factions |
| Logo stand-ins (58) | 58 | **15** have an original emblem in a source: hejaz (DLVA's hedjaz), norway, spain, timurids, russia (DLV), aragon (DLV BB), barons_alliance, wales (Britannia), kalmar_union (Teutonic), bulgaria, cumans, khwarezm, ilkhanate, bohemia (ROCSS), moscow (DLVA's russia) | list in `faction-art.csv` | Factions |
| "Optional distinct art" buildings | 11 levels | **all 11** have their own DLV art: Orthodox monastic orders (hermit/monast/abbey x anchorit/cenobit) for greek, scholarium, great synagogue (m_synagogue), Mongol temples (temple/m_/gm_temple_velnias_mongols) | list in `buildings.csv`; these replace current stand-in files, so they need a backup install | Builds and Units |
| Landmarks / great works | 40 levels | no real matches (only generic citadel/fortress art) | - | stays with the art chat |
| Planned units | 18 | stand-ins exist for 13: Teulu (Britannia), Mesnaderos, Mubarizun, Sinew-Backed Archers, War Chief Guard, Woodland Stalkers, Heavy Atlatl Warriors, Bronze Axe Nobles (already in DLVA), Hobelars (`hobilars`, base/Britannia), Schiltron (`scots_pike_militia`), Hulk (`cog`), Heavy Mangonel (`mangonel`), Early Midfa Gunners (`mamluk_handgunners`, Crusades), Native Arquebusiers (`arquebusiers`), Captured Field Cannon (`cannon`). None for Waraka Slingers, Bolas Throwers, Native Lancers beyond generic | list in `planned-units.csv` | Builds and Units |
| Young witch/inquisitor/heretic portraits | 4 cultures | none in any source (ROCSS lacks them too); the stand-ins already staged stay | - | Cultures |
| Music for greek, steppe, african, native cultures | 4 cultures | **all 4**: 32 ROCSS tracks (Mediterranean, Crusades, Arabic) plus DLV eastern tracks; nativeindian shares the mesoamerican block | staged in `work\dlv-music-restore-20261205` (118 files, 180 MB) | Launcher/Coordination (music) |

Both staged packages use the same safe installer as the other restores: `python apply.py check`,
`python apply.py install` (adds only, never overwrites, refuses while M2EX runs),
`python apply.py rollback installed-<time>.json`.
