from pathlib import Path
import csv, re, hashlib, json, collections, struct
W=Path(__file__).parent
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
 b=p.read_bytes()
 return b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'cp1252',errors='replace')
def blocks(p,start):
 out=[]
 for l in read(p).splitlines():
  l=l.split(';',1)[0].strip(); a=l.split(None,1)
  if len(a)!=2:continue
  k,v=a
  if k==start:out.append({})
  if out:out[-1][k]=v
 return out
def write(n,rows):
 if rows:
  with (W/n).open('w',encoding='utf-8-sig',newline='') as f:
   w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
e=M/'export_descr_unit.txt';t=M/'text/english/export_units.txt'; f=M/'descr_sm_factions.txt'
u=[x for x in blocks(e,'type') if 'dictionary' in x]; factions={a['faction']:a.get('culture','') for a in blocks(f,'faction')}
culture=collections.defaultdict(set)
for x,y in factions.items():culture[y].add(x)
keys=collections.defaultdict(list)
for m in re.finditer(r'(?m)^\s*\{([^}\r\n]+)\}([^\r\n]*)',read(t)):keys[m[1]].append(m[2].strip())
kl=collections.defaultdict(list)
for k in keys:kl[k.casefold()].append(k)
dirs={kind:{x.name.casefold():x for x in (M/'ui'/sub).iterdir() if x.is_dir()} for kind,sub in [('card','units'),('info','unit_info')]}
assets={}; by_sha=collections.defaultdict(set); asset_errors=[]; formats=collections.Counter()
for kind,folders in dirs.items():
 for folder,p in folders.items():
  for a in p.glob('*.tga'):
   filename=a.stem
   if kind=='card' and not filename.startswith('#'):continue
   if kind=='info' and not filename.casefold().endswith('_info'):continue
   token=filename[1:] if kind=='card' else filename[:-5]
   b=a.read_bytes(); h=hashlib.sha256(b).hexdigest()
   meta=(0,0,0,0) if len(b)<18 else (*struct.unpack_from('<HHBB',b,12),)
   x,y,depth,alpha=meta; typ=b[2] if len(b)>2 else 0
   if not x or not y or typ not in (1,2,3,9,10,11) or depth not in (8,15,16,24,32):
    asset_errors.append(dict(path=str(a.relative_to(M)), dimensions=f'{x}x{y}',depth=depth,image_type=typ))
   formats[kind,x,y,depth]+=1
   assets[kind,folder,token.casefold()]=(h,a,meta)
   by_sha[kind,h].add(token)
