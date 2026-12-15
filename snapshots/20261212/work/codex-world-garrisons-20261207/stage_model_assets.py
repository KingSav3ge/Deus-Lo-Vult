from pathlib import Path, PurePosixPath
import csv, re, sys, collections,hashlib, shutil,json
mod,game,w,coverage=map(Path,sys.argv[1:])
D=mod/'data'; B=game/'data'
def ownroot(p,root):return p.resolve().is_relative_to(root.resolve())
localstage=w/'asset-stage'/'data'
pairs=collections.Counter()
for r in csv.DictReader(coverage.open(encoding='utf-8-sig')):
 old=collections.Counter(r['before'].split('; ')) if r['before'] else collections.Counter()
 new=collections.Counter(r['after'].split('; ')) if r['after'] else collections.Counter()
 for k,n in (new-old).items():pairs[r['owner'],k]+=n
for r in json.loads((coverage.parent/'EMPTY-GARRISON-BINDINGS.json').read_text('utf-8')):
 if 'off-owner' not in r['blocker']:
  for k in r['units']:pairs[r['owner'],k]+=1
def records(path,start):
 for b in re.split(r'(?m)(?=^'+start+r'[ \t])',path.read_text('latin1')):
  fields=dict((t[0],t[1].strip()) for l in b.splitlines() if len(t:=l.split(None,1))==2)
  if start in fields: yield fields[start].split(',')[0],fields
U=dict(records(D/'export_descr_unit.txt','type')); F=dict(records(D/'descr_sm_factions.txt','faction'))
rows=(D/'unit_models/battle_models.modeldb').read_text('latin1').splitlines()
headers={}
for i,l in enumerate(rows):
 if (q:=re.match(r'^(\d+)\s+([A-Za-z_][A-Za-z0-9_-]*)\s*(.*)$',l.strip())) and len(q[2])==int(q[1]) and (q[3] or re.fullmatch(r'\s*[\d.]+(?:\s+\d+)?\s*',rows[i+1])):
  headers[q[2].casefold()]=i
def refs(i):
    ls=[]
    # A model header can carry variant count inline or on the next line.
    for o in range(i+1,min(i+60,len(rows))):
        l=rows[o].strip()
        if p:=re.match(r'^\d+\s+(.+?\.mesh)\s+\d+\b',l,re.I):ls.append(p[1])
        elif ls and re.fullmatch(r'\d+',l):return ls,o
    return ls,None
def pos(l):
 p=re.match(r'^\s*\d+\s+(.+?)\s*$',l)
 if p and len(p[1])<=int(l.split()[0]):return p[1]
 return None
def skin(tab,f):
 if tab is None:return None,None
 n=int(rows[tab].strip())
 values={}
 stream='\n'.join(rows[tab+1:tab+1+n*4+6]); at=0
 try:
  def pop():
   nonlocal at
   match=re.match(r'\s*(\d+)([ \t])',stream[at:])
   if not match: raise ValueError('archive length missing')
   at+=match.end()
   ln=int(match[1]); value=stream[at:at+ln]; at+=ln
   if len(value)!=ln or (at<len(stream) and not stream[at].isspace()):raise ValueError('invalid archive length')
   return value
  for _ in range(n):
   key=pop();values[key]=(pop(),pop(),pop())
 except ValueError:
  for ko in range(n):
   jj=tab+1+4*ko
   if jj+3>=len(rows):break
   key=pos(rows[jj])
   if key and key not in values: values[key]=tuple(pos(x) for x in rows[jj+1:jj+4])
 for k in [f,F[f]['culture'], 'slave' if f=='slave' else None]:
  if k is not None and k in values:return k,values[k]
 return None,None
def stage_one(p):
 p=PurePosixPath(p)
 assert p.parts[0] in ('unit_models','unit_sprites') and not {'..','.'}.intersection(p.parts)
 rel=Path(*p.parts)
 base=B/rel; dest=D/rel
 assert ownroot(base,B) and ownroot(dest,D)
 if dest.is_file():return 'mod-local'
 if not base.is_file():return 'absent'
 out=localstage/rel
 assert ownroot(out,localstage)
 if not out.exists():
  out.parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(base,out)
 assert out.stat().st_size>0
 manifest[str(p)]={'bytes':out.stat().st_size,'sha256':hashlib.file_digest(out.open('rb'),'sha256').hexdigest(),'source':'local game data at exact relative path'}
 return 'staged exact'
manifest={}; reports=[]
for (f,u),count in sorted(pairs.items()):
 modkey=U[u]['soldier'].split(',')[0].strip()
 i=headers.get(modkey.casefold())
 ls,table=refs(i) if i is not None else ([],None)
 sk,ss=skin(table,f)
 paths=[*ls,*[p.replace(chr(92),'/') for p in (ss or ()) if p and p.replace(chr(92),'/').startswith(('unit_models/','unit_sprites/'))]]
 status={k:stage_one(k) for k in paths}
 pending=[x for x,z in status.items() if z=='absent']
 deps=dict(mesh_expected=len(ls),mesh_covered=sum(status.get(x) in ('staged exact','mod-local') for x in ls),skin=sk or '',skin_paths=len(paths)-len(ls),unresolved='; '.join(pending))
 reports.append(dict(faction=f,unit=u,applications=count,**deps))
(w/'ASSET-STAGE-MANIFEST.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
with (w/'GARRISON-ART-CLOSURE.csv').open('w',encoding='utf-8-sig',newline='') as out:
 c=csv.DictWriter(out,fieldnames=list(reports[0]));c.writeheader();c.writerows(reports)
get=lambda f:sum(r['applications'] for r in reports if f(r))
print(json.dumps(dict(files=len(manifest),bytes=sum(v['bytes'] for v in manifest.values()),applications=sum(pairs.values()),mesh_complete=get(lambda r:r['mesh_expected']>0 and r['mesh_expected']==r['mesh_covered']),complete_base_geometry_and_skin_paths=get(lambda r:r['mesh_expected']>0 and r['mesh_expected']==r['mesh_covered'] and r['skin_paths']==3 and not r['unresolved']),no_bound_skin=get(lambda r:not r['skin'])),indent=2))
