# Codex change audit: live DLVA install, 2026-12-05 21:00Z to 2026-12-07 20:30Z

This audit was read-only. I changed nothing in the install. The full file list (7,821 files with UTC mtime, size and sha256/8) is in `changed_files.txt` in this folder.

## What changed, and who changed it

All times are UTC. Every Codex change has a receipt and a rollback copy in `work\codex-*`.

| When (UTC) | Packet | Live files | Receipt says |
|---|---|---|---|
| 12-06 21:21 | codex-art-text-install (text) | campaign_descriptions, expanded, export_buildings, export_units (text/english) | installed |
| 12-06 21:39 | codex-medallions | script/ui/dlva_ui_compat.nut | installed |
| 12-06 22:06 | codex-art-text-install (art) | 808 TGA unit cards, unit info and symbols | installed |
| 12-07 00:19 | codex-building-garrison-pilot | descr_strat (Canterbury/Kerak), script/modules/dlva_realm.nut, NEW dlva_building_reserve_pilot.nut | installed, runtime_test "not run" |
| 12-07 00:31 | codex-world-garrisons (and Makuria starter) | descr_strat (+1,280 garrison unit lines), EDB | installed |
| 12-07 00:40 / 00:54 | codex-dependency-closure | 6,748 NEW loose files (602 MB) of base-game models, textures, animations and sprites | installed. No existing file was overwritten. |
| 12-07 01:19 to 02:21 | asymmetry / full-rosters / progression / regional | EDB, EDU (recruitment rows) | installed |
| 12-07 01:48 / 02:34 | faction-expansion: 9 community factions | descr_strat, descr_sm_factions, names, descr_names, descr_character, model_strat, banners, sounds_accents, EDU, EDB, win_conditions, strategy/shared.sd.xml, descr_ex (max_factions 187 to 196), modeldb, 72 symbol TGAs | installed |
| 12-07 01:43 to 02:07 | medallion screen-refresh (4 applies, 3 rollbacks) | dlva_00_ui_compat, cultures, faiths, realm, tech, victories, ui/dlva_ui_compat | installed |
| 12-07 13:14 | roster-access-165 | EDB | installed |
| 12-07 13:33 | community homelands | descr_strat (9 ai_labels), EDB, campaign_ai_db_ex (+9 labels), expanded, campaign_descriptions, NEW dlva_community_homelands.nut | installed |

Changes that are not Codex's:
- 12-05 21:03: descr_caps_ex (Claude faction-placement).
- 12-05 21:44: descr_campaign_db.xml, CampaignEditor_upkeep.json and avoid_growth.nut, from the Campaign Editor.
- 12-06 17:10: mtw2.lnt (Campaign Editor).
- 12-06 22:18: preferences keys.dat backups (Claude keybinds).

The one new backup folder is the root `CampaignEditor_backups` (from the editor).

Several Codex packets are staged only and were never applied: Jiroft, world-ownership, opening-forces, religious-war menus and the 1180 event map. The writing-pass stage (`codex-writing-20261205`) was built at 20:14Z against the current live text. None of its 15 files has been applied: all 15 live hashes match its `live_sha256`.

descr_strat chain: f3a1e185 → 6b6656b3 → bfd287cb → a0e88207 → 4c05da0d → 2e6a9bb4 (live). Every step matches a Codex receipt, and nothing was changed outside a receipt.

Last-known hashes:
- Unchanged: map_regions c852610b, EDAN 6719ad60, map_fog e90b2e44.
- EDCT is now cbd9307c. It changed on 12-05 at 19:24Z, before the cutoff, so it is not Codex's.
- Codex changed the .nut files, EDB, names and descr_strat, as listed above.

## Claims against reality

- The Medallion, community-faction, homelands, roster and garrison receipts all match the live hashes.
- **Mismatch:** the garrison-pilot `HANDOFF.md` (00:15Z) says "blocked for native installation… no live files changed". Its `INSTALL-RECEIPT.json` (00:19Z) shows that descr_strat, dlva_realm.nut and a new module were installed, with "runtime_test not run". The handoff was never updated.
- The faction-expansion handoff says Ian authorized each community install. I can't verify that from this machine.
- Codex says every packet was "verified offline". None of the changes has been witnessed in an M2EX campaign (see below).

## Breakage and risks, by severity

