#!/bin/sh
# Rebuild batch 4 (EU5 carve-outs + Andes + Castile y Leon) on LIVE (+ optional OVERLAY data dir of a not-yet-installed stage).
# usage: OVERLAY=<stage data dir or empty> sh tools/rebuild_b4.sh      (run from the work dir; writes stage-batch4 + stage-combined4)
set -e
G="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War"; MD="$G/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
SC=${SC:-/c/Users/ian_c/AppData/Local/Temp/claude/b4}; V=$SC/V/data; C=world/maps/campaign/imperial_campaign
rm -rf $SC/V $SC/V2 $SC/fs $SC/wc; mkdir -p $V/text/english $V/world/maps/base $V/$C $V/unit_models
( cd "$MD"; cp *.txt *.xml $V/; cp text/expanded.txt text/campaign_descriptions.txt text/imperial_campaign_regions_and_settlement_names.txt $V/text/
  cp text/english/expanded.txt text/english/campaign_descriptions.txt text/english/imperial_campaign_regions_and_settlement_names.txt $V/text/english/
  cp world/maps/base/descr_regions.txt world/maps/base/map_regions.tga world/maps/base/map_ground_types.tga world/maps/base/map_features.tga world/maps/base/map_heights.hgt $V/world/maps/base/
  cp $C/*.txt $V/$C/; cp unit_models/battle_models.modeldb $V/unit_models/ )
[ -n "$OVERLAY" ] && cp -r "$OVERLAY"/* $V/
Vm=$(cygpath -m $V)
python tools/diplo_block.py cut "$Vm/$C/descr_strat.txt" "$(cygpath -m $SC)/diplo.txt"
python tools/audit.py "$Vm" settlements-live.csv >/dev/null; python tools/named_csv.py "$Vm"
rm -rf stage-slots4; python tools/build_slots.py "$Vm" stage-slots4/data "Minor4" | head -1; python tools/b4_families.py stage-slots4/data
export GROOT="$G" MDATA="$Vm" EDU="$Vm/export_descr_unit.txt"; rm -rf stage-rosters4; ( cd tools/rosters_b4 && python build_b4.py x ../../stage-rosters4/stage | tail -9 )
mkdir -p $SC/V2/data/world/maps/campaign; cp -r $V/world/maps/base $SC/V2/data/world/maps/; cp -r $V/$C $SC/V2/data/world/maps/campaign/; cp stage-slots4/data/$C/descr_strat.txt $SC/V2/data/$C/
python ../claude-launch-fixes-20261204/tools/fix_stacks.py "$(cygpath -m $SC/V2/data)" "$(cygpath -m $SC/fs/data)" | head -1
rm -rf stage-n5 stage-text5; python tools/build_names.py "$Vm" stage-n5/data >/dev/null; python tools/build_sw.py stage-n5/data stage-text5/data >/dev/null
cp stage-n5/data/text/campaign_descriptions.txt stage-text5/data/text/; cp stage-n5/data/text/english/campaign_descriptions.txt stage-text5/data/text/english/
B=stage-batch4/data; rm -rf stage-batch4; mkdir -p $B/unit_models; cp -r stage-slots4/data/* $B/; cp $SC/fs/data/$C/descr_strat.txt $B/$C/; cp -r stage-text5/data/text $B/
cp stage-rosters4/stage/data/export_descr_unit.txt stage-rosters4/stage/data/export_descr_buildings.txt $B/; cp stage-rosters4/stage/data/unit_models/battle_models.modeldb $B/unit_models/
python tools/diplo_block.py put $B/$C/descr_strat.txt "$(cygpath -m $SC)/diplo.txt"
python - $B/$C/campaign_script.txt <<'PY'
import sys,re; p=sys.argv[1]; t=open(p,'rb').read().decode('latin-1'); open(p,'wb').write(re.sub(r'(?m)^set_ai_personality leon \w+\r?\n','',t).encode('latin-1'))
PY
( cd ../claude-wincond-20261203 && python tools/build_wincond.py "$(cygpath -m $SC)/win4.txt" "$Vm" "$(cygpath -m $OLDPWD/$B)" | tail -1 )   # run IN PLACE: the builder reads its own vassal data
cp $SC/win4.txt $B/$C/descr_win_conditions.txt
python tools/validate_b4.py $B/$C/descr_strat.txt $B/export_descr_unit.txt $B/descr_names.txt | grep -v " slave " || true
echo "logos: python tools/rosters_b4/add_logos_b4.py <live ui> <live ui>/southern_european/interface logos-stage4 ; then assemble stage-combined4 (see stage-combined4/NOTES.md)"
