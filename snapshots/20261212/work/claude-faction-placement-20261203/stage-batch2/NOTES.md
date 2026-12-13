# Stage: batch 2, 42 Minor factions, 2026-12-03 (NOT installed)

Built on live after the combined batch-1 install and the assess list fix (strat bc9ce845, sm_factions 2baca60f after the faith install):
    python tools/build_slots.py <live data> stage-batch2/data "Minor"
10 files, BASE.json pins live bases. Strat bc9ce845 (after the families Austria fix) -> 58f0a3d9. sm_factions 2baca60f -> 117a53c8. max_factions 115 -> 157.

- 42 new slots from gazetteer/new-factions-1180.txt (NEW-IDS-B2.txt lists id, seat, culture, religion, donor template).
- All 42 appended to descr_strat's nonplayable list (each of the 157 factions is in exactly one list).
- 50 settlements move: 48 rebel, plus Armagh (ireland -> cenel_neogain; Sligo becomes Ireland's capital, the royals already stand there)
  and Sinjar (zengids_mosul -> sinjar). Generic generals in those two towns move with them (units: Peasants; ME Peasants x2).
  Rebel generals on the rebel towns are removed.
- Etowah, Moundville and Santarem use mesoamerican culture like Cahokia and Marajoara, with religion spirit.
- Faith keys from the faith install: shia (Uyunids, Uyunids of Qatif, Hamdanids), ibadi (Nabhani), african (Soso, Kano, Ife, Benin, Daju),
  spirit (Etowah, Moundville, Santarem), sun (Mesoamerican minors); the rest catholic/orthodox/islam.
- Klagenfurt, Mons and Sanaa were empire-trim rebels; they now go to Carinthia, Hainaut and the Hamdanids as the registry says.
- Verified: 157 factions in sm_factions = strat = lists; 954 settlements; 0 orphan army lines; every clone (descr_character,
  model_strat, banners, accents, names pool, win conditions, AI personality) matches its template's count.
- Fixed in build_slots: a template block at the end of descr_sm_factions (no ;;;; after it) used to swallow the rest of the file.

Must install together with rosters (EDU ownership incl. Peasants/ME Peasants, EDB recruit pools, modeldb, cards, local names),
logos (FACTION_LOGO_<ID> / SMALL_ for the 42) and families (leaders; new factions have none except the two moved generals).
Launch test of batch 1 (115 factions) first; 157 is untested on M2EX.
Install: python tools/install_combined.py on a combined stage, as for batch 1.

Shallow copy of the strat at stage root: descr_strat.txt. Rebuilt on bc9ce845 (Austria fix) 2026-12-03.
