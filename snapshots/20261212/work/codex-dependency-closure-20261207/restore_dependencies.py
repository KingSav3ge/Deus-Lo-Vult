from pathlib import Path, PurePosixPath
from collections import Counter, defaultdict
import os,sys,re,csv,json,hashlib
g,m,w,d=map(Path,sys.argv[1:]); md=m/'data'; base=g/'data'
assert m.name=='Deus_Lo_Vult_Ascendance_Beta_1180'
folders='animations banners battlefield blockset cameras cursors fmv fonts globallighting graphics loading_screen menu models models_building models_effects models_engine models_landscape models_missile models_off_map models_strat models_terrain_blocks new_vegetation overlaytextures settlements siege_engines sounds terrain textures ui ui_hd unit_models unit_sprites vegetation'.split()
extensions='cas mesh texture tga dds png jpg bmp spr anim pack idx dat xse xsd sd lnt ttf font wav mp3 ogg bik bmd sdm'.split()
def clean(rel):
    rel=rel.replace('\\','/').strip().strip('"')
    if rel[:5].lower()=='data/':rel=rel[5:]
    p=PurePosixPath(rel)
    if p.is_absolute() or not p.parts or p.parts[0].casefold() not in folders or any(k in ('..','.') or ':' in k for k in p.parts):return None
    if p.suffix.casefold().lstrip('.') not in extensions:return None
    return str(p)
def fp(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
roots=[('base game',base)]
roots.extend(('Steam '+p.name,p/'data') for p in sorted((g/'mods').iterdir()) if p!=m and p.is_dir() and (p/'data').is_dir())
sources=d/'Sources'
for desc,rel in [('DLV 6.0','DLV 6.0/DLV 6.0/data'),('DLV 6.1/6.2','DLV 6.1 & 6.2 patches/DLV_ext/data'),('DLV BB 4.35','DLVBB4.35/DLVBB4.35/data'),('DLV BB 4.36','DLVBB4.36/DLVBB4.6/data'),('M2EX distribution','M2EX/data'),('ROCSS','ROCSS_om/data'),('Uncompromised','vanilla_kingdoms_uncompromised/data')]:
 p=sources/rel
 if p.is_dir():roots.append((desc,p))
refs=defaultdict(set); canonical={}
def add(x,kind):
 x=clean(x)
 if x:
  k=x.casefold()
  canonical.setdefault(k,x)
  refs[k].add(kind)
head=r'(?<![\w/\\])(?:data[/\\])?(?:'+'|'.join(map(re.escape,sorted(folders,key=len,reverse=True)))+r')[/\\]'
ext=r'\.(?:'+'|'.join(extensions)+r')(?=$|[\s<>"\'\],);])'
rx=re.compile(head+r'[^"\'<>\r\n\t,;]{1,300}?'+ext,re.I)
textpaths=list(md.glob('*.txt'))+list(md.glob('*.xml'))+[md/'unit_models/battle_models.modeldb']
for directory,patterns in [('ui',('*.sd.xml','*.xml')),('ui_hd',('*.xml',)),('menu',('*.txt','*.xml')),('sounds',('*.txt','*.xml')),('world/maps/campaign/imperial_campaign',('*.txt','*.xml')),('scripts',('*.txt','*.xml'))]:
 for mask in patterns:textpaths.extend((md/directory).glob(mask))
def scan(p,tag=None):
 try:
  b=p.read_bytes()
  ss=b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'cp1252',errors='replace')
 except (OSError,UnicodeError):return
 if '\x00' in ss[:100]:return
 tag=tag or str(p.relative_to(md)).replace('\\','/')
 for lin in ss.splitlines():
  if not lin.strip() or lin.lstrip().startswith((';','#','//','<!--')):continue
  for x in rx.finditer(lin):
   z=x[0]
   # ModelDB stores archive string lengths followed by whitespace; reject regex crossing tokens/path roots.
   if re.search(r'\s+\d+\s+(?:data[/\\])?(?:models|unit_|ui[/\\]|sounds[/\\])',z,re.I):continue
   add(z,tag)
  if p.name.endswith('.sd.xml') and (q:=re.search(r'<page\s+[^>]*\bfile="([^"]+\.(?:tga|dds|png))"',lin,re.I)):
   add(str(Path(tag).parent/q[1]),tag+' atlas')
  if p.name=='descr_movies_tracks.xml' and (q:=re.search(r'<movie\s+[^>]*\bname="([^"]+\.bik)"',lin,re.I)):add('fmv/'+q[1],tag)
for p in sorted(set(textpaths)):
 if p.is_file():scan(p)
