# DLV, BB, Kingdoms and M2TW features not yet carried into DLVA (checked 2026-12-07 22:45Z)

## Sources

- Codex's notes: `codex-1180-event-map-20261206` (DONOR-REVIEW and MECHANICS-FROM-DONORS), `codex-dependency-closure-20261207` (UNRESOLVED, PACKED-AND-ALIASES, DEFERRED-INHERITED-VIDEOS), the art hold list in `codex-art-text-install-20261206`, `codex-shared-rosters-20261207\NON-WESTERN-STARTER-HOLD.md`, `codex-opening-forces-20261206` (the roster weak spots), and `codex-faction-expansion-1180-20261206`.
- Claude's earlier gap audits, which Codex's notes cite: `structure-audit-20261205\STRUCTURE-AUDIT.md` and `claude-dlv-mechanics-audit-20261204\AUDIT.md`.
- `T:\Coordination Hub` couldn't be reached. `T:` maps to `\\Ians-asus\t!demarch studios`, which is offline from the MSI. Any Codex gap list kept only there or in the ChatGPT chat isn't included.

## Status key

- **Done**: DLVA has it now.
- **Gap**: still missing.
- **Partly done**
- **OK**: it falls back to the base game, which is fine.

The live checks are in `gaps_live.json`.

## Engine and config files (DLV or Kingdoms versions)

