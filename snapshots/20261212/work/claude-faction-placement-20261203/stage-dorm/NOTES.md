# stage-dorm: 12 dormant slots (8 breakaway states + 4 colony vassals; colonial chain owned by Mod Features)
usa, mexico, brazil, gran_colombia, central_america, haiti, new_spain, peru, north_america_colony, west_indies_colony, new_granada, brazil_colony
- descr_sm_factions entries (donors england / castile / portugal / france); usa protestant, rest catholic; max_factions 175 -> 187
- descr_strat: `faction X, balanced smith` + donor ai_label + dead_until_resurrected + denari 10000; no land/characters; nonplayable
- EDU/EDB/modeldb: NE Late Bodyguard, Musketeers, Arquebusiers, Pike Militia, Town Militia, Conquistadores
- descr_names: donor pools + founding generals; names/descriptions text; placeholder logos (shared page 512x256 -> 512x512)
- win conditions: 12 new blocks only (builder run on a copy with the LIVE vassal set)
- after install: python tools/rosters_dm/install_cards_b4.py <mod> CARD-PLAN-DORM.json (no Conquistadores card exists)
Rebuild: sh tools/rebuild_dormant.sh ; install: python tools/install_combined.py stage-dorm stage-dorm-BASE.json
