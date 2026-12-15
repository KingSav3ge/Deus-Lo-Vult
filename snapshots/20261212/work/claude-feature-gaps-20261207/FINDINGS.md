# Feature-gap restores, 12-08: nothing to stage

I checked against live EDB bc4e9cfa, medieval2.exe, M2EX.exe and the vanilla packs.

| Item | Finding | Action |
|---|---|---|
| BB hero abilities (descr_hero_abilities.xml, 76af1b58) | Both exes read data/descr_hero_abilities.xml. BB's file holds a single test entry, "Super_Banana_Bomb" (a rally). No BB or DLVA unit or character uses it. | Not restored. Real abilities need design work and assignment to units or characters: a mechanics item for later. |
| descr_walls_oil, descr_walls_brit, descr_engines_oil, descr_projectile_oil | Neither exe contains these file names, and the vanilla packs and the Kingdoms campaign folders don't have them. They are leftovers from an older Kingdoms build. Live descr_walls, descr_engines and descr_projectile are already DLV's. | Not restored: the engine never loads them. |
| descr_lbc_db.txt (04cb7928) | Neither exe references it. Both the vanilla copy in data_0.pack and DLV's are RTW leftovers (roman_peasant, egypt, saxons). | Not restored: the engine never loads it. |
| 51 DLV blockset files | All 51 are .debugdata (editor debug files). The game reads settlement .world files, not these. | Not restored. |
| 143 icon cutouts | All 143 paths from Codex's ART-PLAN holds are already live as transparent RGBA TGAs (78x62, 64x51, 300x245). | Already done. |

Also checked: live EDB bc4e9cfa against the parity install result 4d1ed465. 0 lines lost and 454 added: Cultures v2 tradition effects plus 4 Woodsmen pools.
