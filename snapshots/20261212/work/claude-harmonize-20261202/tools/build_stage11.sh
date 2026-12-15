#!/bin/bash
# Stage11 = new faction seats: carve stage11/carve.json (Casale/Montferrat, Brandenburg, Chan Chan/Chimor) out of their parents, fill-merge back to 950
set -e
cd "$(dirname "$0")/.."
D="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
C=world/maps/campaign/imperial_campaign; Bm=world/maps/base
S=stage11; rm -rf $S/r $S/ov $S/m $S/a $S/data $S/full $S/v
# 1 overlay = live, then carve the new regions on it
mkdir -p $S/ov/$Bm $S/ov/$C $S/ov/text/english $S/r
cp "$D/$Bm/"{map_regions.tga,map_ground_types.tga,descr_regions.txt,map_features.tga,map_heights.hgt,map_climates.tga} $S/ov/$Bm/
cp "$D/$C/"{descr_strat.txt,campaign_script.txt,descr_win_conditions.txt,descr_regions_and_settlement_name_lookup.txt} $S/ov/$C/
cp "$D/export_descr_buildings.txt" $S/ov/
cp "$D/text/imperial_campaign_regions_and_settlement_names.txt" $S/ov/text/; cp "$D/text/english/imperial_campaign_regions_and_settlement_names.txt" $S/ov/text/english/
python tools/carve_region.py $S/ov $S/carve.json > $S/carve.log; cp $S/ov/CARVE.json $S/r/RESTORE.json
python -c "import json;[print(x['region'],x['settlement'],'from',x['parent'],'marker',x['marker'],'asked',x['asked'],'tiles',x['tiles'],'parent now',x['parent_tiles_now']) for x in json.load(open('$S/r/RESTORE.json'))['restored']]"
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
mkdir -p $S/data/text/english; cp $S/ov/text/imperial_campaign_regions_and_settlement_names.txt $S/data/text/; cp $S/ov/text/english/imperial_campaign_regions_and_settlement_names.txt $S/data/text/english/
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
files=['/text/imperial_campaign_regions_and_settlement_names.txt','/text/english/imperial_campaign_regions_and_settlement_names.txt','/world/maps/base/map_regions.tga','/world/maps/base/map_ground_types.tga','/world/maps/base/descr_regions.txt','/world/maps/campaign/imperial_campaign/descr_regions_and_settlement_name_lookup.txt','/world/maps/campaign/imperial_campaign/descr_strat.txt','/world/maps/campaign/imperial_campaign/campaign_script.txt','/world/maps/campaign/imperial_campaign/descr_win_conditions.txt']
files=[f for f in files if h(D+f)!=h('stage11/data'+f)]
for f in os.listdir('stage11/data') if False else []: pass
json.dump({'base':{f:h(D+f) for f in files},'stage':{f:h('stage11/data'+f) for f in files}},open('stage11/BASE.json','w'),indent=1)
for f in files: print(h(D+f)[:8],'->',h('stage11/data'+f)[:8],f)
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
cp $S/data/$Bm/descr_regions.txt $S/ct/$Bm/; python tools/refile_objects.py $S/ct $S/data/$C/descr_strat.txt $S/ct/rf.txt | tail -1; cp $S/ct/rf.txt $S/data/$C/descr_strat.txt
python tools/fix_char_tiles.py $S/ct $S/data/$C/descr_strat.txt $S/ct/strat.txt | tail -1; cp $S/ct/strat.txt $S/data/$C/descr_strat.txt
python tools/fix_char_tiles.py $S/ct $S/data/$C/descr_strat.txt | tail -1
cp $S/data/$C/descr_strat.txt $S/descr_strat.txt
python - "$D" <<'PY'
import json,hashlib,sys
D=sys.argv[1];h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest();b=json.load(open('stage11/BASE.json'))
f='/world/maps/campaign/imperial_campaign/descr_strat.txt';b['stage'][f]=h('stage11/data'+f);json.dump(b,open('stage11/BASE.json','w'),indent=1);print('strat',h(D+f)[:8],'->',b['stage'][f][:8])
PY
