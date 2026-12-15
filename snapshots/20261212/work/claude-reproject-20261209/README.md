# WITHDRAWN 2026-12-09

Ian rejected the warped look (22:36Z). Do not install. A true-shape redraw is to follow.

# Map re-projection (staged 2026-12-09)

This stage applies Ian's decisions from 12-09:
- Cut the Americas at the true 110°W meridian, the limit of realistic European reach.
- Make the Atlantic about 35% narrower: 962 to 658 tiles at 38°N, 745 to 442 at 10°N.
- Make Europe, the Mediterranean and the Near East about 30% bigger in both directions (Madrid to Constantinople, 467 to 604 tiles).
- Free 760 columns in the east for new land later.

The warp is separable: one profile for all columns and one for all rows, so nothing shears. It lives in `warp_v6.npz` and `tools/warp.py`.

## What changes (13 files, built from live strat 2dcfc954)
- **Map layers** in world/maps/base: regions, features, ground types, climates, heights (tga + hgt), roughness.
- **Radar maps 1 and 2.**
- **descr_strat:** every character, resource, fort and watchtower coordinate.
- **Three scripts in <game>/script/modules:** breakaway zones, community homeland seats and building-reserve sites.
- **Not changed:** fog and trade routes (they came out byte-identical). descr_regions is untouched, so region ids and names are unchanged.

## Parked regions
The 55 regions west of 110°W (54 settlements) are parked as a placeholder band in the free east strip, with their owners unchanged. They hold:
- Haida, Mowachaht-Yuquot and Musqueam whole;
- 2 Northern Plains towns;
- rebels.

They are temporary. The new eastern land replaces them, and Factions retires or re-uses those slots.

## Checks
- **Rivers:** river_check clean, 654 systems, every one reaching the sea.
- **Strat objects:** fix_char_tiles clean, fix_invalid_objects clean, refile_objects clean. Watchtowers and resources on rivers or sea were moved.
- **Straits:** open_straits found 6 corner-blocked straits and opened them.
- **audit.py against live:** the coast agreement checks are all 0. The differences left are:
  - 2 ports without a shallow dock tile;
  - 14 rivers next to a settlement (live has 2);
  - lake tiles that aren't shallow (5,584 against 3,122 live; this is the Caspian, scaled up);
  - small shifts in the climate checks.
- **Distortion:** Iceland, eastern Brazil and the Greenland coast sit inside the Atlantic squeeze and come out narrower.

## Rebuild and install
- **Rebuild:** `./build.sh`. It runs from the live files and rewrites stage/ and stage/BASE.json.
- **Install** (game closed, Ian's typed approval): `py -3.13 tools/install_stage.py`. It checks the base hashes, backs up and moves map.rwm aside, so the first launch rebuilds the map (expect a long load). It prints a rollback command.

## Knock-on
- The castle stage (work/claude-castles-20261209) has to be rebuilt on the new strat.
- So does the AI templates v3b pre-stage, which needs the castle strat.
- Any later descr_strat install changes the base, so this stage has to be rebuilt after it.
