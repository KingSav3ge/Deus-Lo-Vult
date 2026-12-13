# Batch 4: EU5 carve-outs + Andes + Castile y Leon (2026-12-04, Ian "Do the carve outs and the others")
REQUIRES map stage11 ("install seats") installed first: base hashes for descr_strat c0c26d7f and campaign_script 4b7dba23 are stage11's.
If live moves (AI v7.4 etc.), rebuild: OVERLAY= sh tools/rebuild_b4.sh, redo logos, reassemble, re-hash.
New factions (175 slots, max_factions 175), all nonplayable for now:
  champagne (Troyes, from france; Henri I the Liberal 53)      burgundy (Dijon, from france; Hugues III 38)
  savoy (Turin, from HRE; Humbert III 44)                      montferrat (Casale, from lombard_league; Guglielmo V 65, heir Corrado 34)
  brandenburg (Brandenburg an der Havel, from HRE; Otto I 52, heir Otto II 33)
  wanka (Hatun Xauxa; Huaman, invented)  cajamarca (Cajamarca; Cuismanco, legendary name)  chimor (Chan Chan; Guacricaur, Chimu king list)
Castile y Leon: leon's 4 settlements, characters and family move into castile (Fernando II linked as Alfonso VIII's uncle via
Alfonso VII/Sancho III records); leon keeps its sm_factions slot but has no strat section and is in no list (like a future emergent
faction); castile shows "Castile y Leon"; set_ai_personality leon removed.
Rosters: champagne/burgundy = France minus Scots Guard/holk; savoy/montferrat = Sicily minus Norman/Saracen/fleet + Crossbowmen, Spear
Militia (EDB lines from sicily+HRE); brandenburg = HRE; Andes = Muisca generic set. Cards: install_cards_b4.py <mod> CARD-PLAN-B4.json
(423 files; no card for Aventurier, Sword and Buckler Men, 2 DLVA leon units). Logos: hue-shifted placeholders.
Win conditions: victory thread builder (174 factions). Stacks: fix_stacks folded 5 captains, stepped out Corrado and Otto II.
Pending from other threads: AI personalities/labels (ai_labels are the templates'), vassal ties (Mod Features).
Install: python tools/install_combined.py stage-combined4 stage-combined4-BASE.json ; then tools/rosters_b4/install_cards_b4.py.
