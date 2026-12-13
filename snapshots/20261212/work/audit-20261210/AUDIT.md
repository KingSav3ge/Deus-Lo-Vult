# DLVA live install audit, 2026-12-10

Read-only. Nothing in the install was changed. Install: `Steam\...\mods\Deus_Lo_Vult_Ascendance_Beta_1180` plus the shared `Medieval II Total War\script` folder.

## Live hashes (sha256, first 8)
| File | Hash |
|---|---|
| descr_strat.txt | 6c794f6a (globe map 5d63334c + Factions "globefac") |
| descr_win_conditions.txt | 32ee4d3c |
| map_regions.tga | ac351878 (3400 x 1750) |
| map_heights.hgt | e6946dd0 (6801 x 3501) |
| descr_regions.txt | bef23e99 (unchanged by globe) |
| campaign_script.txt | cc4ec23c |
| export_descr_buildings.txt | 61b29261 (154 trees) |
| export_descr_unit.txt | 5de1a080 (722 types) |
| export_descr_character_traits.txt | bfe8d1eb |
| descr_sm_factions.txt | 2fb0d42a |
| text/english/expanded.txt | 53ef324d |

## Prioritised findings

### Blocker
1. **Nothing installed since 12-09 13:02 local has been launched.** The newest system.log ends 12-09 12:54 local (the 7-turn England test). Untested since then: the 3400 x 1750 globe map (first time the engine sees a 1750-row grid), globefac strat, AI armies v3, reigns v7.6, EBII terrain/careers/units, early-recruit EDB, province admin, small realms, launchfix3, and the new modules dlva_climes, dlva_province, dlva_provinces, dlva_purse plus the grain v4 fix. No static check can prove the map loads. **Recommendation:** a launch test before any further install: new 1180 campaign, end 2-3 turns, save and reload, then send me system.log. map.rwm is absent, so the first load rebuilds it (expect a long load). Old saves are invalid.

### High
2. **Komnenos dead records are over the engine's age cap again.** descr_strat 4844-4850: Ioannis Komnenos 93, Eirini 92, Aleksios Komnenos 120, Eirini Doukas 114. The 12-02 log rejected exactly this ("age(92) is greater than the maximum permitted age(90)", world.cpp). launchfix3 (12-09) set ages by birth year assuming a 120 cap; nothing in the logs supports that. If the cap is still 90, the records are dropped and Manuel's tree breaks again. **Fix (staged by Factions on Ian's go):** cap at 90 and keep birth order with distinct ages (e.g. Aleksios 90, Ioannis 89, Isaakios 88). Confirm in the launch log either way.
3. **96 relocated strip regions still carry their old identity.** The landless regions now on the east strip (Central Asia, Afghanistan, Indus) have the right owners (74 rebels, 18 Qara Khitai, 4 Ghurids, all matching strip_owners.tsv), but:
   - their names are still placeholders from their old homes ("Adelaide Coast / Utkuhiksalik", "Disko Bay", "Sankuru"), along with descr_regions cultures/religions/resources;
   - descr_win_conditions still makes 34 goals of them (Kilwa must hold "Tanzania-Mozambique 04", Norse Greenland "Disko Bay", Brazil 5 regions, Peru/Wanka/Chimor/Cajamarca/Utes);
   - dlva_community_homelands points 7 communities' homes at strip coordinates (an Angolan community's home is now at 3171,1524 in the far north-east), breakaways (19), formables (8: Brazil, Tawantinsuyu groups) and dlva_tech/victories/missions/culture_depth spheres treat them as American/African.
   Not a crash. **Recommendation:** one Factions pass after the launch test: rename the 96 to real 1180 Central Asian places, give them local culture/religion, and drop them from win conditions, homelands, breakaways and formables.

### Medium
4. **dlva_tech RTILE coordinates are pre-globe.** Its first-contact/epidemic check uses old tile positions for 314 American regions and the old contact line x 1956. Checked against the live strat: no Old World stack triggers contact at the start (0 hits), so it's safe for launch, but real Atlantic crossings will fire in the wrong places. Rebuild the table with globe.old_to_new.
5. **Sicily family line broken:** descr_strat 18069 `relative Guglielmo of_Sicily, ...` names a father that doesn't exist (the record is `Guglielmo the_Bad`). The line is rejected, leaving William II detached. One-word fix.
6. **25 faction heirs outside their family trees** (from the 12-09 log: Infante Pedro, Infante Fernando, Renaud, Zengi, Knyaz Vladimir and others). Known, still open.
7. **dlva_local_names uses string `.find()`** (lines 346-347). It's wrapped in try, so it fails silently: card/info images of renamed settlements are never switched. Use `.indexof()`.
8. **campaign_script 44856** `kill_character "Ghazi Qutb_ad-Din"`: the character isn't found (12-09 log). Harmless error line.

