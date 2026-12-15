import csv,re,sys,hashlib,json,difflib,collections
from pathlib import Path
D,O=map(Path,sys.argv[1:]);O.mkdir(parents=True,exist_ok=True)
assert not O.resolve().is_relative_to(D.resolve())
read=lambda p:(D/p).read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
SB='world/maps/campaign/imperial_campaign/descr_strat.txt'
EB='export_descr_buildings.txt';EU='export_descr_unit.txt';FF='descr_sm_factions.txt'
inputs={p:read(p) for p in (SB,EB,EU,FF)}
scene,edb,edu,factiondb=[inputs[p].decode('latin1') for p in (SB,EB,EU,FF)]
text=read('text/english/export_units.txt').decode('utf-16')
strings=dict(re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)',text))
def fields(b):
 return {m[1].strip():m[2].strip() for m in re.finditer(r'(?m)^([A-Za-z_0-9]+(?: [0-9])?)[ \t]+([^;\r\n]+)',b)}
def records(t,k):
 return [fields(b) for b in re.split(fr'(?m)(?=^{k}[ \t]+)',t) if b.startswith(k)]
U={f['type']:f for f in records(edu,'type')}
F={f['faction'].split(',')[0].strip():f['culture'] for f in records(factiondb,'faction') if 'culture' in f}
def toks(x):return {i.strip() for i in x.split(',') if i.strip()}
def own(f,u):return bool({f,F[f]} & toks(U[u].get('ownership','')))
def roles(u):
 k=U[u];ca=k.get('category','');cl=k.get('class','');attr=toks(k.get('attributes',''))
 if 'is_peasant' in attr or re.search(r'\bpeasants?\b',u,re.I):return 'levy'
 if 'general_unit' in attr or 'bodyguard' in u.lower():return 'bodyguard'
 if ca=='infantry':return 'foot missile' if cl in ('missile','skirmish') else 'line infantry'
 if ca=='cavalry':return 'mounted missile' if cl in ('missile','skirmish') else 'shock cavalry'
 return ca
def cost(u):
 v=U[u].get('stat_cost','').split(',')
 return (int(v[1]),int(v[2])) if len(v)>2 and v[1].strip().isdigit() and v[2].strip().isdigit() else (9999,9999)
good_roles={'foot missile','line infantry','mounted missile','shock cavalry'}
play_split=re.search(r'(?m)^playable[ \t]*\r?\n([\s\S]*?)^end\b',scene)
active=[w for w in re.findall(r'(?m)^[ \t]*(\w+)[ \t]*\r?$',play_split[1])]
assert len(active)==len(set(active))==156 and set(active)<=set(F)
strat=scene.partition('; >>>> start of regions section')[0]
starts={};stored={};nregions={}
for b in re.split(r'(?m)(?=^faction[ \t]+)',strat):
 q=re.match(r'^faction[ \t]+(\w+),',b)
 if not q or q[1] not in active:continue
 f=q[1]; z=None; starts[f]=collections.defaultdict(set); stored[f]=collections.Counter();tally=set()
 for l in b.splitlines():
  if re.match(r'^settlement\b',l):z=None
  if q:=re.match(r'^[ \t]+region[ \t]+(\w+)',l):z=q[1];tally.add(z)
  if q:=re.match(r'^[ \t]+type[ \t]+(\S+)[ \t]+(\S+)',l):
   if z: starts[f][(q[1],q[2])].add(z)
  if q:=re.match(r'^[ \t]*unit[ \t]+(.+?)[ \t]+exp[ \t]',l):stored[f][q[1]]+=1
 nregions[f]=len(tally)
