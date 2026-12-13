#!/bin/bash
# Globe map build: everything from the live files, in order.
set -e
cd "$(dirname "$0")"
L="/c/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
T=tools/h; ST=stage/data/world/maps/campaign/imperial_campaign/descr_strat.txt
rm -rf stage/data
[ -f blockmap.npy ] || py -3.13 tools/make_blocks.py
py -3.13 tools/build_layers.py "$L" stage/data
py -3.13 tools/markers.py "$L" stage/data markers.json
py -3.13 tools/sea_channels.py "$L" stage/data
py -3.13 tools/coast_reconcile.py stage/data markers.json
py -3.13 tools/rivers.py "$L" stage/data
py -3.13 tools/newland_rivers.py stage/data
py -3.13 $T/river_check.py stage/data/world/maps/base/map_regions.tga stage/data/world/maps/base/map_features.tga
cp "$L/world/maps/base/descr_regions.txt" stage/data/world/maps/base/descr_regions.txt
py -3.13 tools/convert_strat.py "$L" stage/data markers.json $ST
py -3.13 tools/fix_objects_river.py stage/data $ST
py -3.13 $T/fix_invalid_objects.py stage/data "$L" | tail -1
py -3.13 $T/refile_objects.py stage/data $ST $ST | tail -1
py -3.13 tools/fix_objects_river.py stage/data $ST
py -3.13 $T/fix_char_tiles.py stage/data $ST $ST | tail -1
py -3.13 $T/open_straits.py stage/data --apply | tail -1
py -3.13 tools/fix_objects_river.py stage/data $ST
py -3.13 tools/fix_final.py stage/data $ST
py -3.13 tools/coast_reconcile.py stage/data markers.json | cut -c1-60
G="/c/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/script/modules"
py -3.13 tools/convert_scripts.py "$L" stage/data "$G" stage/script/modules > scripts_report.txt
py -3.13 tools/ships.py "$L/descr_character.txt" stage/data/descr_character.txt
py -3.13 $T/river_check.py stage/data/world/maps/base/map_regions.tga stage/data/world/maps/base/map_features.tga
py -3.13 $T/audit.py stage/data/world/maps/base $ST audit_stage.json | tail -12
rm -f stage/data/world/maps/base/descr_regions.txt
py -3.13 tools/preview.py stage/data globe-v12.jpg
py -3.13 tools/crop.py "$L" stage/data stage/script/modules
mkdir -p build-data; mv -f stage/data/*.npz stage/data/*.npy stage/data/*.json build-data/ 2>/dev/null || true
py -3.13 tools/make_base.py
py -3.13 tools/strip_table.py
