# Fill missing unit cards (ui/units/<f>/#<dict>.tga) and unit info pictures (ui/unit_info/<f>/<dict>_info.tga)
# for every faction that owns a unit in the live EDU. Run on Ian's PC, game closed:
#   python card_info_fix.py "<mod folder>" [--dry-run]
# Source order for each gap: same culture factions (descr_sm_factions), then any other folder (alphabetical).
# Never overwrites. Writes CARD-INFO-RECEIPT.json: new_files (= rollback list), stand_ins, still_missing.
import os,re,sys,json,shutil
mod=sys.argv[1];dry='--dry-run' in sys.argv;D=os.path.join(mod,'data')
edu=open(os.path.join(D,'export_descr_unit.txt'),encoding='latin-1').read()
smf=open(os.path.join(D,'descr_sm_factions.txt'),encoding='latin-1').read()
cult={};cur=None
for line in smf.splitlines():
    s=line.split(';')[0].strip()
    m=re.match(r'faction\s+(\S+)$',s)
    if m: cur=m.group(1);continue
    m=re.match(r'culture\s+(\S+)$',s)
    if m and cur and cur not in cult: cult[cur]=m.group(1)
cultures=set(cult.values())
KIND={'card':('units','#%s.tga'),'info':('unit_info','%s_info.tga')}
idx={}
def files(kind,f):
    k=(kind,f)
    if k not in idx:
        p=os.path.join(D,'ui',KIND[kind][0],f)
        idx[k]={n.lower():n for n in os.listdir(p)} if os.path.isdir(p) else {}
    return idx[k]
def folders(kind):
    p=os.path.join(D,'ui',KIND[kind][0]);return sorted(os.listdir(p)) if os.path.isdir(p) else []
new=[];stand=[];miss=[]
for blk in re.split(r'\n(?=type\s)',edu):
    m=re.match(r'type\s+(.+)',blk);dm=re.search(r'\ndictionary\s+(\S+)',blk);om=re.search(r'\nownership\s+(.+)',blk)
    if not(m and dm and om): continue
    d=dm.group(1);owners=[]
    for o in [x.strip() for x in om.group(1).split(',') if x.strip()]:
        owners+= [f for f,c in cult.items() if c==o] if o in cultures else [o]
    for f in owners:
        for kind,(sub,pat) in KIND.items():
            name=pat%d
            if name.lower() in files(kind,f): continue
            order=[g for g in cult if cult[g]==cult.get(f) and g!=f]+[g for g in folders(kind) if g!=f]
            src=next((g for g in order if name.lower() in files(kind,g)),None)
            if not src: miss.append([f,kind,d]);continue
            s=os.path.join(D,'ui',sub,src,files(kind,src)[name.lower()]);t=os.path.join(D,'ui',sub,f,name)
            if not dry: os.makedirs(os.path.dirname(t),exist_ok=True);shutil.copy2(s,t)
            files(kind,f)[name.lower()]=name;new.append(t);stand.append([f,kind,d,src])
json.dump({'new_files':new,'stand_ins':stand,'still_missing':miss},open('CARD-INFO-RECEIPT.json','w'),indent=1)
print(('would copy ' if dry else 'copied ')+'%d files (cards %d, info %d); still missing %d'%(len(new),sum(1 for x in stand if x[1]=='card'),sum(1 for x in stand if x[1]=='info'),len(miss)))