assert set(starts)==set(active)
pool_rx=re.compile(r'^[ \t]*recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(\d+)(.*)$')
own_rx=re.compile(r'^\s+requires\s+factions\s*\{([^}]*)\}(.*)$')
level_rx=re.compile(r'^[ \t]+([\w+]+)[ \t]+(?:city|castle)[ \t]+requires\b')
def collect(ed):
 chain=lv=''; rows=[]; se={}
 for idx,l in enumerate(ed.splitlines(keepends=True)):
  line=l.rstrip('\r\n').partition(';')[0]
  if q:=re.match(r'^building[ \t]+(\w+)',line):chain=q[1];lv=''
  if q:=level_rx.match(line):lv=q[1]
  if chain and lv and line.strip()=='capability':
   se.setdefault((chain,lv),idx+2)
  if q:=pool_rx.match(line):
   own=own_rx.match(q[6]); fs=toks(own[1]) if own else None
   cond=own[2].strip() if own else q[6].strip()
   rows.append((idx,(chain,lv),q[1],fs,cond,float(q[2]),float(q[3]),float(q[4]),int(q[5])))
 return rows,se
native,insertions=collect(edb)
assert len(native)>3900,(len(native),len(insertions))
assert all(r[2] in U for r in native)
def eligible_pools(f,rows=native):
 return [r for r in rows if own(f,r[2]) and (r[3] is None or bool({f,F[f]}&r[3]))]
def open_pools(f,rows=native):
 return [r for r in eligible_pools(f,rows) if r[1] in starts[f] and r[5]>0 and roles(r[2]) in good_roles]
base_model=read('unit_models/battle_models.modeldb').decode('latin1').splitlines()
head={}
for i,l in enumerate(base_model):
 t=l.split()
 if len(t)>=2 and t[0].isdigit() and int(t[0])==len(t[1]) and re.fullmatch('[A-Za-z_][A-Za-z0-9_-]*',t[1]):
  if ((len(t)==2 and i+1<len(base_model) and re.fullmatch(r'\s*[\d.]+(?:\s+\d+)?\s*',base_model[i+1])) or
      (len(t)>2 and all(re.fullmatch(r'\d+(\.\d+)?',v) for v in t[2:]))):head[t[1].casefold()]=i
def art_model(f,name):
 i=head.get(name.casefold(),-1)
 if i<0:return 'model header: '+name
 ls=[];at=None
 for j in range(i+1,min(i+45,len(base_model))):
  if p:=re.match(r'\s*\d+\s+(.+?\.mesh)\s+\d+\b',base_model[j],re.I):ls.append(p[1])
  elif ls and base_model[j].strip().isdigit():at=j;break
 if at is None:return 'unread model geometry table: '+name
 for p in ls:
  if not (D/p.replace(chr(92),'/')).is_file():return 'mesh missing: '+p
 n=int(base_model[at].strip()); src='\n'.join(base_model[at+1:at+1+n*4+6]);o=0; skins={}
 def token():
  nonlocal o
  m=re.match(r'\s*(\d+)[ \t]',src[o:])
  if not m:raise ValueError
  o+=m.end(); nv=int(m[1]);z=src[o:o+nv];o+=nv
  if o<len(src) and not src[o].isspace():raise ValueError
  return z.replace(chr(92),'/')
 try:
  for j in range(n):
   key=token();skins[key]=(token(),token(),token())
 except ValueError:
  pass
 skin=skins.get(f,skins.get(F[f]))
 if not skin:return 'exact owner or culture skin unverified: '+name
 for p in skin:
  if not p or not (D/p).is_file():return 'skin or sprite missing: '+p
 p=D/skin[-1]
 if p.suffix.lower()=='.spr' and not any(p.parent.glob(p.stem+'_*.texture')):return 'distant sprite pages missing: '+name
 return ''
def assets(f,u):
 q=U[u];dictionary=q.get('dictionary','')
 if not dictionary or not all(strings.get(dictionary+s,'').strip() for s in ('','_descr','_descr_short')):return 'name or description missing'
 for pref,n in [('units','#'+dictionary+'.tga'),('unit_info',dictionary+'_info.tga')]:
  matching=[D/'ui'/pref/x/n for x in (f,F[f])]
  if not any(z.is_file() and z.stat().st_size>18 for z in matching):return 'art slot missing: '+pref+' '+dictionary
 base=q.get('soldier','').split(',')[0].strip()
 for unit in dict.fromkeys([base]+[k.strip() for k in q.get('armour_ug_models','').split(',') if k.strip()]):
  if issue:=art_model(f,unit):return issue
 return ''
