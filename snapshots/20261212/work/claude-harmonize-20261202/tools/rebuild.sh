#!/bin/sh
# Re-snapshot the live files as baseline and rerun the whole chain (use when another thread changed descr_strat or maps).
set -e
cd "$(dirname "$0")/.."
L="/c/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps"
cp "$L"/base/map_regions.tga "$L"/base/map_heights.hgt "$L"/base/map_heights.tga "$L"/base/map_features.tga "$L"/base/map_ground_types.tga "$L"/base/map_climates.tga "$L"/base/descr_regions.txt baseline/
cp "$L/campaign/imperial_campaign/descr_strat.txt" baseline/
prev=baseline
for s in centre east west north south; do python tools/harmonize.py $prev stage/$s $s audit-baseline-sector.npy >/dev/null; prev=stage/$s; done
python tools/audit.py stage/south stage/south/descr_strat.txt audit-final.json
diff baseline/descr_strat.txt stage/south/descr_strat.txt | grep '^>' | grep -vc resource || true
sha256sum stage/south/* | cut -c1-8,65-
