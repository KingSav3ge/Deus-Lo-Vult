# Victory conditions (thread "Expand campaign victory conditions", 2026-12-03)

Plan doc: https://claude.ai/artifact/K9zjFN7CPHe1g7GptYs2k6

- tools/win_audit.py [MODROOT|-] [WINFILE]  read-only audit (ids, display names, start owners, outlive, take counts)
- wincond-1180.txt  data table (tiers, hand-authored holds/outlives; blank = auto; '-' = none)
- tools/build_wincond.py OUT DATADIR [OVERLAY]  rebuilds the whole file for every faction in the tree's sm_factions.
  Batch 2: python tools/build_wincond.py OUT <live data> ../claude-faction-placement-20261203/stage-batch2/data  (156 factions, checked)
- stage-a/  built on live win b1481c6e (strat bc9ce845 at build time); OBJECTIVES.txt = readable list per faction.
- Install (game closed, Ian's typed approval): python tools/install_stage.py stage-a/data stage-a/BASE.json
  Rollback: python tools/install_stage.py --rollback <backup dir>   (text-only: map.rwm untouched)
Rule: whichever of this and placement batch 2 installs second reruns build_wincond.py on live.
- stage-b2/ (2026-12-03 03:10Z): rebuilt on live after batch-2 install (win f34e049e -> 68b6b3f1, 156 factions, strat e5abf954, sm 117a53c8). Ireland short hold moved to North Connacht (Tir Eoghain went to cenel_neogain). Install: python tools/install_stage.py stage-b2/data stage-b2/BASE.json
- stage-b3/ (2026-12-04 03:50Z): win file for batch 3 (166 factions, 58e891f6), built on live 68b6b3f1 + overlay stage-batch3. Placement installs it with batch 3 (BASE accepts 68b6b3f1 or batch-3's cfc0d407). Audit on merged tree: clean.

## Prestige victories (Stage B) - staged, not installed
- Data: victories/macro-regions.txt (42 macro-regions by lon/lat boxes, first match wins), victories/crowns-hubs.txt (10 crowns, 18 trade hubs), holy cities read from the live dlva_faiths.nut; traits victories/victory-traits*.txt.
- Build: python tools/build_victories.py stage-victories  -> game-script/modules/dlva_victories.nut (template victories/dlva_victories.template.nut + data), data/export_descr_character_traits.txt, data/text/export_VnVs.txt, BASE.json, REGIONS.txt (members of every macro-region/crown, for review).
- Lint: python tools/nut_lint.py <nut> (brackets/strings/undefined calls only; no real Squirrel compiler here).
- Install (game closed, Ian's word): python tools/install_victories.py stage-victories ; rollback: --rollback <backup-victories-*>.
- First launch: system.log should show "[VICTORY] loaded" and "screen ready"; console sq ::dlva_victories_probe() lists any missing region ids and the player's progress.
- Dynasty victory became imperial crowns (no reliable dynasty API seen).
- stage-1204/ + stage-victories-1204/ (2026-12-04 22:00Z): refresh after harmonize stage 6/7 merges (950 settlements, strat 781833e0). settlements-live.csv regenerated (old copy settlements-live-954.csv). Win file b9888f35 (harmonize's hand patch) -> 18ac6f48 (full rebuild; Lithuania short = Samogitia+Aukstaitija, Aragon short = Zaragoza/Barcelona/Upper Aragon since Grodno/Narbonnais went rebel). Module a30c6d0a -> 8ffaa803 (macro lists on the new map; Low Countries added to German Lands). Traits/VnVs unchanged.
  Install: python tools/install_refresh.py stage-1204/data stage-1204/BASE.json stage-victories-1204/game-script/modules/dlva_victories.nut a30c6d0a
- 2026-12-04 ~22:20Z: Ian's 16:38 local launch (system.log) died loading the campaign: fatal "invalid tile ... (slave)" for 4 rebel captains on impassable ground (high mountains 98,65,65 / dense forest 0,64,0), then character_db asserts. Live strat 781833e0 (newer than the crash) still has them + 1 more. stage-strat-tiles/descr_strat.txt (781833e0 -> 2d3a5f7e) moves the 5 to the nearest passable free tile in the same region (tools/fix_tiles.py). Strat file only, 5 lines. Also non-fatal: 5 heirs not in family tree (Bey Gzak, Count Guy, Jarl Orm, Knyaz Vladimir, Lord Renaud); unknown fonts DongleBoldNoMargin/aniron/ringbearer in descr_font_db. Launch-fix work checked on live: 0 stacked settlements, fog cloudy loaded.
- 22:25Z: stage-strat-tiles DROPPED (deleted): the map thread is putting the tile fix in its stage8 using its own fix_char_tiles.py. tools/fix_tiles.py is kept only for reference.

## Tech diffusion stage (2026-12-04, not installed)
- Table tech/tech-1180.txt (22 techs), builder tools/build_tech.py OUT [--runs N], template tech/dlva_tech.template.nut.
- stage-tech: game-script/modules/dlva_tech.nut (new) + campaign_script cb7f9dc0 with the t584 gunpowder monitor removed (module sets gunpowder_discovered per faction). REPORT.txt has pacing; HANDOFF-builds-and-units.md lists 13 missing units + 7 buildings.
- Install (game closed, Ian's word): python tools/install_tech.py stage-tech ; rollback: python tools/install_tech.py --rollback backup-tech-<ts>
- main.nut auto-requires every module in script/modules; no registration needed.
- 12-04 22:40Z: Africa split per Ian: north = mena (already middle_eastern culture); africa_west (ghana soso manden gao djenne kanem kano daju benin ife; contact to mena+europe), africa_east (kilwa zagwe shewa damot makuria; contact to mena), africa_central default for any other african faction (none yet; contact mena+europe via neighbours). Rebuilt all stages on live strat 57f504c4 (map stage9): win 18ac6f48 and victories 8ffaa803 unchanged; tech nut 5ab9693a, campaign_script stage eb90bf7a on base cb7f9dc0.
- 12-04 22:43Z INSTALLED on Ian "install": refresh (win 33dad2ef -> 58733b36, module a30c6d0a -> 0b897068; hungary box widened to lon 28 for new Iasi; backup-refresh-20261204-184317) and tech (campaign_script 73bbff13 -> 1f7c31b1, dlva_tech.nut 82aa3f42 new; backup-tech-20261204-184318). Built on map stage10 (strat 33ad28ec).

## Starting vassals (2026-12-04, not installed)
- M2EX: descr_strat `faction_relationships A, client_of B` (allied, shared fog, joins B's wars/alliances; needs descr_ex `client_status_enable true`) or `protectorate_of B` (vanilla). One master, no vassals of vassals. Console: diplomatic_stance A B client_of. Live strat had no faction_relationships/standings at all.
- Table vassals/vassals-1180.txt; tools/install_vassals.py patches LIVE strat + descr_ex at install time (--dry, --rollback). Skips factions not yet on the map (savoy, montferrat, brandenburg, champagne, burgundy until Factions installs); rerun after.
- 12-04 23:15Z INSTALLED on Ian 'install': strat 5fa2cdab->7902edb9, descr_ex 522e1dc8->1cf18c3d, win 58733b36->1dd4b95d (build_wincond now vassal-aware). Backup backup-vassals-20261204-191521 (--rollback restores all three). Rerun install_vassals.py after Factions batch 4 for the 5 new vassals.
- 12-04 23:20Z extras INSTALLED (Ian 'with the extras'): +scotland brittany ireland thomond desmond cenel_neogain -> england (client), pisa siena -> HRE (protectorate), zengids_mosul -> ayyubids (client). strat 7902edb9->89575a41; win 1dd4b95d->2a61805e (explicit outlives of masters dropped too; Irish sub-king rows added). Backup backup-vassals-20261204-191642.
- 12-04 23:35Z batch-4 vassals INSTALLED: 21 links, strat 61445db2->f696c573, win c0900347->4274d734 (builder now also keeps vassals off fellow vassals' land). Backup backup-vassals-20261204-193240.

## Formable nations (2026-12-04, STAGED)
- Table formables/formables-1180.txt, template formables/dlva_formables.template.nut, builder tools/build_formables.py OUT, installer tools/install_formables.py stage-formables (+ --rollback). New file only: <game>/script/modules/dlva_formables.nut.
- Mechanism: forming faction keeps its id, renamed (changeFactionName / rename_faction "literal"), re-applied on load; absorbs junior crowns' last settlements if <= absorbMax; money; counter formed_<id>; popup. minTurn 4. Spain = rename of the León y Castilla holder (not a handover to the dormant spain slot: leader/heir can't switchFaction, changeOwner evacuates garrisons).
- León y Castilla forms only after León is restored (live strat at build had castile holding León lands; minTurn guards turn 0-3 only).
- Follow-up: victories/tech panels show the base faction name; they could read ::dlva_form_name(fn).
- 23:55Z folded Factions' 21 Old World rows (formables-dlva-rows.txt) -> 23 formables; only leon_y_castilla qualifies on the current live map (until León restore). Names ASCII-folded. nut 23 rows.
- 00:00Z folded rows-2 -> 38 formables. '*' former supported. European formers stripped from revolt rows (rename would turn the colonizer into the republic); new_france commented out; vinland only iceland/norse_greenland. Follow-up: emergence mechanic (dormant faction + changeOwner + spawnArmy) for colonial breakaways/viceroyalties.

## Colonial breakaways (2026-12-05, built, waiting on Factions slots)
- Table breakaways/breakaways-1180.txt (8 rows: new_spain, peru viceroyalties AI-only; usa haiti mexico central_america gran_colombia brazil revolts), template breakaways/dlva_breakaways.template.nut, builder tools/build_breakaways.py OUT [--preview], installer tools/install_breakaways.py stage-breakaways.
- Rows skip until their slot exists in descr_sm_factions; rebuild after Factions installs the 8 dead_until_resurrected slots (max_factions 183).
- Mechanism: give zone settlements to slot (changeOwner / give_settlement), rename, war (revolt; generals in zone defect via switchFaction) or client_of (viceroyalty), spawn_army general (name must be in descr_names) beside first city. All API paths probed + logged [BREAK].
- Vassals: 23 Factions rows folded (44 links), dry run clean; install with win rebuild (38 changed lines).
- 00:25Z chain per Ian: kind colony (6: new_spain, peru, north_america_colony, west_indies_colony, new_granada, brazil_colony; named by colonising crown) -> 6 revolts take from colonies + crowns. Needs 4 more slots (max_factions 187).
- 00:30Z Ian: colonies apply to the player too (ai only = 0 on all rows).
- 00:13Z INSTALLED (Ian 'install when finished'): 44 vassals (strat 7b1efc65->bd57d1f5), win dfc30c20->11f15b2c (backup-vassals-20261204-201254); formables nut e15fd98f (backup-formables-20261204-201257). Breakaways install once 12 slots live (same approval).
- 00:16Z breakaways INSTALLED (12 rows, nut via install_breakaways.py) on strat 635392c9 / win f33cf44e (both checked: 44 vassal lines, win = builder output).

## 2026-12-05 UI + fog fix for the M2EX 12-04 build (STAGED, tools/install_uifix.py)
- system.log 20:45 local 12-04: dlva_breakaways (rand), dlva_tech (field `base`), dlva_victories (`delete`) failed to compile;
  ::UI immediate-mode API is gone in the new build, so Faiths/Victories/Technology buttons never drew; Labels Redone fonts refused
  in descr_font_db.txt ("Unrecognised font type") and absent from the HD list (the HD UI reads only descr_font_db_ex.txt).
- Fix: uicompat/dlva_00_ui_compat.nut re-creates the used ::UI subset as ::dlvaUI (NOT ::UI: raze_settlement probes ::UI) and draws
  via ::uiTools -> script/ui/dlva_ui_compat.nut (virtual 1080-high screen). Templates now use ::dlvaUI, dlvaRnd() (math.rand ->
  ::rand -> LCG), baseP, $rawdelete, array .indexof (Quirrel has no array.find), no format().
- tools/freevars.py: rough free-name check (catches rand/format); run with cultures' nut_lint.py on every built nut.
- Fog: cloudy draws flat beige tile blocks with trees uncovered (Ian screenshot) -> black.
- Faiths live file is patched in place; its source (claude-cultures-religions-20261203/script/dlva_faiths.nut) still says ::UI.

## 2026-12-05 structure-audit restore (STAGED: tools/build_structfix.py -> stage-structfix, tools/install_structfix.py)
DLVA is DLV 6.0 lineage (descr_building_battle/climates/effects/mount byte-identical), so the 7 missing files come from
Sources/DLV 6.0: descr_missions, area_effects, battle_map_movement_modifiers, ik_controller_db, building_battle_enums,
particle, world/maps/base/descr_disasters. campaign_db: 32 DLV 6.0 settings merged (religion conversion, alternative
religious unrest, priest AI, cavalry 1.75 / siege 0.75 campaign movement, new settlement autoresolve...). Forts kept
buildable + empty ones dismantled (DLV 6.0 had both false: Ian's call). Missions guilds all exist live; holy_relic
ancillary type absent (as in DLV 6.0 and vanilla).
