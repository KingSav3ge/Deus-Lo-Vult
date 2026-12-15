#!/bin/sh
# Rebuild the 8 dormant breakaway slots on LIVE. usage: sh tools/rebuild_dormant.sh  (from the work dir) -> stage-dorm/ (game-root layout)
set -e
G="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War"; MD="$G/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
SC=${SC:-/c/Users/ian_c/AppData/Local/Temp/claude/dorm}; V=$SC/V/data; C=world/maps/campaign/imperial_campaign
rm -rf $SC; mkdir -p $V/text/english $V/$C $V/unit_models
( cd "$MD"; cp *.txt *.xml $V/; cp text/expanded.txt text/campaign_descriptions.txt text/imperial_campaign_regions_and_settlement_names.txt $V/text/
  cp text/english/expanded.txt text/english/campaign_descriptions.txt text/english/imperial_campaign_regions_and_settlement_names.txt $V/text/english/
  cp $C/*.txt $V/$C/; cp unit_models/battle_models.modeldb $V/unit_models/ )
Vm=$(cygpath -m $V)
rm -rf stage-dormant; python tools/build_dormant.py "$Vm" stage-dormant/data | head -1; python tools/dormant_names.py stage-dormant/data/descr_names.txt
cp -r stage-dormant/data/* $V/
export GROOT="$G" MDATA="$Vm" EDU="$Vm/export_descr_unit.txt"; rm -rf stage-rosters-dm; ( cd tools/rosters_dm && python build_b4.py x ../../stage-rosters-dm/stage | tail -1 )
cp stage-rosters-dm/stage/data/export_descr_unit.txt stage-rosters-dm/stage/data/export_descr_buildings.txt $V/; cp stage-rosters-dm/stage/data/unit_models/battle_models.modeldb $V/unit_models/
rm -rf stage-n6 stage-text6; python tools/build_names.py "$Vm" stage-n6/data >/dev/null; python tools/build_sw.py stage-n6/data stage-text6/data >/dev/null
cp stage-n6/data/text/campaign_descriptions.txt stage-text6/data/text/; cp stage-n6/data/text/english/campaign_descriptions.txt stage-text6/data/text/english/
B=stage-dorm/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data; rm -rf stage-dorm; mkdir -p $B/unit_models
cp -r stage-dormant/data/* $B/; cp -r stage-text6/data/text $B/
cp stage-rosters-dm/stage/data/export_descr_unit.txt stage-rosters-dm/stage/data/export_descr_buildings.txt $B/; cp stage-rosters-dm/stage/data/unit_models/battle_models.modeldb $B/unit_models/

UI="$MD/ui"; rm -rf logos-dorm; python tools/rosters_dm/add_logos_b4.py "$UI" "$UI/southern_european/interface" logos-dorm >/dev/null; mkdir -p $B/ui; cp logos-dorm/* $B/ui/
# win conditions: Mod Features' builder on a copy whose vassal list = the LIVE strat's links (so only the 8 new blocks change)
python tools/dormant_win_rows.py; python tools/dormant_cards.py "$MD/export_descr_unit.txt"
# win conditions: Mod Features' builder IN PLACE (vassal-aware; its table carries the dormant rows)
grep -v "^#" formables/dormant-wincond-rows.txt | while IFS= read -r r; do grep -q "^${r%%|*}|" ../claude-wincond-20261203/wincond-1180.txt || echo "MISSING win row ${r%%|*}"; done
( cd ../claude-wincond-20261203 && python tools/build_wincond.py "$(cygpath -m $SC)/win.txt" "$MD" "$(cygpath -m $OLDPWD/$B)" | tail -1 ); cp $SC/win.txt $B/$C/descr_win_conditions.txt
python tools/mkbase_combined.py stage-dorm | tail -1
echo built stage-dorm
cp tools/dorm_notes.md stage-dorm/NOTES.md