def kit(u):
 q=U[u];return tuple(q.get(k,'') for k in ('category','class','soldier','mount','stat_pri','stat_sec','stat_pri_armour','formation'))
def canon_unit(u):return strings.get(U[u].get('dictionary',''),u).strip()
with_open={f:open_pools(f) for f in active}
sig=lambda f:f'DLVA {f} '
openkit={f:frozenset(kit(r[2]) for r in v) for f,v in with_open.items()}
groups=collections.defaultdict(list)
for f,k in openkit.items():
 if len(k)>=3:groups[k].append(f)
proposed={}; checks=[]; ledger=[]; held={}
for f in active:
 starter=with_open[f]; old=eligible_pools(f)
 ownset=[u for u in U if own(f,u) and roles(u) in good_roles]
 sigs=[u for u in ownset if u.startswith(sig(f))]
 onmap=[u for u,_ in stored[f].most_common() if u in ownset]
 early_u=list(dict.fromkeys(r[2] for r in starter))
 later=sorted(set(r[2] for r in old if r[2] in ownset)-set(early_u),key=lambda k:(0 if k in sigs else 1,cost(k),k))
 primary=list(collections.Counter(roles(u) for u in (early_u or onmap or ownset)).most_common())
 status='preserve starter and test distinct builds' if starter else 'opening access requires review'
 if starter and all(r[4] for r in starter):status='opening role conditional: verify live gates'
 if starter and len(openkit[f])>=3 and len(groups[openkit[f]])>1:status='opening mirror: preserve until faction test'
 if not starter:
  # A single, already-used exact unit; no new ownership, brand-new unit, or borrowed elite.
  possible=[]
  for u in onmap:
   cc,up=cost(u)
   if not (cc<=1400 and up<=250):continue
   if re.search(r'elite|guard|cannon|gun|musk|arquebus|knight|elephant|grenad|rocket|janissar|imperial|royal|noble|lancer',u,re.I):continue
   # Let an existing mounted missile army keep its identity if an eligible modest mounted recruit exists.
   rs=[r for r in old if r[2]==u and r[3] is not None and (not r[4] or re.fullmatch(r'and\s+region_religion\s+\w+\s+\d+',r[4]))]
   if not rs:continue
   rs.sort(key=lambda r:(r[1] not in starts[f],bool(r[4]),r[0]))
   for r in rs:
    if r[1] not in starts[f]:
     possible.append((u,r));break
  possible.sort(key=lambda P:(roles(P[0])!=('mounted missile' if primary and primary[0][0]=='mounted missile' else 'line infantry'),cost(P[0]),-stored[f][P[0]],P[0]))
  suitable=sorted([K for K in starts[f] if K[0] in ('core_building','core_castle_building') and K in insertions],key=lambda K:(-len(starts[f][K]),K))
  for u,r in possible[:14]:
   why=assets(f,u) if suitable else 'no opening core building placement'
   if not why and len(starts[f][suitable[0]])>4:
    why='one pool would open across more than four starting settlements; scope a recruiting centre'
   if not why and re.search(r'\bAztec\b',canon_unit(u),re.I) and f!='mexica':
    why='existing art and ownership match, but the Aztec label is not this faction'
   if not why and f in ('perm','mordvins') and re.search(r'\b(Baltic|Lithuanian)\b',canon_unit(u),re.I):
    why='scout a locally named Volga or Ural roster before promoting this unit'
   if not why and f=='manden' and re.search(r'\bBerber\b',canon_unit(u),re.I):
    why='do not generalize an existing Berber unit into the Manden starter'
   if not why and f=='alania' and re.search(r'\bKartlian\b',canon_unit(u),re.I):
    why='do not generalize an existing Kartlian unit into the Alan starter'
   if why:held.setdefault(f,[]).append(u+': '+why)
   checks.append(dict(faction=f,unit=u,role=roles(u),donor_chain='/'.join(r[1]),donor_gate=r[4],result=why or 'passed source and art gate'))
   if not why:
    key=suitable[0]; proposed[f]=dict(unit=u,key=key,donor_line=r[0]+1,gate=r[4],regions=sorted(starts[f][key]),recruit_cost=cost(u)[0],upkeep=cost(u)[1])
    status='scoped starter candidate (existing battle role)'
    break
 if not starter and f not in proposed and held.get(f):status='held: '+held[f][0].split(': ',1)[1]
 ledger.append(dict(faction=f,culture=F[f],settlements=nregions[f],opening_units='; '.join(early_u),opening_roles='; '.join(q for q,_ in primary) if early_u else '',opening_verified_unconditional=sum(not r[4] for r in starter),preplaced_role='; '.join(q for q,_ in collections.Counter(roles(u) for u in onmap).most_common()),owned_land=len(ownset),owned_signatures='; '.join(canon_unit(u) for u in sigs),later_path_examples='; '.join(canon_unit(u) for u in later[:5]),opening_uncovered_roles='; '.join(sorted(good_roles-set(roles(u) for u in early_u))),mirror_peers='; '.join(z for z in groups[openkit[f]] if z!=f) if len(openkit[f])>=3 else '',disposition=status))
