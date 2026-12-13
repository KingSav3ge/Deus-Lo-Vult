from pathlib import Path
import csv,sys,re,collections,json
m,w=map(Path,sys.argv[1:])
d=m/'data'
read=lambda p:p.read_text('latin1')
model=read(d/'unit_models/battle_models.modeldb').splitlines()
headers=[]
for i,l in enumerate(model):
 t=l.split()
 if len(t) not in (2,4,5,6,7,8) or not t[0].isdigit() or int(t[0])!=len(t[1]) or not re.fullmatch('[A-Za-z_][A-Za-z0-9_\\-]*',t[1]):continue
 # Both common header layouts: inline counts or a second numeric-only line.
 if len(t)==2 and (i+1>=len(model) or not re.fullmatch(r'\s*[\d.]+\s+\d+\s*',model[i+1])):continue
 if len(t)>2 and not all(re.fullmatch(r'\d+(\.\d+)?',s) for s in t[2:]):continue
 headers.append((t[1].casefold(),i))
db={}
for j,(k,i) in enumerate(headers):
 q=headers[j+1][1] if j+1<len(headers) else len(model)
 rows=model[i+1:q]
 lods=[]
 for l in rows:
  p=re.match(r'^\s*\d+\s+(.+?\.mesh)\s+\d+\b',l,re.I)
  if p:lods.append(p[1])
 if lods:db[k]=(i+1,lods,rows)
e={}
for b in re.split(r'(?m)(?=^type[ \t]+)',read(d/'export_descr_unit.txt')):
 p=re.match(r'^type[ \t]+([^\r\n]+)',b)
 s=re.search(r'(?m)^soldier[ \t]+([^,\r\n]+)',b)
 if p and s:e[p[1].strip()]=s[1].strip()
models=[]
for n,k in e.items():
 i,ls,rows=db.get(k.casefold(),(0,[],[]))
 ex=[p for p in ls if (d/p).is_file()]
 models.append(dict(unit=n,model=k,model_line=i,meshes_expected=len(ls),meshes_found=len(ex),lod0_present=bool(ls and ls[0] in ex),unresolved='; '.join(p for p in ls if p not in ex)))
with (w/'GARRISON-MODEL-BASE.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(models[0]));wr.writeheader();wr.writerows(models)
unitmodels={p['unit']:p for p in models}
r=list(csv.DictReader((w/'GARRISON-COVERAGE.csv').open(encoding='utf-8-sig')))
c=collections.Counter(); sites=collections.Counter()
for p in r:
 before=collections.Counter(p['before'].split('; ')) if p['before'] else collections.Counter()
 after=collections.Counter(p['after'].split('; ')) if p['after'] else collections.Counter()
 for k,n in (after-before).items():
  md=unitmodels.get(k,{})
  state='no model header' if not md.get('model_line') else 'LOD0 missing' if not md.get('lod0_present') else 'LOD incomplete' if md['meshes_expected']!=md['meshes_found'] else 'base mesh complete'
  c[state]+=n;sites[state]+=1
print('new/replacement units by base mesh closure',dict(c),'unit-site pairs',dict(sites))
print('base model records',len(db))
for n in ('Town Militia','Archer Militia','Crossbow Militia','Native Warriors','Native Archers','Contaratoi','ME Spear Militia','EE Spear Militia'):
 md=unitmodels.get(n);print(n,md['meshes_found'],md['meshes_expected'],md['lod0_present'])
