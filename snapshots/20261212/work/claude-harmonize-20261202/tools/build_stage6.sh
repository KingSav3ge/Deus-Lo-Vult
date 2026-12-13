#!/bin/bash
# Stage6 = EU5 balance: restore stage6/restore.txt, then merge per plan, to 950 settlements. usage: bash tools/build_stage6.sh
set -e
cd "$(dirname "$0")/.."
D="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
C=world/maps/campaign/imperial_campaign; Bm=world/maps/base
S=stage6; rm -rf $S/r $S/ov $S/m $S/a $S/data $S/full $S/v
# 1 restore on live
python tools/restore_regions.py "$D" backup-20261202-211403/data merge2/PLAN.json $S/restore.txt $S/r > $S/restore.log
python -c "import json;r=json.load(open('$S/r/RESTORE.json'));print('restored',len(r['restored']),'skipped',r['skipped'])"
# overlay: live + restore output
mkdir -p $S/ov/$Bm $S/ov/$C
cp "$D/$Bm/"{map_regions.tga,map_ground_types.tga,descr_regions.txt,map_features.tga,map_heights.hgt,map_climates.tga} $S/ov/$Bm/
cp "$D/$C/"{descr_strat.txt,campaign_script.txt,descr_win_conditions.txt,descr_regions_and_settlement_name_lookup.txt} $S/ov/$C/
cp "$D/export_descr_buildings.txt" $S/ov/
cp $S/r/$Bm/* $S/ov/$Bm/; cp $S/r/$C/* $S/ov/$C/; cp $S/r/RESTORE.json $S/ov/
python tools/stage5_fixups.py "$D" $S/ov
# 2 plan merges on the overlay
python tools/live_adjacency.py $S/ov $S/adj.json
N=$(python -c "import json;print(len(json.load(open('$S/adj.json'))['owner']))")
python tools/plan_stage6.py $S/adj.json $S/merges_hand.txt $N 950 $S/PLAN.json
python tools/inventory.py $S/ov $S/inv.json > /dev/null
KEEP_CHARS=1 python tools/build_merge.py $S/ov $S/inv.json $S/PLAN.json $S/m > $S/merge.log
python tools/adapt_merge.py $S/ov $S/m $S/inv.json $S/PLAN.json $S/a > $S/adapt.log
# 3 assemble data dir (changed files only)
mkdir -p $S/data/$Bm $S/data/$C
for f in $Bm/map_regions.tga $Bm/map_ground_types.tga $Bm/descr_regions.txt $C/descr_strat.txt $C/campaign_script.txt $C/descr_win_conditions.txt $C/descr_regions_and_settlement_name_lookup.txt; do
  if [ -f $S/a/$f ]; then cp $S/a/$f $S/data/$f; elif [ -f $S/m/$f ]; then cp $S/m/$f $S/data/$f; else cp $S/ov/$f $S/data/$f; fi
done
# 4 towers and sight
mkdir -p $S/full/$Bm $S/full/$C
cp $S/ov/$Bm/{map_features.tga,map_heights.hgt} $S/full/$Bm/; cp $S/data/$Bm/* $S/full/$Bm/; cp $S/data/$C/descr_strat.txt $S/full/$C/
python tools/fix_invalid_objects.py $S/full "$D"
python -c "
import json;r=json.load(open('$S/r/RESTORE.json'));p=json.load(open('$S/PLAN.json'));s=set()
for x in r['restored']: s|={x['region'],x['keeper']}
for m in p['merges']: s.add(m['keeper'])
open('$S/touched.txt','w').write(' '.join(sorted(s)))"
python tools/region_sight.py $S/full "$D" --fill --only $S/touched.txt --own 0.75 --border 0.75 --per 150 --space 6
cp $S/full/$C/descr_strat.txt $S/data/$C/descr_strat.txt
# 5 checks
mkdir -p $S/v/$Bm $S/v/$C; cp "$D/$Bm/"* $S/v/$Bm/; cp $S/ov/$Bm/* $S/v/$Bm/; cp $S/data/$Bm/* $S/v/$Bm/; cp $S/data/$C/* $S/v/$C/; cp "$D/export_descr_buildings.txt" $S/v/
python tools/validate_merge.py $S/v "$D" | tail -6
python tools/audit.py $S/v/$Bm $S/data/$C/descr_strat.txt $S/audit.json | tail -12
python - "$D" <<'EOF'
import json,hashlib,sys,os
D=sys.argv[1];h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
files=['/world/maps/base/map_regions.tga','/world/maps/base/map_ground_types.tga','/world/maps/base/descr_regions.txt','/world/maps/campaign/imperial_campaign/descr_regions_and_settlement_name_lookup.txt','/world/maps/campaign/imperial_campaign/descr_strat.txt','/world/maps/campaign/imperial_campaign/campaign_script.txt','/world/maps/campaign/imperial_campaign/descr_win_conditions.txt']
files=[f for f in files if h(D+f)!=h('stage6/data'+f)]
for f in os.listdir('stage6/data') if False else []: pass
json.dump({'base':{f:h(D+f) for f in files},'stage':{f:h('stage6/data'+f) for f in files}},open('stage6/BASE.json','w'),indent=1)
for f in files: print(h(D+f)[:8],'->',h('stage6/data'+f)[:8],f)
EOF
cp $S/data/$C/descr_strat.txt $S/descr_strat.txt
# 6 garrison/unstack with the launch-fix tool (one army per settlement tile)
python ../claude-launch-fixes-20261204/tools/fix_stacks.py $S/v $S/fs | tail -2
cp $S/fs/$C/descr_strat.txt $S/data/$C/descr_strat.txt
python tools/gen_empty.py $S/data/$C/descr_strat.txt $S/data/$Bm/map_regions.tga $S/data/$Bm/descr_regions.txt $S/empty.json
python tools/garrison_restored.py $S/data/$C/descr_strat.txt $S/data/$Bm/map_regions.tga $S/empty.json | head -1
mkdir -p $S/sa/data/$Bm; cp $S/data/$Bm/map_regions.tga $S/sa/data/$Bm/; python ../claude-launch-fixes-20261204/tools/stack_audit.py $S/sa $S/data/$C/descr_strat.txt | tail -3
python tools/fix_nameless.py $S/data/$C/descr_strat.txt $S/data/$C/descr_strat.nn && mv $S/data/$C/descr_strat.nn $S/data/$C/descr_strat.txt
python tools/fix_nameless.py $S/data/$C/descr_strat.txt
# 7 no character on a tile the engine rejects (move to nearest passable tile of its region), then check
mkdir -p $S/ct/$Bm; cp "$D/$Bm/map_features.tga" $S/ct/$Bm/; cp $S/data/$Bm/map_regions.tga $S/data/$Bm/map_ground_types.tga $S/ct/$Bm/ 2>/dev/null || cp "$D/$Bm/"{map_regions.tga,map_ground_types.tga} $S/ct/$Bm/
python tools/fix_char_tiles.py $S/ct $S/data/$C/descr_strat.txt $S/ct/strat.txt | tail -1; cp $S/ct/strat.txt $S/data/$C/descr_strat.txt
python tools/fix_char_tiles.py $S/ct $S/data/$C/descr_strat.txt | tail -1
cp $S/data/$C/descr_strat.txt $S/descr_strat.txt
python - "$D" <<'PY'
import json,hashlib,sys
D=sys.argv[1];h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest();b=json.load(open('stage6/BASE.json'))
f='/world/maps/campaign/imperial_campaign/descr_strat.txt';b['stage'][f]=h('stage6/data'+f);json.dump(b,open('stage6/BASE.json','w'),indent=1);print('strat',h(D+f)[:8],'->',b['stage'][f][:8])
PY
