# Stage: batch 3, 10 more 1180 realms from the CK3 1178 reference, 2026-12-04 (NOT installed)
Rebuilt 2026-12-04 on live strat fee60398 (ownership round + AI v7.3; 64 asc_type ai_labels kept), sm_factions 117a53c8, expanded 2c232285/952414ca. Rebuild: sh tools/rebuild_b3.sh
  build_slots.py <live> stage-slots3/data "Minor3"; move_owners.py stage-slots3/data stage-batch3/data gazetteer/own-moves-b3.txt;
  build_names.py + build_sw.py for the text. 12 files; BASE.json pins live bases. Shallow strat copy: descr_strat.txt (b1636c5e). descr_win_conditions = victory thread stage-b3 (58e891f6).
New factions (all nonplayable, max_factions 157 -> 167; NEW-IDS-B3.txt):
  duklja (Kotor), estonians (Tarbatu, Narva), semigallians (Tervete), prussians (Tvangste), perm (Cherdyn, Ust-Vym),
  mordvins (Moksha, Burtas), damot (Damot), shewa (Hadiya, Bale), manden (Niani, Kouroussa), djenne (Djenne).
Owner move: Koknese -> polotsk (Latgalian stronghold tributary to Polotsk).
16 settlements leave the rebels; 15 rebel generals removed. 167 factions = sm = strat = lists; 954 settlements.
Text: names, EMT keys and picker strengths/weaknesses for the 10 (additive only).
Not used from the CK3 list: Courland, Adal, Sanaag, Najd, Kong, Lobi, Eweland, Oyo, Djolof, Nupe, Baguirmi, Lower Gurma (no DLVA settlement,
no polity in 1180, or founded later); Merv/Wagadu/Kawkaw/Croatia already covered; Siberian Konda/Lanikaz left rebel. CK3 1178 holders of
these duchies are mostly generated names, so leaders come from the families thread (Mihailo III of Duklja is historical, r. to c.1186).
Needs before install: rosters (EDU/EDB/modeldb/cards/local names), logos (FACTION_LOGO_<ID>), families (leaders), and the victory
thread's win builder rerun on this stage (my descr_win_conditions only appends the 10).
Install: tools/install_stage.py stage-batch3/data stage-batch3/BASE.json, or a combined stage as for batch 1.