1. **HIGH: forbidden `delete` in `script/modules/dlva_building_reserve_pilot.nut` line 123** (`delete e[p.key]`). M2EX rejects the `delete` operator: "Usage of 'delete' operator is forbidden. Use o.$rawdelete". This is the same error that broke the Medallion launchers at 02:04Z, and Codex fixed it only in the Medallion files. The module will fail to compile at campaign start (MOD FAILED). dlva_realm.nut line 475 guards with `in getroottable()`, so Realm survives, but the pilot is dead and the log shows the error. **Fix:** change it to `e.$rawdelete(p.key)`, or roll back the pilot (`codex-building-garrison-pilot-20261207\rollback-20261207T001947Z-c759b0`). If you roll back, rebuild on the live descr_strat, because five later installs sit on top of it.
2. **HIGH (untested): no campaign has loaded since about 02:04Z.** The last launch (12-07 13:39:53Z to 13:40:56Z) reached only the front end and closed cleanly (sprites_close is present). The 01:45Z log was also menu-only, and the 01:50Z attempt failed with "Steam must be running". The campaign scripts load only on the first campaign frame, so these have never run in the engine:
   - the 9 new factions, 196 slots and max_factions 196
   - the 1,280 added garrison units
   - the Medallion refresh
   - the homelands module and the reserve pilot

   **Fix:** run one fresh 1180 campaign and read system.log for MOD FAILED, script errors and a turn end.
3. **MEDIUM: 602 MB of base-game files copied into the mod.** The dependency-closure step added 6,748 files. They are all new paths with no overwrites, so the risk is size and shadowing, not crashes. 12 paths had conflicting donors. M2EX already falls back to the vanilla packs, so most of these files are redundant.
4. **LOW: 4 new EDB data errors** (system.log lines 18696, 18990, 19230, 19238): "Target building level not allowed".
   - Mowachaht and Haida: port to castle_port.
   - Guayabo: hinterland_roads to castle_roads (wooden_castle and castle).

   These are new for the community factions. The 139 ownership warnings were already there before Codex.
5. **LOW: missing ancillary image:** data/ui/ancillaries/wise_man.tga.
6. **Win conditions:** `build_wincond.py`, run into TEMP, gives 54 removed and 65 added lines against live. All the drift comes from ownership changes since the last Claude build, plus 9 blocks Codex added by hand. Codex added only +54 lines and removed none. Every hold_regions and outlive reference resolves. Not broken; regenerate when convenient.

## Checks that passed

- descr_caps_ex has `sprite_format xml` and `enable_file_toggles true`. descr_ex has max_factions 196, matching 196 faction blocks.
- descr_strat:
  - braces balanced
  - 196 factions (165 playable, 31 nonplayable), no duplicate blocks
  - 950 settlements, no duplicate regions
  - 1,120 land army characters, with no two on the same tile
  - every unit type exists in EDU and is owned by its faction
  - all 120 ai_labels exist in the AI database
- Every strat faction is present in descr_sm_factions, descr_names and the win conditions.
- EDB: braces balanced, 152 buildings with no duplicates, all 4,241 recruit_pool units exist.
- EDCT: no ancillary naming outside HasAncType, no duplicate traits.
- These match their pre-Codex state, so they are not regressions:
  - encoding and line endings
  - the duplicate text keys (names 1,751, export_buildings 58, export_units 10, campaign_descriptions 2)
  - the Norse_Swordsmen duplicate dictionary
  - the AI database's 1-tag open/close imbalance
- Every string .txt is UTF-16LE with a BOM, and there are no malformed {KEY} lines.
- The other 8 changed .nut files: brackets balanced, no `delete`, no ::UI, no `base`. The only `.find(` is a guarded registry probe in dlva_tech.nut at line 3655. Claude's nut_lint found nothing.
- Git: Deus-Lo-Vult main is still at 1bce76fa, with no commits since 12-05 and a clean tree. Codex works only in the install and in work\.
- T:\ is mapped, but `T:\Coordination Hub` is not reachable from the shell.

## Addendum (launcher/integration thread, 2026-12-07 22:50Z): redundant base-game copies
I hash-compared each of the 6,506 dependency-closure files against the copy M2EX would load without them: the base `data` folder first, then base packs data_0 to data_4 (unpacked to `D:\DLVA-pack-extract-20261205\base0-4`).
- **6,446 files (584.5 MB) are byte-identical to the base copy**, so removing them changes nothing in game. They are listed in `redundant-assets.txt`.
- **60 files must stay**, because no base copy exists: 52 from ROCSS, 4 from Steam Americas, 2 from Uncompromised and 2 from Steam Crusades. M2EX never reads the Kingdoms packs. They are listed in `kept-assets-not-redundant.txt`.
- None of the "base game" donors differ from base, so there is no hidden content change.
- `wise_man.tga`: the 09:39 log's "Failed to find ancillary image data/ui/ancillaries/wise_man.tga" is already addressed. `export_descr_ancillaries.txt` (edited 18:11 local) now gives `wise_man` the image `academic_scholar.tga`, which exists in `ui/ancillaries`. This needs confirming on the next campaign launch.
Removal staging is left to the "Validate Codex additions to DLVA" thread.
