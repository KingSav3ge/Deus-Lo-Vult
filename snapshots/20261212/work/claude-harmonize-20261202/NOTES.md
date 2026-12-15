# Whole-map harmonizing pass (2026-12-02)

Baseline = live files at 15:30Z: strat 2228053a (with 996 towers), regions d4c5a045, hgt 32ce2f91, heights tga 9df83c16,
features fe0308ff, ground 41561a33, climates 482d6abc. Copies in baseline/.

Tools: tools/audit.py (whole-map checks, per sector), tools/harmonize.py (one sector, chained), tools/preview.py,
tools/install.py (hash guard on baseline, backup, map.rwm aside, receipt; --rollback).
Sectors (audit-baseline-sector.npy): centre = W/C Europe box x2180-2658, image rows 256-684; east = Balkans/Rus/Anatolia/
Levant/Egypt/Persia/Asia; west = Americas + Atlantic; north = Scandinavia/Arctic; south = Maghreb/Sahara/Arabia/Africa.
Chain: baseline -> stage/centre -> east -> west -> north -> south (stage/south = all five).

Fixes: H1 regions-sea tiles that were land in the heights (river channels, straits; 407) lowered to -20 with shallow ground;
H2 inland-water shores: big lakes (>=40 tiles) get an organic open shore band like the sea coast, small lakes only dense->sparse;
H3 23 resources moved off river tiles (one tile, same region); H4 marker rule (0 needed).
Final: strat 5bb9fdac (only 23 resource lines differ), ground faf3ea09, hgt 8a7a40ce, heights tga a872021e. Regions, features,
climates unchanged. check_rivers all zero; ports dock rule, towers, river/marker checks all zero.
Left as real geography: alpine at low height in the Arctic, highland swamps (Bangweulu, Victoria), fertile highlands.
Not done: lower Jordan, W Europe forest density (Ian's call), 115 settlements within 2 tiles of another region (not touching; advisory).
Rebuild after another thread's install: sh tools/rebuild.sh (re-snapshots live, reruns chain + audit; the grep count of non-resource strat changes must be 0).

## Follow-up 2026-12-02 ~16:00Z
- Lower Jordan: already drawn by the lakes river rerun (Galilee port 2946,800 to the Dead Sea at 2949,783). Nothing to do.
- Forest: tools/densify_forest.py on live ground faf3ea09 -> stage2/forest ground 2a55d1cb. France/Low Countries/Germany
  (lon -5..16, lat 43..55.2) dense 2.3% -> 11.8% of land, sparse 21.0% -> 11.4%; total forest unchanged (deep sparse cores only,
  >5 nodes from water, >6 from markers, off rivers). Install: python tools/install.py stage2/forest --base base2 --files map_ground_types.tga