# Exact expected faction UI paths from the installed EDU/roster audit, never borrowed art by title.
art=d/'work/codex-unit-card-audit-20261206/NON-EXACT-ART-SLOTS.csv'
if art.is_file():
 with art.open(encoding='utf-8-sig',newline='') as f:
  for row in csv.DictReader(f):
   z=' '.join(str(x) for x in row.values())
   for q in rx.finditer(z):
    if re.search(r'\bDLVA_Sig_',q[0],re.I):continue
    add(q[0],'unit art slots exact audited key')
# Common stock loader assets are included only when present in some donor at their exact known path.
for name in ('descr_ui_animations.txt','cursor_definition.xml','descr_engine_skeleton.txt'):
 p=base/name
 if p.is_file():scan(p,'effective engine references '+name)
modindex={}
for rel in folders:
 p=md/rel
 if not p.is_dir():continue
 for root,dirs,files in os.walk(p):
  for name in files:
   q=Path(root)/name;k=q.relative_to(md).as_posix().casefold();modindex[k]=q
def row(classification,k,more=None):
 return {'path':canonical[k],'status':classification,'references':sorted(refs[k]),**(more or {})}
def exists(p):
 try:return p.is_file() and p.stat().st_size>0
 except OSError:return False
planned={}; misses={};have={}
def resolve(k):
 if k in planned or k in have or k in misses:return
 rel=canonical[k]
 if k in modindex and exists(modindex[k]):
  have[k]=row('already local',k);return
 if k in modindex:
  misses[k]=row('existing zero-byte or unreadable file, not overwritten',k);return
 hits=[(name,path/rel) for name,path in roots if exists(path/rel)]
 if not hits:
  misses[k]=row('no exact loose donor',k);return
 if hits[0][0]=='base game':
  choice=hits[0]
 else:
  bits=defaultdict(list)
  for name,p in hits:bits[fp(p)].append(name)
  if len(bits)>1:
   misses[k]=row('conflicting exact-path donors, held',k,{'donor_hashes':dict(bits)});return
  choice=hits[0]
 name,p=choice
 if not (p.resolve().is_relative_to(p.parents[len(PurePosixPath(rel).parts)-1].resolve())):raise ValueError(p)
 planned[k]=row('copy new file',k,{'donor':name,'source':str(p),'bytes':p.stat().st_size,'sha256':fp(p)})
for k in list(refs):resolve(k)
# Distant unit sprites use numbered texture pages alongside the sprite. Prefer page inventories from
# exact sprite donors with identical SPR hashes, not a similar name from a different unit.
spritecache={}
def spr_dir(p):
 if p not in spritecache:
  x=defaultdict(list)
  if p.is_dir():
   for f in p.iterdir():
    mat=re.match(r'(.+)_(\d{3})\.texture$',f.name,re.I)
    if mat and exists(f):x[mat[1].casefold()].append(f.name)
  spritecache[p]=x
 return spritecache[p]
sprites={k:canonical[k] for k in list(refs) if k.endswith('.spr') and k.startswith('unit_sprites/')}
for k,rel in sprites.items():
 present=modindex.get(k) if k in have else Path(planned[k]['source']) if k in planned else None
 if not present:continue
 stem=present.stem.casefold()
 pages=set(spr_dir(present.parent).get(stem,[]))
 for origin,dr in roots:
  donor=dr/rel
  if not exists(donor) or donor.stat().st_size!=present.stat().st_size:continue
  inv=spr_dir(donor.parent).get(stem,[])
  if inv and fp(donor)==fp(present):pages.update(inv)
 for f in pages:
  add(str(PurePosixPath(rel).parent/f),'numbered texture page for '+rel)
for k in list(refs):resolve(k)
finish=lambda q:sorted((row(x['status'],k,{u:v for u,v in x.items() if u not in ('path','status','references')}) for k,x in q.items()),key=lambda r:r['path'].casefold())
plan=finish(planned); unresolved=finish(misses); local=finish(have)
for fname,ls in [('COPY-PLAN.json',plan),('UNRESOLVED.json',unresolved)]:
 (w/fname).write_text(json.dumps(ls,indent=2),encoding='utf-8')
for fname,ls in [('ALL-REFERENCES.csv',local+plan+unresolved),('UNRESOLVED.csv',unresolved)]:
 with (w/fname).open('w',encoding='utf-8-sig',newline='') as out:
  cols=('path','status','references','donor','bytes')
  cw=csv.DictWriter(out,fieldnames=cols,extrasaction='ignore');cw.writeheader()
  for x in ls:cw.writerow({**x,'references':'; '.join(x['references'])})
summary={'references':len(refs),'already_local':len(local),'copy':len(plan),'bytes':sum(x['bytes'] for x in plan),'unresolved':len(misses),'group':dict(Counter(x['path'].split('/')[0] for x in plan)),'donors':dict(Counter(x['donor'] for x in plan)),'reasons':dict(Counter(x['status'] for x in unresolved)),'largest':sorted([(x['bytes'],x['path']) for x in plan],reverse=True)[:12]}
(w/'PREVIEW.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
