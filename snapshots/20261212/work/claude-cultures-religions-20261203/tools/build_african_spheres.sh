#!/bin/sh
# African spheres as faction cultures, aligned with dlva_tech spheres (tech-1180.txt):
#   african (kept) = West coast and Sahel: ghana soso manden gao djenne kanem kano daju benin ife
#   east_african (from african) = East coast and Horn: kilwa zagwe shewa damot makuria
#   north_african (from middle_eastern) = Arabized north (Maghreb): almohads berbers fezzan  (tech: stays MENA)
#   central and south: no factions yet; regions keep their regional culture tags (central_african, bantu)
set -e
M="$(cygpath -w "/c/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data")"
S=stage-african-spheres; rm -rf $S; mkdir -p $S
python tools/clone_culture.py "$M" $S east_african african kilwa zagwe shewa damot makuria
python tools/clone_culture.py "$M" $S north_african middle_eastern almohads berbers fezzan
python tools/finish_cultures_stage.py $S
python tools/edu_culture_pairs.py "$M/export_descr_unit.txt" $S/data/export_descr_unit.txt african:east_african middle_eastern:north_african
python tools/build_culture_art_fix.py $S-art north_african:middle_eastern
python - <<'PY'
import json, hashlib, os, shutil
M = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
S = 'stage-african-spheres'; B = json.load(open(S + '/BASE.json')); A = json.load(open(S + '-art/BASE.json'))
B['base']['/export_descr_unit.txt'] = hashlib.sha256(open(M + '/export_descr_unit.txt', 'rb').read()).hexdigest()
for rel in A['new_files']:
    dst = S + '/data' + rel
    if os.path.exists(dst): continue
    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(S + '-art/data' + rel, dst); B['new_files'].append(rel)
B['new_files'] = sorted(set(B['new_files']))
json.dump(B, open(S + '/BASE.json', 'w'), indent=1); print(len(B['new_files']), 'new files total')
PY
rm -rf $S-art
