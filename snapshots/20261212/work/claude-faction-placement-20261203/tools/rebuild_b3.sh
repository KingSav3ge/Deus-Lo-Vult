#!/bin/sh
# Rebuild stage-batch3 on the live install. Run from the work dir. Win conditions come from the victory thread (WIN=path).
set -e
M="C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
WIN="${WIN:-../claude-wincond-20261203/stage-b3/data/world/maps/campaign/imperial_campaign/descr_win_conditions.txt}"
C=world/maps/campaign/imperial_campaign
keep=$(mktemp -d); cp stage-batch3/NOTES.md stage-batch3/NEW-IDS-B3.txt "$keep"/ 2>/dev/null || true
rm -rf stage-batch3 stage-slots3 stage-n4 stage-text3
python tools/audit.py "$M" settlements-live.csv >/dev/null
python tools/build_slots.py "$M" stage-slots3/data "Minor3" | tail -11
python tools/move_owners.py stage-slots3/data stage-batch3/data gazetteer/own-moves-b3.txt | head -1
cp stage-slots3/data/*.txt stage-slots3/data/*.xml stage-batch3/data/
cp stage-slots3/data/$C/campaign_script.txt stage-batch3/data/$C/
cp "$WIN" stage-batch3/data/$C/descr_win_conditions.txt
cp stage-slots3/SLOTS.json stage-batch3/
python tools/build_names.py "$M" stage-n4/data >/dev/null 2>&1
python tools/build_sw.py stage-n4/data stage-text3/data >/dev/null
cp -r stage-text3/data/text stage-batch3/data/
cp stage-batch3/data/$C/descr_strat.txt stage-batch3/
cp "$keep"/* stage-batch3/ 2>/dev/null || true
rm -rf stage-slots3 stage-n4 stage-text3 "$keep"
python - "$M" <<'EOF'
import sys,os,hashlib,json,re
M=sys.argv[1]; S='stage-batch3/data'; h=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
base={};stage={}
for r,_,fs in os.walk(S):
  for f in fs:
    rel='/'+os.path.relpath(os.path.join(r,f),S).replace(os.sep,'/'); base[rel]=h(M+rel); stage[rel]=h(S+rel)
json.dump({'base':base,'stage':stage},open('stage-batch3/BASE.json','w'),indent=1)
for k in sorted(base): print(k,base[k][:8],'->',stage[k][:8])
s=open(S+'/world/maps/campaign/imperial_campaign/descr_strat.txt',encoding='latin-1').read(); L=s.splitlines()
st=re.findall(r'^faction\s+(\w+)',s,re.M); sm=re.findall(r'^faction\s+(\w+)',open(S+'/descr_sm_factions.txt',encoding='latin-1').read(),re.M)
def lst(n):
  i=next(k for k,l in enumerate(L) if l.strip()==n);o=[]
  for l in L[i+1:]:
    if l.strip()=='end':break
    if l.strip():o.append(l.strip())
  return o
c=lst('playable')+lst('unlockable')+lst('nonplayable')
print('factions',len(st),len(sm),set(st)^set(sm),'lists',len(c),len(set(c)),[f for f in st if f not in c and f!='slave'])
print('settlements',len(re.findall(r'^settlement',s,re.M)),re.search(r'max_factions\s+\d+',open(S+'/descr_ex.txt').read()).group())
print('asc_type labels',len(re.findall(r'^ai_label\s+asc_type_',s,re.M)))
EOF
