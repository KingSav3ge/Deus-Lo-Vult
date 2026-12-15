# DLVA live install verification, 2026-12-08

Read-only pass over the live Steam mod (Deus_Lo_Vult_Ascendance_Beta_1180) and the game-root script/modules. Nothing installed.

## What the logs prove
- Latest system.log is 12-07 09:40 local: front end only, no campaign. The last campaign load is 12-06 18:24 (187 factions, 13 modules loaded, no turn ended). The last ended turn is 12-05.
- Everything installed after 12-06 has never reached a campaign map: the 705-unit roster, 196 factions, 102 rivers, 14 new script modules, titles/offices/careers, culture depth, Ways of the Faith.
- Known non-new log faults: the unit_group_formation_db assert (non-fatal, game continued), 4 "target building level not allowed" (Mowachaht, Haida ports; Guayabo roads). The 139 EDB ownership warnings are gone on today's data (builds audit: 0 bad recruit owners).

## Bugs found (static check against M2EX api.d.nut)
| # | Problem | Effect today | Fix |
|---|---|---|---|
| 1 | dlva_titles.nut lines 178-179 use `delete` (Quirrel forbids it) | Module fails to compile: no settlement, ruler or heir titles are handed out at runtime | Staged by the titles thread (stage-nutfix), bundled in install.py here |
| 2 | faithOf() reads `f.religionName` / `::campaign`, neither exists (Faction has `religionId`; only `game.religionName(id)`) in dlva_faiths, dlva_faith_ways, dlva_cultures, dlva_missions, dlva_orders, dlva_victories | Faith is always null, so faith councils, Heads of Faith, Ways of the Faith, faith missions/orders and the faith victory never fire. Silent, no error | Staged: try `game.religionName(f.religionId)` first |
| 3 | atWar() reads `.isAtWar`/`.stance` and passes faction objects; diplomacyWith takes ids and returns `.state` (600 = war) | Always "not at war": peace buying, holy-war checks, war-only options never trigger; faiths may re-declare wars already running | Staged |
| 4 | dlva_missions faithId()/cultureOf() read `f.religion` / `f.cultureName` | Reformation and culture-gated missions never match | Staged |
| 5 | dlva_faith_ways uses string `.find()` (not in Quirrel 4.41) | Endowment tick would throw every turn once faith works | Staged (`.indexof`) |
| 6 | dlva_ai_reigns run_cmd passes one argument to `game.runScriptCommand(cmd, args)` | set_ai_personality on betrayal, set_event_counter fallback and link_faction_ai fallback never run. Direct persona field writes do work | Owner: AI Personalities. The staged v7.5 (3a822a2d) has the same bug |
| 7 | dlva_tech looks for the unit registry under `game.registries`/`::registries`; M2EX exposes `::units` | Tech unit gating stays off ("unit registry NOT FOUND") | Leave off for the launch test, fix after |
| 8 | dlva_local_names gate uses `::campaign.factionByName` | Regional unit names never applied (the card-image part does run) | Owner: Factions/rosters |
| 9 | dlva_family_names reads turn/year from `::campaign` (-1) | Runs its new-campaign rename on every load; 12-06 log matched 3 of 95 names. Harmless, low value | Owner: Factions |
| 10 | dlva_missions names 3 regions that no longer exist (DLVA8_EA_Northern_Scandinavia_03, DLVA8_Northern_Rockies, DLVA8_Upper_Mackenzie_East_District) | Those regions are skipped | Owner: Cultures + Religions |

## Clean checks
- Compile traps (delete, `base`, forward use, unknown variables) on all 30 modules: only #1.
- Event names: all 7 registered events exist.
- Traits/ancillaries/text (verify_live.py): 0 problems in 11 checks.
- Builds audit: 196 factions, 705 EDU types, 0 bad ownership, 0 bad EDB recruits, 0 missing models, 0 bad strat units. Minor: ship crew model "Peasants" lacks textures for 12 ship units, Monaspa Lancers has no unit_info picture.
- descr_strat: 196 factions match sm_factions, no age over 90, no two army leaders on one tile, all strat units/traits/ancillaries exist.
- descr_caps_ex keeps `sprite_format xml`, `enable_file_toggles true`; max_factions 196.
- Script region names: all valid except #10.
- Staged, not live (confirmed by hash): AI army templates, baptism, careers expansion, newfac4.

## Risk ranking of experimental features
| Feature | Verdict | Why |
|---|---|---|
| 705-unit roster (max ever loaded 552) | Keep, watch first | If startup crashes, roll back with install_chain.py --rollback |
| 196 factions (187 ever reached the map) | Keep, watch | Faction list and AI turn length |
| Faith/culture scripts | Fix (staged) | Dead today; fix turns them on for the first time |
| Titles | Fix (staged) | Dead today |
| 14 new modules (incidents, crown, grain, history, settlements, shocks, trade war, ventures, reserve pilot, homelands, culture depth, faith ways, offices, titles) | Keep, watch log | Pass all static checks; accept/decline cards (raiseEvent) never tested |
| Tech gating | Keep off | Registry bug; enabling it untested would gate every faction's units |
| AI reigns | Keep | Main path works; fix #6 in generator |

## Install (only on Ian's typed approval, game closed)
`py -3.13 install.py --check` / `--install` / `--rollback` (7 modules, backup + receipt + hash verify).

## Launch test
Use work/launch-test-20261208/LAUNCH-TEST-CHECKLIST.md, then `python dlva_logcheck.py`. Extra items for this pass:
1. Startup gets past unit loading (705 types) and the faction list shows 196.
2. Log shows `mod loaded` for all 30 modules, no `MOD FAILED`.
3. After turn 1: `[FAITHS]` council/favour lines and a faith panel that names your faith; titles appear on governors.
4. Console checks: `sq println(::game.religionName(::game.faction(0).religionId))`, `sq println(::Campaign.current().diplomacyWith(0,1).state)`.
5. End two turns; watch AI turn time and any accept/decline card.