### Low / informational (no action for launch)
- Factions agree: 196 in sm_factions = max_factions = strat blocks = list entries (165 playable, 31 nonplayable). All 165 playable have win conditions and picker text, and every faction has a name key. No missing logo files.
- 36 factions start with no settlement and no character (formables, colonies, Mongols/Timurids-style spawns). This is intended and was the same at the 12-08 launch.
- Map: 950 settlements = 950 city pixels; 955 painted regions; 98 descr_regions entries unpainted (identical before the globe map, loaded fine 12-08). Ports 499 (was 540; 41 lost as recorded at install). No stacked armies; 4 watchtowers sit under characters. The whole-map layer audit matches the stage audit exactly (cosmetic: lake shallows, forest on shores, 256 swamp tiles above 1000 m, 366 alpine-below-300 m).
- descr_caps_ex keeps `sprite_format xml`, `enable_file_toggles true`, `fog_of_war_shroud black`.
- Scripts: 36 modules. Quirrel trap scan finds no `base` identifiers and no `delete`. The grain line-41 compile failure from 12-09 is fixed in the live file (grain-v4fix stage = live). The free-variable/forward-use hits are checker false positives (multi-declaration `local a = .., b = ..`). raze_settlement.nut (third-party) uses `.find()` on a string/array at 325/1358-1367 and loaded fine 12-09; watch for errors once a settlement is razed.
- EDB braces balance (10,917 each); no duplicate trees/types/traits/ancillaries; every EDB recruit_pool unit exists in EDU; no unknown Affects/AcquireAncillary. One shared EDU dictionary (Norse_Swordsmen) and 4 duplicate trait level names (vanilla-style), both pre-existing.
- 25 vanilla factions aren't in descr_banners_new.xml (they use the vanilla banner file); 587 descr_character agent gaps (heretic/witch etc.). Both pre-existing.
- map.rwm.pre-combined1 (385 MB) sits in maps/base. It's unused leftover; leave it until the map is confirmed.

## Staged, not installed (and conflicts with live)
| Stage | Built on | State |
|---|---|---|
| claude-castles-20261209 (54 castles) | strat 2dcfc954 (pre-globe) | **STALE**: live strat is now 6c794f6a. Rebuild with castles.py on live after the launch test. |
| claude-castle-recruit-20261209 (58 castle pools, templates c0320e5d) | EDB 61b29261 (still live) + castles strat 8eaefa27 | EDB base still matches, but it's useful only with castles. Install together after the castles rebuild. |
| ai-army-templates stage-v3b | castles strat 8eaefa27 | **STALE**; install_v3b.py refuses. Rebuild after castles + castle-recruit. |
| claude-builds-audit-20261207 (EDB non-owner cleanup, modeldb) | EDB d190dd07 | Superseded: EDB has moved 5 times since. Rebuild or drop. |
| claude-ebii-assets-20261209 (20 minor-people models) | — | Held for EB permission. |
| Logo fix (art handoff) | — | Listed as staged in memory; not re-verified here. |
| Everything else under work\stage* | | Installed (stage = live) or superseded by later installs. Withdrawn: reproject, wincond-fix. |

No stage conflicts with live today except the three stale ones above. The rollback order is unchanged: globefac backup (`claude-faction-placement-20261203/backup-20261209-235608`) first, then the map backup (`claude-globe-20261210/backup-20261209-233825`).

## Recommended order
1. Launch test (blocker 1). Read the log for: map load, the Komnenos age lines, module load list (36 expected).
2. Factions: Komnenos ages + Sicily line + 25 heirs (one strat stage).
3. Factions: identity pass for the 96 strip regions, with win conditions, homelands, breakaways and formables.
4. Rebuild castles, then castle-recruit, then v3b on the live strat, and install as one batch.
5. Tech RTILE rebuild and the local_names `.indexof` fix (small script stage).

## Tools and outputs (this folder)
- tools/audit_live.py (12-03 tool, patched for text/english and missing files) → audit_live.txt
- ../claude-globe-20261210/tools/h/audit.py → map_audit.json
- ../claude-verify-20261208/tools/*_check.py → strat_check/api_check/owner_check/freevar_check/refs_check.txt (api/owner checks skipped: api.d.nut not found locally)
- ../claude-cultures-religions-20261203/tools/quirrel_check.py → quirrel_check.txt
- tools/orphans.py, factions.py, strip.py, dbs.py, stages.py (→ stages.txt), contact.py
