#!/bin/sh
# Rebuild stage-cultures on live (temple stage is installed). Usage: sh tools/build_cultures_stage.sh
set -e
M="$(cygpath -w "/c/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data")"
rm -rf stage-cultures; mkdir -p stage-cultures
NA="etowah moundville santarem cahokia abenaki_communities ancestral_anishinaabe_communities ancestral_innu_communities ancestral_pawnee_communities ancestral_pueblo_communities ancestral_wichita_communities caddo_communities cree_communities iroquoian_communities mikmaq_communities northern_plains_communities ottawa_valley_communities timucua_communities upper_mississippi_communities"
python tools/clone_culture.py "$M" stage-cultures nativeindian mesoamerican $NA
python tools/clone_culture.py "$M" stage-cultures african middle_eastern makuria zagwe kanem ghana kilwa gao soso kano ife benin daju damot manden djenne shewa
python tools/clone_culture.py "$M" stage-cultures steppe middle_eastern mongols cumans volga_bulgaria qara_khitai sultan_shah
# moves between existing cultures (EU5 audit, Ian 2026-12-04): clone_culture with NEW == PARENT only sets the faction culture
python tools/clone_culture.py "$M" stage-cultures greek greek georgia alania
python tools/clone_culture.py "$M" stage-cultures southern_european southern_european aragon toulouse
python tools/clone_culture.py "$M" stage-cultures eastern_european eastern_european bohemia
python tools/finish_cultures_stage.py
# EDU companion from the rosters thread: units owned via middle_eastern also get african, steppe
python tools/edu_culture_fix.py "$M/export_descr_unit.txt" stage-cultures/data/export_descr_unit.txt
python - <<'PY'
import json, hashlib
M = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
B = json.load(open('stage-cultures/BASE.json'))
B['base']['/export_descr_unit.txt'] = hashlib.sha256(open(M + '/export_descr_unit.txt', 'rb').read()).hexdigest()
json.dump(B, open('stage-cultures/BASE.json', 'w'), indent=1)
PY
