# CREDITS-EBII: stage20 (EBII terrain, vegetation, weather, water and lighting)

- Source: `Documents\DLVA\Sources\ebii\data` (Europa Barbarorum II 2.35 / 2.4a), copied on 2026-12-09.
- Approval: Ian approved bringing in EBII's available assets in the project chat on 2026-12-09 16:38Z.
- Rights reference: `work\sources-inventory-20261209\EBII-ASSET-RIGHTS.md`.
- Every one of the 1,055 files is listed in `CREDITS-EBII-files.csv` with its source path, author, licence, release status and DLVA change.

## Summary

| Group | Files | Author | Licence | Release status |
|---|---|---|---|---|
| `terrain/aerial_map/**` (campaign-map ground textures, tree models, sea, roads, bridges, ships) | 280 | EBII team | No licence file (all rights reserved) | needs-EB-permission |
| `vegetation/**` (battle vegetation models, sprites, `vegetation.db`) | 621 | EBII team | same | needs-EB-permission |
| `new_vegetation/grass/**` (battle ground cover) | 11 | EBII team | same | needs-EB-permission |
| `globallighting/*/textures/**`, `night_*.texture`, `sunset/env_maps`, `readme.txt` (skies) | 114 | Hereje and Swagger (TWC "High Quality Sky Textures Project" and "Swagger's Sky Mod"), as shipped in EBII | Community sky resource; EBII's readme asks for credit | credit-required |
| `globallighting/*.lighting` (7 lighting files) | 7 | EBII team | No licence file | needs-EB-permission |
| `eb2_water/**` (water bump, particle and wave textures) | 15 | EBII team | same | needs-EB-permission |
| `weather_db.xml` | 1 | EBII team, adapted by DLVA | same | needs-EB-permission |
| `descr_aerial_map_ground_types.txt` | 1 | EBII team, adapted by DLVA | same | needs-EB-permission |
| `descr_water.txt`, `descr_water_effects.txt`, `descr_water_types.txt`, `descr_water_interaction_effects.txt` | 4 | EBII team | same | needs-EB-permission |
| `descr_battle_map_lighting_and_fog_control.txt` | 1 | EBII team | same | needs-EB-permission |

**Public release:** everything except the skies needs the EB team's permission (the council: Tux, paullus, V.T. Marvin). The skies need a credit line, and confirmation that the TWC sky projects allow reuse. This stage may be used on Ian's PC now.

## DLVA changes to EB files

EB reuses two climate slots for other things: its `alpine` is beech forest and its `tropical` is floodland desert. In DLVA, `alpine` is high mountains and `tropical` is jungle. The DLVA changes:

- **`weather_db.xml`:** summer and winter `tropical` now use humid patterns: clear 0.35, cloudy 0.3, rain 0.25, storm 0.12, plus light and heavy fog. EB's arid and dusty patterns are gone. The winter tropical block's stray `<patterns>` element, which sat outside its climate, is folded into a proper block.
- **`descr_aerial_map_ground_types.txt`:**
  - `alpine` uses EB's highland texture set, with thick snow under forests in winter.
  - `tropical` uses EB's tropical textures (`common_Tropical_CulHigh`, `common_Tropical_FerHigh` and `unique_Tropical_Swamp`) for every fertility, forest and swamp row.

## Not taken

- EB's `descr_climates.txt`: DLVA keeps its own. Strat-map tree names are checked: every `.cas` that DLVA's climates name exists after install.
- EB's music, units, settlements and recruitment files are other threads' business, under the rights table.
- `descr_strategy_lighting.txt` (campaign-map lighting) is not taken. It can be added later if Ian wants EB's campaign-map light too.
