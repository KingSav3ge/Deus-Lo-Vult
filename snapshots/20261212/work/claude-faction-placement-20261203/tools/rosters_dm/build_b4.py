# Batch-3 roster build on LIVE files: EDU ownership, EDB (append new faction to the donors' existing recruit lines,
# no new lines, no new buildings), modeldb texture entries, names .nut.
import re,sys,json,collections,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from modeldb import find_model,add_faction
from picks_dm import PICKS,CULT
L,OUT=sys.argv[1],sys.argv[2]   # L = folder holding live data/ and script/ ; OUT = stage folder
D=os.environ['MDATA']+'/'
rd=lambda p:open(p,encoding='latin-1',newline='').read()
edu=rd(D+'export_descr_unit.txt');edb=rd(D+'export_descr_buildings.txt');mdb=rd(D+'unit_models/battle_models.modeldb')
mnt=rd(D+'descr_mount.txt');smf=rd(D+'descr_sm_factions.txt')
CUL={m.group(1):m.group(2) for m in re.finditer(r'(?m)^faction\s+(\S+?),?(?:\s+\S+)?\s*$\s*^culture\s+(\S+)',smf)};CUL.update(CULT)
MOUNT={m.group(1).strip():m.group(2) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?^model\s+(\S+)',mnt)}
def recs(t): return {m.group(1).strip():(m.start(),m.end()) for m in re.finditer(r'(?ms)^type\s+(.+?)\r?\n.*?(?=^type\s|\Z)',t)}
R=recs(edu);report=collections.defaultdict(dict)
for f,(donors,units) in PICKS.items():
    for u in units:
        s,e=R[u];rec=edu[s:e];m=re.search(r'(?m)^(ownership\s+)(.+?)(\r?)$',rec)
        facs=[x.strip() for x in m.group(2).split(',')]
        if f not in facs:
            rec=rec[:m.start(2)]+m.group(2).rstrip()+', '+f+rec[m.end(2):];edu=edu[:s]+rec+edu[e:];R=recs(edu)
        report[f][u]={'edb_lines':0}
pat=re.compile(r'^(\s*recruit_pool\s+")([^"]+)(".*?requires factions \{)([^}]*)(\}.*)$',re.S)
out=[]
for ln in edb.split('\n'):
    m=pat.match(ln)
    if m:
        unit=m.group(2);facs=[x.strip() for x in m.group(4).split(',') if x.strip()];add=[]
        for f,(donors,units) in PICKS.items():
            if unit not in units or f in facs: continue
            if CUL[f] in facs: report[f][unit]['culture']=1; continue
            if any(d in facs or CUL.get(d) in facs for d in donors): add.append(f); report[f][unit]['edb_lines']+=1
        if add:
            body=m.group(4); sp=' ' if body.endswith(' ') or body=='' else ''
            body=body.rstrip()
            if body and not body.endswith(','): body+=','
            ln=m.group(1)+unit+m.group(3)+body+' '+', '.join(add)+', '+m.group(5)
    out.append(ln)
edb2='\n'.join(out)
def models_of(u):
    s,e=R[u];rec=edu[s:e];ms=[re.search(r'(?m)^soldier\s+([^,\s]+)',rec).group(1)]+re.findall(r'(?m)^officer\s+(\S+)',rec)
    a=re.search(r'(?m)^armour_ug_models\s+(.+?)\r?$',rec)
    if a: ms+=[x.strip() for x in a.group(1).split(',')]
    mm=re.search(r'(?m)^mount\s+(.+?)\r?$',rec)
    if mm and mm.group(1).strip() in MOUNT: ms.append(MOUNT[mm.group(1).strip()])
    return list(dict.fromkeys(ms))
mprob=[]
for f,(donors,units) in PICKS.items():
    for u in units:
        for mod in models_of(u):
            p=find_model(mdb,mod)
            if p is not None and p<300: continue
            mdb,r=add_faction(mdb,mod,f,donors)
            if 'missing' in r or 'empty' in r: mprob.append((f,u,mod,r))
# names
nut=open(os.environ['GROOT']+'/script/modules/dlva_local_names.nut',encoding='utf-8',newline='').read()
NEW=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'newnames_dm.json'),encoding='utf-8'))
i=nut.index('local LN = {');j=nut.index('\n}\n',i)
existing=set(re.findall(r'^    "(\w+)": \{',nut[i:j],re.M))
nl='\r\n' if '\r\n' in nut else '\n'
add=''.join(',%s    "%s": { %s }'%(nl,f,', '.join('"%s": "%s"'%(k,v.replace('"','\\"')) for k,v in m.items())) for f,m in NEW.items() if f not in existing)
body=nut[i:j].rstrip()
nut2=nut[:i]+body+add+nut[j:]   # body's last entry ends with '}' (no trailing comma)
os.makedirs(OUT+'/data/unit_models',exist_ok=True);os.makedirs(OUT+'/script/modules',exist_ok=True)
wr=lambda p,t:open(p,'w',encoding='latin-1',newline='').write(t)
wr(OUT+'/data/export_descr_unit.txt',edu);wr(OUT+'/data/export_descr_buildings.txt',edb2);wr(OUT+'/data/unit_models/battle_models.modeldb',mdb)
open(OUT+'/script/modules/dlva_local_names.nut','w',encoding='utf-8',newline='').write(nut2)
json.dump(report,open(OUT+'/../DORMANT-REPORT.json','w'),indent=1)
print('model problems',mprob[:10],len(mprob))
for f in PICKS:
    r=report[f];n=sum(1 for v in r.values() if v['edb_lines'] or v.get('culture'))
    print(f,'recruitable',n,'/',len(r),'no-lines:',[u for u,v in r.items() if not(v['edb_lines'] or v.get('culture'))][:8])