additions=collections.defaultdict(list)
lines=edb.splitlines(keepends=True)
for f,b in sorted(proposed.items()):
 k=b['key'];at=insertions[k];assert lines[at-1].strip()=='{';nl='\r\n' if lines[at-1].endswith('\r\n') else '\n'
 assert not any(r[1]==k and r[2]==b['unit'] for r in eligible_pools(f))
 suffix=(' '+b['gate']) if b['gate'] else ''
 additions[at].append(f'                recruit_pool "{b["unit"]}" 1 0.30 2 0 requires factions {{ {f}, }}{suffix}{nl}')
new=''.join(''.join(additions[i])+l for i,l in enumerate(lines))
candidate=new.encode('latin1')
nrows,_=collect(new)
assert len(nrows)==len(native)+len(proposed)
# Removing precisely the new lines reconstructs the old byte stream, no collateral pool or unit changes.
out=new.splitlines(keepends=True)
ix=0;recovered=[]
for i,l in enumerate(lines):
 assert out[ix:ix+len(additions[i])]==additions[i]
 ix+=len(additions[i]);recovered.append(out[ix]);ix+=1
assert ix==len(out) and ''.join(recovered).encode('latin1')==inputs[EB]
assert all(len(v['regions'])<=4 for v in proposed.values())
assert all(own(f,v['unit']) and not assets(f,v['unit']) for f,v in proposed.items())
for f,b in proposed.items():
 assert not with_open[f]
 post=open_pools(f,nrows)
 assert len(post)==1 and post[0][2]==b['unit']
def write(name,seq):
 if not seq:return
 with (O/name).open('w',encoding='utf-8-sig',newline='') as stream:
  w=csv.DictWriter(stream,fieldnames=list(seq[0]));w.writeheader();w.writerows(seq)
write('FULL-ROSTER-DISPOSITION.csv',ledger);write('STARTER-ASSET-GATES.csv',checks)
(O/'export_descr_buildings.roster-candidate.txt').write_bytes(candidate)
(O/'ROSTER-REVIEW.diff').write_bytes(b''.join(difflib.diff_bytes(difflib.unified_diff,inputs[EB].splitlines(keepends=True),candidate.splitlines(keepends=True),fromfile=b'installed',tofile=b'candidate')))
summary={'inputs':{p:sha(b) for p,b in inputs.items()},'candidate':sha(candidate),'playable':len(active),'edb_rows':len(native),'opening_zero_before':sum(not x for x in with_open.values()),'opening_zero_after':sum(not open_pools(f,nrows) for f in active),'dispositions':dict(collections.Counter(r['disposition'] for r in ledger)),'proposed':proposed,'held':{f:v for f,v in held.items() if not with_open[f] and f not in proposed},'installed':False,'engine_test':False}
(O/'ROSTER-RECEIPT.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