| # | Feature | From | Now | Owner |
|---|---|---|---|---|
| 1 | Kingdoms event images with accept/decline buttons (`descr_event_images.txt`) | DLV/Kingdoms | Done | Mod Features and Victory Conditions |
| 2 | Diplomacy tuning (`descr_diplomacy.xml`) | DLV | Done (present) | A.I Personalities |
| 3 | Kingdoms missions (`descr_missions.txt`) | DLV/Kingdoms | Done (present) | Mod Features and Victory Conditions |
| 4 | Kingdoms walls, boiling oil and gate defences | DLV/Kingdoms | Partly done: `descr_walls.txt` is present. `descr_walls_oil`, `descr_walls_brit`, `descr_engines_oil` and `descr_projectile_oil` are missing, and the last three have no fallback. | Builds and Units |
| 5 | Battle line and formations (`descr_lbc_db.txt`) | DLV | Gap. `descr_formations.txt` is present. | Builds and Units |
| 6 | Battle AI (`battle_config.xml`, `config_ai_battle.xml`, `descr_formations_ai.txt`) | DLV | Done (present) | A.I Personalities |
| 7 | Faction standing (`descr_faction_standing.txt`) | DLV | Done (present) | A.I Personalities / Factions |
| 8 | UI colours and standards (`descr_ui_colour_db`, `descr_standards`) | DLV | Done (present) | Factions |
| 9 | Battle engine files (area effects, movement modifiers, IK controller, building enums, particles) | DLV | Done (present) | Mod Features and Victory Conditions |
| 10 | Hero abilities (`descr_hero_abilities.xml`) | BB only | **Gap** (no fallback) | Builds and Units |
| 11 | Unit and strat-map voices (`export_descr_sounds_*_voice.txt`) | DLV | Done for the text files. DLV's voice and audio banks are still not carried; M2EX's banks are used. | Cultures, Religions and People |
| 12 | Weather, aerial-map ground types, vegetation | DLV | **Gap** (vanilla loads) | The Map |
| 13 | DLVA landmark list (`descr_sm_landmarks.txt`) for the 40 planned landmark levels | DLVA plan | **Gap** (M2EX vanilla list loads) | The Map |
| 14 | Music by region and faction (`descr_sounds_music_types.txt`) | DLV | Done | Launcher and Coordination |
| 15 | Disasters: earthquakes, floods, plague, volcanoes (`descr_disasters.txt`) | DLV | Done (present). DLVA's `dlva_shocks.nut` also exists. | The Map / Mod Features and Victory Conditions |
| 16 | Kingdoms and M2EX campaign settings in `descr_campaign_db.xml` (forts, new autoresolve, priest settings) | Kingdoms/M2EX | Partly done: the last log has 8 "tag not found" warnings, down from 39. | Mod Features and Victory Conditions |
| 17 | Stale 2009 DLV effect files hiding M2EX's newer versions (arrow trails, climates, torch effects, flaming projectiles, torch fire) | M2EX | **Gap**: 5 of 6 are still byte-identical to DLV. Burning-men is fixed, and `_m2_border.tga` changed today. | M2EX Capabilities |
| 18 | One text folder only | M2EX | Partly done. Junk copies are still in `data\text\`: `Kopie von historic_events.txt`, `export_buildings_corrct.txt`, `export_units_german.txt`, `export_descr_buildings.txt`, and three old region-name lists. | M2EX Capabilities |
| 19 | M2EX string keys missing from DLVA text (battle, shared, strat, tooltips) | M2EX | Not rechecked. M2EX ships these as `.strings.bin`. Today's writing pass touched these files. | M2EX Capabilities |

## Map and battle content

| # | Feature | From | Now | Owner |
|---|---|---|---|---|
| 20 | Custom battle maps (124) and campaign custom maps (61) | DLV | **Gap** (0 in DLVA) | The Map |
| 21 | Historic battles | DLV | Partly done (43 files in `world\maps\custom`) | The Map |
| 22 | 51 DLV blocksets (Middle Eastern, North European, Aztec) | DLV | **Gap** (60 present; DLV's extras not carried). Needed only if a settlement uses them. | Builds and Units |
| 23 | DLV's 168 strat-map terrain textures | DLV | **Gap** (46 present; the rest fall back to M2EX) | The Map |
| 24 | 50 DLV sound effects | DLV | Gap. They fall back to M2EX. | Cultures, Religions and People |

## DLV campaign mechanics (event counters)

| # | Feature | From | Now | Owner |
|---|---|---|---|---|
| 25 | Knight ranks, military and government tiers, wonders, inventions, seasons, mercenary camp | DLV | Done: `campaign_script.txt` sets these counters, including knight_present, mil/gov levels, wonder, printing press, kivals and merc1. | Mod Features and Victory Conditions |
| 26 | Gunpowder discovery (`gunpowder_discovered`: 65 recruit lines and 14 building levels are locked) | M2TW/DLV | **Gap**: the counter is tested and never set, and `descr_events.txt` is empty. | Mod Features and Victory Conditions |
| 27 | Tokus random economic events (good and bad harvests, markets, mines, harbours, roads) and Tokus historic events (Magna Carta, the friars, Decameron) | DLV | **Gap**: 15 counters are tested and never set. | Mod Features and Victory Conditions |
| 28 | Faction "introduction" agent swaps (29 counters) | DLV | Gap, harmless: the pre-introduction agent is always used. | Factions |
| 29 | DLVA counters tested and set by no text script: `dlva_americas_contact`, `dlva_defense_3/4/5`, `dlva_landmark_never`, `dlva_nizari_end`, `dlva_teutonic_founded` | DLVA | Needs checking. They may be set by the `.nut` modules. | Mod Features and Victory Conditions |
| 30 | 84 cities lost in the region merge (250 trait and ancillary triggers): crowns, seats of power, pilgrimages, relics | DLV | Open from the 12-04 audit; not rechecked here. | Ancillaries, Traits and Careers |
| 31 | AI-excluded triggers (317 trait, 39 ancillary), dead traits and ancillaries, missing loseauthority text | DLV | Open, partly fixed by careers v2 | Ancillaries, Traits and Careers |
| 32 | Royal yes/no events (banquet, hunt, tournament, justice and others) | DLV | Gap (no events installed) | Mod Features and Victory Conditions |

## Codex proposals and holds

| # | Item | Now | Owner |
|---|---|---|---|
| 33 | 31 event mechanics drawn from Kingdoms, CK3, EU5, Imperator, Victoria 3, HoI4, Manor Lords and others (MECHANICS-FROM-DONORS.md): exclusive historical windows, regional crises, chronicle, regency, estates, convoys, crusade pledges and more | Proposals only. Ian's priorities put events after the map and factions. | Mod Features and Victory Conditions |
| 34 | Kingdoms campaign-script patterns: the Teutonic conversion offer, staged Welsh uprisings, Crusades city control, Americas alliances | Reference only. The Fourth Crusade route is the suggested first slice. | Mod Features and Victory Conditions |
| 35 | 24 inherited event videos (FMV) | OK: they fall back to the base game. | Launcher and Coordination |
| 36 | 83 referenced assets with no source found: siege-engine collision models, editor UI pages, Egyptian and Graeco-Roman city icons, 36 sprites | Probably inside the vanilla packs; Codex probed only the first 2 MB of each pack. | M2EX Capabilities |
| 37 | 143 art items held because the icon needs a transparent cutout | Gap | Builds and Units (with the art chat) |
| 38 | Cuman and Mesoamerican early-unit models missing base LOD meshes or sprites; the Makuria Town Watch line was conditional | Partly done (Makuria installed) | Builds and Units |
| 39 | Roster weak spots and identical land rosters across factions | Partly done by Codex's roster passes | Builds and Units |
| 40 | Placeholder art and repeated logos for the 9 community factions | Gap | Factions |
| 41 | New faction proposals: Shanga, Calusa of Calos, Chwaka, Kuélap; the Alwa/Soba seat needs a map decision | Proposals only | Factions / The Map |
| 42 | Canterbury/Kerak garrison pilot: installed, not tested in game | Needs a launch test | Mod Features and Victory Conditions |
| 43 | Missing logos for woodlands, southlands, plains and mississippian | Closed: these factions are no longer in descr_sm_factions. | Factions |
