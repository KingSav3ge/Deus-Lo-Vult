# Stage: owner moves (descr_strat only), 2026-12-03

Built by `python tools/move_owners.py <live data> stage-owners/data gazetteer/own-moves-1180.txt gazetteer/americas-clusters.txt`
on live strat 2c068637 -> 7fb7256a. 45 settlements move out of the rebel section; MOVES.json lists each one.

- 8 gazetteer Tier 1 moves: Targoviste, Orhei, Ltava, Turla -> cumans; Maris, Butana, Wad Medani -> makuria; Tabriz -> persians (Eldiguzids).
- 37 Americas homeland-cluster moves (gazetteer/americas-clusters.txt), hand-corrected for culture.
- Each moved block is appended after the faction's last settlement, so capitals do not change.
- Rebel generals standing on a moved settlement are removed with their armies (68 characters). New owners start those towns ungarrisoned,
  as Khiva and Hazarasp did before. 0 orphan army/unit lines; 954 settlements kept.

Install (game closed, Ian's typed approval only): `python tools/install_stage.py stage-owners/data stage-owners/BASE.json`
Must be rebuilt (rerun the command) if live strat changes first, e.g. a families or harmonize install.
