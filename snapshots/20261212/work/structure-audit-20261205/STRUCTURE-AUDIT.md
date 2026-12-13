# DLVA structure audit (2026-12-05)

**Scope.** I compared the installed mod (`mods/Deus_Lo_Vult_Ascendance_Beta_1180`, 44,528 files) against five references:
- the base game: loose `data` (1,299 files, M2EX's updates) plus the 36,111 entries in the base packs;
- the clean M2EX distribution and its Kingdoms mod templates;
- DLV 6.0 (19,888 files);
- DLV BB 4.36 (21,117 files).

It also uses the last `system.log.txt` (23:17, 4 Dec), which predates tonight's art, music and loading-screen installs.

**How M2EX finds a file.** It looks in the mod's `data` first, then the base `data` folder, then the **vanilla** base packs. It does *not* look in the Kingdoms packs. So any Kingdoms-era file that DLV shipped and DLVA lacks falls back to the 2006 vanilla version, not the Kingdoms one. That is the main structural risk this audit found.

**Legend**
- ✅ present
- ☑️ missing but falls back to base (OK)
- ❌ gap: should be mod-specific
- ⚠️ stale DLV copy shadowing a newer M2EX file
- 🧹 junk (unused copy)

## 1. Mod root and launch
- ✅ `data/`, `packs/` (empty, which is fine), `preferences/`, `saves/`, `custom/`
- ✅ Launcher `DLVA.bat` and the icon, in the game folder.
- 🧹 `mods/.../DLVA.bat` is an older, unquoted copy that fails on "(x86)". Nothing uses it.
- 🧹 `dlva.cfg` is not passed by the launcher. M2EX takes the mod from `--features.mod`, so this file is unused.
- ☑️ No `packs/settlements_fix.pack`. Only M2EX's Kingdoms templates ship one, so DLVA does not need it.

## 2. Engine and M2EX config files (data root)
**M2EX-specific**
- ✅ `descr_ex.txt`
- ✅ `descr_caps_ex.txt`
- ✅ `descr_campaign_ai_db_ex.xml`
- ✅ `descr_font_db_ex.txt`
- ☑️ These fall back to M2EX base: `descr_toggles_ex`, `descr_strategy_lighting_ex`, `descr_water_ex`, `descr_water_effects_ex`, `descr_aerial_map_ex`, `descr_unit_sizes`, `descr_difficulty`, `descr_model_battle`, `unit_campaign_voicelines`, `descr_sm_landmarks`
  - ❌ `descr_sm_landmarks.txt` is M2EX base's vanilla landmark list, but DLVA plans 40 landmark levels. **→ Map**

**Campaign core (all DLVA-own, ✅)**
- `descr_sm_factions`, `descr_cultures`, `descr_religions(+lookup)`, `descr_character`, `descr_names(+lookup)`, `descr_rebel_factions`, `descr_sm_resources`, `descr_offmap_models`, `descr_model_strat`, `descr_banners_new.xml`, `descr_settlement_mechanics.xml`, `descr_movies_tracks.xml`, `custom_locations`, `descr_custom_battle_categories`, `export_descr_unit`, `export_descr_buildings`, `export_descr_ancillaries`, `export_descr_character_traits`, `export_descr_guilds`, `export_descr_advice(_timing)`, `descr_effects`, `descr_event_effects`, `descr_engines`, `descr_projectile`, `descr_mount`, `descr_skeleton`, `descr_engine_skeleton`, `descr_building_battle`, `descr_artillery_effects`, `descr_muzzle_flash`, `descr_boiling_oil`
- ⚠️ `descr_campaign_db.xml` is DLV's and lacks Kingdoms/M2EX settings: `can_build_forts`, `destroy_empty_forts`, `fort_devastation_modifier`, `fort_fortification_level`, `use_new_sett_autoresolve`, the `priest_heresey_*` / `priest_religion_*` set and others. The log shows 39 "tag not found" warnings, and the engine uses defaults for these. **→ Mod Features**

**DLV configs not carried over** (vanilla 2006 loads instead; DLV/Kingdoms differences in brackets)
- ❌ `descr_event_images.txt`: the Kingdoms layouts with accept/decline buttons and footers. **Staged by me** (DLV 6.0 copy, a new file).
- ❌ `descr_diplomacy.xml` [188 of 536 lines]. **→ AI Personalities**
- ❌ `descr_missions.txt` [Kingdoms missions]. **→ Mod Features**
- ❌ `descr_walls.txt` [170 of 380 lines: Kingdoms oil and gate defences], plus `descr_walls_oil.txt` and `descr_walls_brit.txt`. **→ Builds and Units**
- ❌ `descr_engines_oil.txt`, `descr_projectile_oil.txt` (no fallback at all). **→ Builds and Units**
- ❌ `descr_lbc_db.txt` [33 lines] and `descr_formations.txt` [239 lines]. **→ Builds and Units**
- ❌ `battle_config.xml` [50 lines], `config_ai_battle.xml` [250 lines], `descr_formations_ai.txt` [686 lines vs M2EX]. **→ AI Personalities**
- ❌ `descr_faction_standing.txt` [1,000 of 1,204 lines vs M2EX]. **→ AI Personalities / Factions**
- ❌ `descr_ui_colour_db.txt` [18 lines] and `descr_standards.txt` [12 of 22 lines]. **→ Factions**
- ❌ `descr_area_effects.xml` [235 lines], `descr_battle_map_movement_modifiers.txt`, `descr_ik_controller_db.txt`, `descr_building_battle_enums.txt`, `descr_particle.txt`. **→ Mod Features** (battle engine)
- ❌ `descr_hero_abilities.xml` (BB only, no fallback). **→ Builds and Units**
- ❌ Voices: `export_descr_sounds_units_voice.txt` [559 lines vs M2EX] and `export_descr_sounds_stratmap_voice.txt` [394 lines]. DLV's voice and audio banks (`sounds/voice.*`, `audio.*`) aren't carried. M2EX's banks load instead. **→ Cultures**
- ❌ `weather_db.xml` [1,635 lines vs M2EX], `descr_aerial_map_ground_types.txt` [168 lines], `descr_vegetation.txt` [272 lines]. **→ Map**
- ☑️ `descr_cursor_*`, `descr_pathfinding(.db)`, `descr_geography_new.db`, `descr_movies.xml`, `packagedb`, `descr_strat_sundries`, `descr_structure_effects`, `descr_tower_crumble_effects`, `descr_water_*_effects`, `descr_chimney_smoke`, and all 30 `descr_sounds_*` that DLV left at vanilla values. These are identical or near-identical and fine to fall back.
- ☑️ `export_descr_*_enums.txt`: lookup lists, not needed by M2EX.

**Stale DLV copies shadowing newer M2EX files (⚠️)**
- Effects: `descr_arrow_trail_effects`, `descr_burning_men_effect`, `descr_climates`, `descr_engine_torch_effects`, `descr_flaming_projectiles`, `descr_torch_fire`. Each is a byte-for-byte DLV 2009 file hiding M2EX's 2026 version. **→ M2EX Capabilities**
- `menu/_m2_border.tga` (DLV 2008) hides M2EX's 2026-10-28 version. **→ M2EX Capabilities**

## 3. Text
- ✅ `text/english/` holds the DLVA text (M2EX's language folder layout).
- ⚠️ **Two text copies.** `text/` root and `text/english/` both exist, and the log shows M2EX loads both. `expanded`, `export_buildings`, `export_units` and `names` *differ* between the two. `historic_events`, `rebel_faction_descr`, `building_battle` and `cursor_action_tooltips` exist only at the root. Edits to the wrong copy may silently not show. **→ M2EX Capabilities** (confirm precedence, merge into one copy). Every text owner should edit `text/english/` only.
- ⚠️ Missing M2EX string keys in DLVA's text. The live copies date from 13 Nov, but M2EX updated these files on 3 Dec:
  - `battle.txt`: 49 keys (battle balance, abilities)
  - `shared.txt`: 58 keys (the log warns `UA_SHIELD_PIERCING_ATTACK`)
  - `strat.txt`: 67 keys (building explorer, capabilities)
  - `tooltips.txt`: 23 keys
  - `export_buildings.txt`: 9 keys (generic convert, downgrade and sidegrade)
  - `event_strings` / `event_titles`: `custom_message`
  - The exact keys and M2EX's text are in `for-owners/m2ex-text-keys/`. **→ M2EX Capabilities** (append only)
- ☑️ Other languages fall back to M2EX's (DLVA is English-only).

## 4. world/maps
- ✅ `base/`: `descr_regions`, `descr_terrain`, `map_*.tga`, `map_heights.hgt`
- ❌ `base/descr_sounds_music_types.txt` was missing. It is what assigns music to factions and regions, so without it the culture music can't be told apart. **Staged by me**: generated from the 187 factions' cultures and the 1,053 regions' creator factions. One region, `Wasteland`, has no settlement, so it was left out.
- ❌ `base/descr_disasters.txt` is missing, so there are no earthquakes, floods, plague or volcano events. DLV had them. **→ Map / Mod Features**
- ☑️ `base/map.rwm` is rebuilt by the engine. 🧹 `map.rwm.pre-combined1` and `height-pair-report.json` are working files.
- ☑️ `base/sites.csv` is editor-only.
- ✅ `campaign/imperial_campaign`: `descr_strat`, `campaign_script`, `descr_events`, `descr_mercenaries`, `descr_win_conditions`, `descr_regions_and_settlement_name_lookup`, `descr_faction_movies.xml`, `description.txt`, `unlocked.txt`, `radar_map2.tga`
- ☑️ `path.dat` is rebuilt by the engine.
- ❌ Custom-battle and historic-battle maps: DLV had `world/maps/battle/custom` (124), `campaign/custom` (61) and 14 historic battles in `world/maps/custom`. DLVA has none, only 20 `battlefield_pics` for its custom locations. **→ Map** (decide whether DLVA ships custom battles)

## 5. Art and asset folders
| Folder | live | base | DLV | Note |
|---|---|---|---|---|
| ui | 34,600 | 12,385 | 11,379 | ✅ (unit cards and fe buttons: Builds and Units installing) |
| menu | 1,677 | 436 | 300 | ✅ splash and title rebranded tonight; 🧹 7 old copies (`Kopie von…`, `splash.jpg/.bmp`, `Deus-lo-Vult-SPLASH-*`, `dlv.jpg`, `mtw2.lnt.bak`) |
| loading_screen | 121 | 42 | 80 | ✅ 84 screens and the DLVA logo |
| unit_models | 4,056 | 4,280 | 3,948 | ✅ |
| unit_sprites | 1,140 | 4,575 | 794 | ✅ |
| models_strat / dlv_ext | 523 / 520 | 1,075 | 395 / 520 | ✅ |
| banners | 144 | 139 | 66 | ✅ 🧹 two `Kopie von symbols*.tga` |
| settlements | 1,032 | 4,104 | 1,032 | ✅ same as DLV; BB's `south_european` (23) and `pkh` (26) are extras |
| blockset | 60 | 5,524 | 111 | ❌ 51 DLV blockset files (`middle_eastern` 16, `north_european` 30, `aztec` 5) not carried. They're only needed if a DLVA settlement uses them. **→ Builds and Units** to check |
| sounds | 137 | 56 | 162 | ✅ music installed tonight; ☑️ 50 DLV `sfx` files not carried (DLVA's sound files point at M2EX's) |
| terrain/aerial_map | 46 | 497 | 214 | ☑️ falls back to M2EX; DLV's 168 strat-map textures not carried. **→ Map** |
| globallighting | 0 | 434 | 122 | ☑️ M2EX's newer lighting is used (fine) |
| animations, siege_engines, models_effects | = DLV | | | ✅ |
| battlefield, vegetation, shaders, fmv, cursors, cameras, textures, models_* | 0 | base | 0 | ☑️ come from base, as in DLV |
| scripts | 1 | 29 | 1 | ✅ |

## 6. Log findings (23:17 run)
- ❌ `could not find ancillary(dlva_kontor_*)`, 6 ancillaries × 10. **→ Ancillaries**
- ❌ Missing faction logos for `woodlands`, `southlands`, `plains`, `mississippian`. **→ Factions** (logo work under way)
- ⚠️ Trigger parsing warnings at lines 37,4xx to 38,3xx of `export_descr_character_traits.txt`. **→ Ancillaries**
- ☑️ The `Sound(pack)` idx notices are normal: the mod has no banks of its own, so the base banks load.

## Staged here (mine)
`stage/` holds two new files, `descr_event_images.txt` and `world/maps/base/descr_sounds_music_types.txt`. Nothing is overwritten.
- Install: `python apply.py install` (game closed)
- Roll back: `python apply.py rollback installed-<time>.json`
