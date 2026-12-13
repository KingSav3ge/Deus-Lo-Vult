# Rosters, cards, names and logos for batch 3 (10 Minor3 factions, 2026-12-04) - STAGED, NOT INSTALLED
Ids from placement's stage-batch3 (NEW-IDS-B3.txt, descr_sm_factions 3846094b). Installs with placement's batch-3 install.
M = mod folder (...\mods\Deus_Lo_Vult_Ascendance_Beta_1180), G = game folder (...\Medieval II Total War).

| File | Live base | Staged | Change |
|---|---|---|---|
| M\data\export_descr_unit.txt | 861bd21b | 88ebfdea | ownership lines only |
| M\data\export_descr_buildings.txt | 92f0c8c7 | e1552ce0 | ids appended to donors' existing recruit lines (no new buildings/trees); 55 faith twin lines (manden, damot: african); +2 grants (shewa Muslim Swordsmen, damot Sudanese Javelinmen). Only recruit_pool lines differ from live |
| M\data\unit_models\battle_models.modeldb | bc6dc4b8 | 484ee402 | texture entries for the 10. BUILT ON the staged texture fix 672fde6d (roster-fixes-20261204/textures), so it includes that fix too |
| G\script\modules\dlva_local_names.nut | 0f74464f | 1fd1abad | 10 more local-name tables (166) |
| M\data\ui\strategy.sd.xml, shared.sd.xml, stratpage_dlva_01.tga, sharedpage_dlva_01.tga | 53da4406 / c1015ecf / 1b4b35c6 / e3548cc6 | logos-stage: 8a02b00c / 8536c103 / 3d262a17 / 11eafa62 | FACTION_LOGO_<ID> + SMALL_ for the 10 (hue-shifted placeholders). Big page grows to 1024x1024 (it was full) |
| M\data\ui\<7 cultures>\interface\{stratpage_dlva_01.tga, sharedpage_dlva_01.tga} | live | same two TGAs | copy into eastern_european, greek, mesoamerican, middle_eastern, northern_european, southern_european, nativeindian |
| M\data\ui\units\<id>\ | - | at install | 182 cards: tools\install_cards_b3.py "<M>" CARD-PLAN-B3.json [--dry-run] (never overwrites; receipt = rollback) |
All 167 logo_index/small_logo_index values in placement's descr_sm_factions resolve against the staged XML. Rollback: backup-live\.

## Rosters (donor -> factions)
- serbia without the crusader orders -> duklja
- lithuania without late/court/gunpowder units -> estonians, semigallians, prussians; same without ships -> perm, mordvins
- zagwe without desert/camel units, + Sudanese Javelinmen -> damot; + Muslim Swordsmen -> shewa
- ghana (Saharan set) -> manden, djenne
Local names: Estonian and Semigallian forms (Metsavahid / Mezsargi "forest wardens" from the CK3 metsanvartija idea), Prussian Witings,
Permian/Mordvin descriptive names, Damot/Shewa (Hadiya) and Mande/Djenne place forms; Mande Uplanders and Mande Horsemen (CK3 Guinean
uplanders / Sahel horsemen). Several are invented descriptive forms, not attested unit names.
No strat armies exist yet for the 10: if families adds generals/units, check them against EDU 88ebfdea (bodyguards: Greek Bodyguard
for duklja, Lit Bodyguard for the Baltic/Finnic five, ME Bodyguard for the four African ids).

## Rebuild if live changes before install (e.g. the faiths temple patch)
python tools\build_b3.py <folder with live data\ and script\> out ; python tools\faith_fix_b3.py out\data\export_descr_buildings.txt ;
python tools\fix_religion_tests.py <edb> <edb2> ; python tools\extra_lines_b3.py <edb2>. Logos: tools\add_logos_b3.py <live data\ui> <southern_european\interface> out.
