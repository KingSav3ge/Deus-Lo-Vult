# Stage: batch 1 new factions + owner moves, 2026-12-03

Built on live (BASE.json: strat 2c068637, sm_factions 438c9523, ...) by
    python tools/build_slots.py <live data> stage-slots1/data "Major,Strong Minor"
    python tools/move_owners.py stage-slots1/data stage-batch1/data gazetteer/own-moves-1180.txt gazetteer/americas-clusters.txt
(then the non-strat slot files copied over). Strat 2c068637 -> c2d5404d. 10 files.

What it does
- 22 new faction slots (6 Major, 16 Strong Minor) from gazetteer/new-factions-1180.txt, cloned from a same-culture template
  (descr_sm_factions without horde lines, custom battle off, own colour, logo_index FACTION_LOGO_<ID> from the rosters thread's logo stage;
  descr_character, descr_model_strat, banners, voice accents, placeholder descr_names pool, win conditions, AI personality).
- descr_ex.txt max_factions 93 -> 115 (one per descr_sm_factions entry).
- 50 settlements move into the new sections: 40 rebel, plus Chernigov/Novgorod-Seversky/Kursk (kyiv), Ryazan/Murom (vladimir),
  Szczecin (poland), Cashel and Tralee (ireland). Generic generals in those towns move with them; Ireland's named characters
  (Conchobhar Maenmaige, Cathal Crobhdhearg, Domhnall Ua Briain) go to Sligo for the families thread to place. Rebel generals on rebel towns are removed.
- Plus the 45 owner moves of stage-owners (8 gazetteer + 37 Americas clusters).
- Verified: 115 strat faction sections, 954 settlements, 0 orphan army/unit lines.

Must install together with: the rosters thread's batch-1 rosters (EDU/EDB/modeldb/cards) and faction-logo stage (logo sprites),
and the families thread's leaders for the 22 factions. New factions have no leader until then. Then launch test:
load, first end turn, save and reload, diplomacy screen.
Install: python tools/install_stage.py stage-batch1/data stage-batch1/BASE.json  (moves map.rwm aside; strat is under world/maps)