target_dir=W.parent/'codex-art-text-install-20261206'
targets=json.loads((target_dir/'UNIT-ART-TARGETS.json').read_text(encoding='utf-8-sig'))
summary=collections.Counter(); results=[]; gaps=[]; pairs=[]; duplicates=[]; issues=[]; case_groups=collections.defaultdict(list)
for key in (a['dictionary'] for a in u):case_groups[key.casefold()].append(key)
stock=dict(); referenced=set()
for a in u:
 d=a['dictionary']; dl=d.casefold(); mode=a.get('category',''); cls=a.get('class',''); attrs=a.get('attributes',''); mount=a.get('mount',''); model=a.get('soldier','').split(',')[0].strip()
 raw=[v.strip() for v in a.get('ownership','').split(',') if v.strip()]
 own=sorted(set.union(set(),*({v} if v in factions else culture[v] for v in raw))); unknown=[v for v in raw if v not in factions and v not in culture]
 fields={}; problems=[]
 for suffix,label in [('', 'title'),('_descr','long'),('_descr_short','short')]:
  k=d+suffix
  fields[label]=' | '.join(keys[k])
  if not keys[k] or not any(keys[k]):
   candidate=','.join(kl[k.casefold()])
   problems.append(f'{label}: '+(f'case-only localization key ({candidate})' if candidate else 'missing/blank exact key'))
  elif len(keys[k])>1:problems.append(f'{label}: duplicate key x{len(keys[k])}')
 if len(case_groups[dl])>1:problems.append("EDU dictionary reused: "+'|'.join(case_groups[dl]))
 if unknown:problems.append('Unknown ownership token: '+','.join(unknown))
 if not own:problems.append('Empty expanded owner set')
 title=fields['title']
 low=title.lower()
 if mode not in ('ship','siege','non_combatant') and title:
  if re.search(r'\b(foot|dismounted)\b',low) and mode=='cavalry':problems.append('title/gameplay: Foot/Dismounted vs cavalry')
  if re.search(r'\b(mounted|horsemen|horse archers|camel riders)\b',low) and not re.search(r'\b(dismounted|anti.mounted)\b',low) and mode=='infantry':problems.append('title/gameplay: Mounted/Horsemen/Camel Riders vs infantry')
  if 'peasant' in low and 'is_peasant' not in attrs:problems.append('title/gameplay: Peasant title without is_peasant (review only)')
 if problems:issues.append(dict(dictionary=d,type=a['type'],title=title,category=mode,game_class=cls,soldier=model,mount=mount,weapon=a.get('stat_pri',''),issue='; '.join(problems),long=fields['long'],short=fields['short']))
 states=collections.Counter()
 for owner in own:
  cul=factions[owner]
  for kind in dirs:
   options=list(dict.fromkeys([owner,cul,'mercs','mercenaries','generic','common']))
   evidence=[(q,assets[kind,q,dl]) for q in options if (kind,q,dl) in assets]
   exact=[(q,v) for q,v in evidence if q==owner]
   where,state=(exact[0],'exact-faction') if exact else ((evidence[0],'culture-only' if evidence[0][0]==cul else 'generic-folder-only') if evidence else (('',None),'unresolved-local'))
   q,v=where
   states[kind,state]+=1; summary[kind,state]+=1
   if v:
    h,p,meta=v
    referenced.add((kind,q,dl))
   else:
    h='';p='';meta=(0,0,0,0)
   paths=' | '.join(str(x[1][1].relative_to(M)) for x in evidence)
   if state!='exact-faction':
    gaps.append(dict(dictionary=d,type=a['type'],title=title,faction=owner,culture=cul,kind=kind,state=state,local_candidates=paths))
   if state in ('exact-faction','culture-only'):
    donors=sorted(s for s in by_sha[kind,h] if s.casefold()!=dl)
    if donors:
     sig=d.startswith('DLVA_Sig_')
     intended=[s for s in donors if sig and re.search(r'_(?:'+re.escape(s)+r')$',d,re.I)]
     pairs.append(dict(dictionary=d,type=a['type'],title=title,faction=owner,kind=kind,path=str(p.relative_to(M)),sha256=h,classification='signature base alias pattern' if intended else 'cross-dictionary identical bytes; visual review',donor_dictionaries=' | '.join(donors),signature_base_candidates=' | '.join(intended)))
 results.append(dict(dictionary=d,type=a['type'],title=title,description=fields['long'],short=fields['short'],category=mode,game_class=cls,model=model,mount=mount,attributes=attrs,primary=a.get('stat_pri',''),raw_ownership=', '.join(raw),expanded_faction_count=len(own),**{f'{k}_{z}':states[k,z] for k in dirs for z in ('exact-faction','culture-only','generic-folder-only','unresolved-local')}))
write('UNIT-ART-TEXT-COVERAGE.csv',results)
write('NON-EXACT-ART-SLOTS.csv',gaps)
write('TEXT-AND-IDENTITY-FLAGS.csv',issues)
write('IDENTICAL-CROSS-DICTIONARY-ASSETS.csv',pairs)
write('TGA-HEADER-FLAGS.csv',asset_errors)
out=dict(inputs={str(p.relative_to(M)):sha(p) for p in [e,t,f]},edu=len(u),dictionaries=len(case_groups),factions=len(factions),assets=len(assets),invalid_headers=len(asset_errors),scope={f'{k}:{z}':n for (k,z),n in summary.items()},non_exact_slots=len(gaps),duplicate_art=len(pairs),duplicate_base_alias=sum(x['classification'].startswith('signature') for x in pairs),text_flag_rows=len(issues),formats={str(k):n for k,n in formats.items()})
(W/'COUNTS.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in out.items() if k!='formats'},indent=2))

