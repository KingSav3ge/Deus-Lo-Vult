# Victory-conditions parse stop (12-08 log, world.cpp 3145)

The log says `descr_win_conditions.txt: stopped parsing before EOF (unrecognised faction or malformed entry)`.

The win file itself is valid. All 195 blocks, regions and outlive targets check out against descr_sm_factions, descr_regions and descr_strat, so it needs no rebuild.

The real cause is in descr_strat. The nine Codex community factions (upemba, mowachaht_yuquot, igbo_ukwu, ntusi, haida, musqueam, aztalan, guayabo, upper_xingu) were appended after the faction_relationships diplomacy section. The engine stops reading faction blocks there, so the nine never spawned: their villages (Kuhikugu and the rest) went to the rebels. The win file then reached `upemba_communities`, a faction the campaign didn't have, and stopped. The error first appears after the 12-06 community waves; the 12-06 18:31 log has no such error.

Fix (staged): move those nine blocks, unchanged, ahead of the diplomacy section. The line multiset is identical. Built on strat 8e4508c1 -> cfb59fa4.

Build: `py -3.13 tools/build_fix.py`. Install (game closed): `py -3.13 tools/install_fix.py [--dry]`.

**WITHDRAWN 12-09 02:20Z:** Factions folded the same block move into its "install Byzantium" stage. Do not install this one.
