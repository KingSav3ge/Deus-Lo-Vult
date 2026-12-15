#!/bin/bash
# Rebuild the duchy restore (stage5) on whatever is live. usage: bash tools/build_stage5.sh
set -e
cd "$(dirname "$0")/.."
D="C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data"
C=world/maps/campaign/imperial_campaign
rm -rf stage5/data stage5/abase stage5/full stage5/v
python tools/restore_regions.py "$D" backup-20261202-211403/data merge2/PLAN.json stage5/restore.txt stage5/data > stage5/restore.log
python tools/stage5_fixups.py "$D" stage5/data
cp -r "$D/world/maps/base" stage5/abase; cp stage5/data/world/maps/base/* stage5/abase/
python tools/fix_invalid_objects.py stage5/data "$D"
F=stage5/full; mkdir -p $F/world/maps/base $F/$C
cp stage5/abase/{map_regions.tga,map_ground_types.tga,descr_regions.txt,map_features.tga,map_heights.hgt} $F/world/maps/base/
cp stage5/data/$C/descr_strat.txt $F/$C/
python -c "
import json;r=json.load(open('stage5/data/RESTORE.json'));s={'Segida_Province'}
for x in r['restored']: s|={x['region'],x['keeper']}
open('stage5/touched.txt','w').write(' '.join(sorted(s)))"
python tools/region_sight.py $F "$D" --fill --only stage5/touched.txt --own 0.75 --border 0.75 --per 150 --space 6
cp $F/$C/descr_strat.txt stage5/data/$C/descr_strat.txt
mkdir -p stage5/v/$C stage5/v/world/maps/base; cp -r stage5/abase/* stage5/v/world/maps/base/
cp "$D/$C/"{campaign_script.txt,descr_win_conditions.txt} stage5/v/$C/; cp stage5/data/$C/* stage5/v/$C/; cp "$D/export_descr_buildings.txt" stage5/v/
python tools/validate_merge.py stage5/v "$D" | tail -5
python tools/audit.py stage5/abase stage5/data/$C/descr_strat.txt stage5/audit.json | tail -9
python - "$D" <<'EOF'
import json,hashlib,sys
D=sys.argv[1];h=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
files=['/world/maps/base/map_regions.tga','/world/maps/base/map_ground_types.tga','/world/maps/base/descr_regions.txt','/world/maps/campaign/imperial_campaign/descr_regions_and_settlement_name_lookup.txt','/world/maps/campaign/imperial_campaign/descr_strat.txt']
json.dump({'base':{f:h(D+f) for f in files},'stage':{f:h('stage5/data'+f) for f in files}},open('stage5/BASE.json','w'),indent=1)
for f in files: print(h(D+f)[:8],'->',h('stage5/data'+f)[:8],f)
EOF
cp stage5/data/$C/descr_strat.txt stage5/descr_strat.txt
