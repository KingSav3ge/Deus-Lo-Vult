# Structure restore (from STRUCTURE-AUDIT.md, Builds and Units items)

Source priority: DLV BB 4.36, then DLV 6.0, then Kingdoms. Add-only: none of these files is in the mod now.
Engine check: I searched M2EX.exe and medieval2.exe for each file name; only names the engine contains are ever loaded.

| file | source | check | result |
|---|---|---|---|
| descr_walls.txt | DLV BB 4.36 | Kingdoms layout (gates, gatehouse, oil); every projectile (oil, arrow, bombard_shot, bombard_tower_shot, tower_ballista) is in live descr_projectile; boiling_oil_set is in live descr_boiling_oil; the sounds exist. BB's wall/gate health is 2-4x Crusades' (BB balance). | STAGED |
| descr_formations.txt | DLV BB 4.36 | all 9 base formations kept plus triple_missiles_in_front; every keyword and unit class (incl. phalanx, min/max_unit_width, main_line) is in the exe | STAGED |
| descr_walls_oil.txt, descr_walls_brit.txt | - | neither exe contains these names: never loaded (DLV leftovers) | LEFT OUT |
| descr_engines_oil.txt, descr_projectile_oil.txt | - | same: never loaded | LEFT OUT |
| descr_lbc_db.txt | - | loaded from the base pack already; BB's copy lists 31 vanilla/Kingdoms factions (16 not in DLVA) and peasant models that exist in no modeldb (vestigial RTW file), so it changes nothing | LEFT OUT |
| descr_hero_abilities.xml | - | BB's file holds one placeholder ability ("Super_Banana_Bomb"); no DLVA unit has a hero ability | LEFT OUT |
| 51 blockset files | - | all are .debugdata side files (editor debug data); no live settlement, blockset or descr file names any of them | LEFT OUT |

Install: py -3.13 install.py (refuses if the game runs; receipt INSTALL-RECEIPT.json). Rollback: py -3.13 install.py --rollback
