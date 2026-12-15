# Battle-side check of the 705-unit roster, 12-09 (STAGED, not installed)

Inputs: live EDU d5568dc2, modeldb 8f182137, mod/base/M2EX packs. Tools: check.py (read-only), build.py, install.py.

## Checked with no gaps
- All 996 modeldb models parse.
- Every soldier, officer and armour-upgrade model of every record exists.
- Mount names exist in descr_mount, and their models exist.
- Each unit's model has the mount type it needs. Camel units use Horse, as vanilla camel_gunners does.
- Every primary and secondary skeleton and weapon name exists in descr_skeleton.
- Missile units with a melee secondary all have a second skeleton.
- Projectiles, engines, animals and ships all resolve.
- Soldier counts are within 1-100.
- Every mesh file exists.
- The 12-09 system.log has no battle-model errors. No battle was fought in that session, so those paths are untested in game.

## Would likely crash in battle: 9 texture paths to files that exist nowhere (all fixed)

| Model | Faction(s) | Missing file | Repointed to |
|---|---|---|---|
| latin_handgunners | knights_templar | ...halfplate_knights_templar | halfplate_cruzad |
| eastern_captain_early_flag | georgia | final general_timurids_Early, timurids_norm_Early | the georgia_Early pair |
| dismounted_mailed_knights | poland | Final Kite_poland diff/norm | the Final Kite_hre pair |
| druzhina | slave, poland, pomerania | rus_equipment_advans_reb | rus_equipment_advans_kiy |
| afarrr_camel_spearmens_ug1 | merc | ME_burmous_mali | ME_burmous_mercs |

## Could crash or look wrong (fixed)
- 19 records' models had owning factions with no texture entry and no merc fallback. For example: Coyote_Priests for 6 Native factions, northern_general for 10 colonies, Eastern_general for Kilwa, Noble_Inf for the Baltic peoples, and Dismounted_Light_Lancers_ug1 for Cumans.
- I added 31 entries copied from the closest faction in the same model, using builds-audit modeldb_fix: same culture first.

## Only looks wrong (left as is, or partly fixed)
- **164 owner/model pairs use the model's merc texture.** The builds audit treats this as valid.
- **129 sprites (.spr) are missing.** These only affect the far-distance sprite. DLV 6.0 references the same missing sprites (for example hedjaz_Tuareg_Camel_Spearmens) and played fine. Where the same model had an existing sprite I repointed to it (37); the other 92 have no existing sprite in their model and are left.

## Not mine, seen in the log
- campaign_script lines 189-190 call set_ai_personality on upemba_communities and igbo_ukwu_communities, and the game reports both factions not found. These are fatal-class asserts.
- 70 descr_strat script errors and 30 world.cpp asserts.
- Strat-map symbol .cas files are out of sync (warnings).

## Install
`py -3.13 install.py` (with `--check` or `--rollback`). It rebuilds on the live modeldb, verifies that only the planned entries changed and that the battle check finds no crash items, then backs up and verifies the hash. Only battle_models.modeldb is replaced.
