#!/bin/sh
# Launch fix 12-05 on LIVE: records->named (+fix_stacks), chernihiv duplicate captain, family_names .find -> .indexof
set -e
G="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War"; MD="$G/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"; C=world/maps/campaign/imperial_campaign
SC=/c/Users/ian_c/AppData/Local/Temp/claude/lf1; rm -rf $SC; mkdir -p $SC/V/data/world/maps/campaign $SC/V/data/world/maps/base
cp "$MD"/world/maps/base/descr_regions.txt "$MD"/world/maps/base/map_regions.tga "$MD"/world/maps/base/map_ground_types.tga "$MD"/world/maps/base/map_features.tga "$MD"/world/maps/base/map_heights.hgt $SC/V/data/world/maps/base/
cp -r "$MD/$C" $SC/V/data/world/maps/campaign/
V=$(cygpath -m $SC/V/data)
python tools/diplo_block.py cut "$V/$C/descr_strat.txt" "$(cygpath -m $SC)/diplo.txt"
python tools/records_to_named.py "$V/$C/descr_strat.txt" "$V/$C/descr_strat.txt"
python ../claude-launch-fixes-20261204/tools/fix_stacks.py "$V" "$(cygpath -m $SC)/fs/data" | head -1
B=stage-launchfix1/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-launchfix1; mkdir -p $B/$C stage-launchfix1/script/modules
cp $SC/fs/data/$C/descr_strat.txt $B/$C/; python tools/diplo_block.py put $B/$C/descr_strat.txt "$(cygpath -m $SC)/diplo.txt"
sed 's/\bl\.find(/l.indexof(/g' "$G/script/modules/dlva_family_names.nut" > stage-launchfix1/script/modules/dlva_family_names.nut
python tools/mkbase_combined.py stage-launchfix1 | tail -1
