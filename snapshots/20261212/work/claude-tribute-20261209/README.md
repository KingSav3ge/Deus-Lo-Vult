# Vassal tribute fix (12-09 launch test)

Symptom: England's treasury went from 10,000 to over 50,000 by turn 3.

Cause: the starting vassals (my 12-05 install_vassals.py) began with 3,000 to 10,000 florins each. The engine's protectorate tribute paid most of those purses to the overlord within the first turns. Ireland, with one town, paid England 7,681 on turn 1, and England's seven vassals held 53,000 between them. The engine's own finance estimate (35k income against 10k upkeep) includes that tribute. England's actual net was about 13k a turn, of which roughly 7k was tribute.

Fix (staged): only the `denari` line of the 44 vassals changes. Each now starts with 1,500 plus 500 per town beyond the first, capped at 4,000 and never above its old figure. England's vassals drop from 53,000 to 14,000, and the Empire's from 75,000 to 23,500 (see TREASURIES.txt). Ongoing tribute is then bounded by what the vassals earn.

Not changed: vassal links (Factions owns them), independent factions' treasuries, settlement mechanics, and the realm inflation thresholds (inflation starts at 50,000).

Build on live: `py -3.13 tools/build_tribute.py`. Install (game closed): `py -3.13 tools/install_tribute.py [--dry]`. The stage was built on strat 6024a54a; install_tribute.py refuses if the strat moved, so rebuild first and must be rebuilt if the strat moves.
