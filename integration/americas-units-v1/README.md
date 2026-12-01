# Americas units v1

Claude, 2026-12-01, baseline `1bce76fa19d85157ad148284a803ee1ee5e90bb1`. Add-only packet. It applies on top of template-rosters-v1 in the install.

## Problem

The 21 playable Americas factions owned only the Aztec Bodyguard. Every other Mesoamerican unit was owned and recruited by `mexica` alone, so these factions could recruit nothing.

## What it does

`build.py` adds six unit types. Each is cloned from an existing Mesoamerican unit (same model, stats and animations) under a neutral name, and owned only by the 21 factions:

| New type (display) | Cloned from |
| --- | --- |
| Americas Village Levy (Village Levy) | Aztec Peasants |
| Americas Spear Warriors (Spear Warriors) | Aztec Spearmen |
| Americas Bowmen (Bowmen) | Aztec Archers |
| Americas Dart Throwers (Dart Throwers) | Aztec Spear Throwers |
| Americas Club Warriors (Club Warriors) | Aztec Warriors |
| Americas Veteran Warriors (Veteran Warriors) | Jaguar Warriors |

Recruitment comes from two sources:

- Levy, Spear Warriors and Bowmen from the core settlement building, at every wall level: 30 lines.
- A copy of each of Mexica's 11 palace, temple and ball-court pool lines for the matching new unit.

The pools name the `mesoamerican` culture. EDU ownership limits them to the 21 factions, so Mexica and the non-playable Mesoamerican factions are unchanged. The build also copies Mexica's battle-model textures for the 21 factions on the seven models involved: 147 texture sets. It writes 252 unit and info cards from Mexica's art, and 18 text rows in `export_units.txt`, the same output for both mirrors.

## 1.16 install (staged, not applied)

| File | Before SHA-256 | After SHA-256 |
| --- | --- | --- |
| data/export_descr_unit.txt | a0ffc89262736b5a417add0c600545de376bd6a5f924c97cc4055d0fac6f3a30 | d3e7691b051210c8dc114cb963924d85e70308ea523b963d308c6bfb3682f7c7 |
| data/export_descr_buildings.txt | 84e4b822a303fd24b79bd73cd478ada2ca1514eb061d9b355fd3af7eff40a3bb | 92ffa124db1092c05b4702786a42d82b46530924bc2a780288ccfe0efd44fb6d |
| data/unit_models/battle_models.modeldb | e9823fe20ab789fabd54c0a363eb196a4a39c4093809c64809b66182cb83c7a7 | 420773f77efd7c88568b438e54cff8c31d3df59437388258a578f1a73ed437f3 |
| data/text/export_units.txt and data/text/english/export_units.txt | 81509328af4c9aae66eca4c1f1e93a88720c6ca36eb0d7551b271317682da1f8 | e80e6240f38d64e012b978c99f49706a1c407c143ee093821105c2ebbd443b4b |

Outputs and original copies: `Documents/DLVA/work/claude-americas-units-staged-20261201/`. The card plan check passes: 252 rows, 0 problems.

## Limits

- One shared roster for all 21 factions, with Aztec art and stats. Regional differences, such as Andean or Caribbean equipment, and local art are later refinement.
- EDU now has 510 unit types, above vanilla M2TW's 500. The install already ran with 504. The M2EX cap has not been checked.
- Not observed in game.
