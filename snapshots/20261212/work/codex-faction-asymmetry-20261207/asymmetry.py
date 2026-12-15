from pathlib import Path
from collections import defaultdict,Counter
import hashlib,json,re,csv,zipfile
W=Path(__file__).parent
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
def read(p):
 b=(M/p).read_bytes()
 return b.decode('utf-16' if b[:2] in (b'\xff\xfe',b'\xfe\xff') else 'cp1252',errors='replace')
def grab(s,k):
 out={}
 for i,l in enumerate(s.splitlines(),1):
  a=l.partition(';')[0].split(None,1)
  if len(a)!=2:continue
  if a[0]==k:out[a[1].strip()]=v={'line':i}
  elif out:v[a[0]]=a[1].strip()
 return out
edu='export_descr_unit.txt'; edb='export_descr_buildings.txt'; fac='descr_sm_factions.txt'
model='unit_models/battle_models.modeldb'; loc='text/english/export_units.txt'
def token(s):return [a.strip() for a in s.split(',') if a.strip()]
units=grab(read(edu),'type'); factions={k.split(',',1)[0].strip():v for k,v in grab(read(fac),'faction').items()}
modelrows=read(model).splitlines()
E=defaultdict(list)
building=level=''
for i,l in enumerate(read(edb).splitlines(),1):
 if m:=re.match(r'^\s*building\s+(\w+)\s*$',l):
  building=m[1];level=''
 if m:=re.match(r'^\s*(\w+)\s+(?:city|castle|settlement_min)\b',l):level=m[1]
 m=re.match(r'^\s*recruit_pool\s+"([^"]+)"\s+(\S+\s+\S+\s+\S+\s+\S+)\s*(.*)',l)
 if not m:continue
 owner=re.search(r'\bfactions\s*{([^}]*)}',m[3])
 E[m[1]].append(dict(line=i,building=building,level=level,owners=set(re.findall(r'\w+',owner[1])) if owner else set(),pool=m[2],conditions=m[3].strip()))
texts=defaultdict(list)
for match in re.finditer(r'(?m)^\{([^}\n]+)\}[ \t]*([^\r\n]*)',read(loc)):texts[match[1]].append(match[2].strip())
lookup={}
for i,l in enumerate(modelrows):
 m=re.fullmatch(r'(\d+)\s+(\S+)\s+\d+\s+\d+',l.strip())
 if m and len(m[2])==int(m[1]):
  lookup[m[2].lower()]=i
families={
'western civic':['Town Militia','DLVA leon Town Militia'],
'east European civic':['EE Town Militia'],
'Islamic/East/Eastern & West African civic (only existing owners; visually check regional fit)':['ME Town Militia','Saracen Militia','Ahdath Militiaa','Urban Militia','DLVA abbasids Saracen Militia'],
'Italian civic':['Italian Militia','DLVA lombard_league Italian Militia'],
'western spear':['Spear Militia','Levy Spearmen','Sergeant Spearmen','DLVA denmark Spear Militia','DLVA tripoli Sergeant Spearmen','DLVA sicily Sergeant Spearmen'],
'Italian spear':['Italian Spear Militia','DLVA siena Italian Spear Militia'],
'Greek/Cilician spear':['SE Spear Militia','Armenian Militia'],
'east European/steppe border spear':['EE Spear Militia','Baltic Spearmen','Kartlian Spearmen'],
'ME/African spear (only existing owners; visually check regional fit)':['ME Spear Militia','ME Levy Spearmen','Berber Spearmen','Lamtuna Spearmen','Nubian Spearmen','Bedouinspearmen'],
'Mesoamerican spear':['Aztec Spearmen'],
'western missile':['Archer Militia','Crossbow Militia','DLVA aragon Crossbow Militia','DLVA portugal Crossbow Militia','DLVA england Peasant Archers','Peasant Archers','Peasant Crossbowmen','Pavise Crossbow Militia','Genoese Crossbow Militia'],
'eastern/Greek missile':['EE Archer Militia','EE Crossbow Militia','S Archer Militia'],
'ME/African missile (only existing owners; visually check regional fit)':['ME Archer Militia','ME Crossbow Militia'],
'Americas missile (guard/army supplemental only)':['Sinew-Backed Archers','Woodland Stalkers','Heavy Atlatl Warriors']
}
for group,names in list(families.items()):
 assert all(n in units for n in names),[n for n in names if n not in units]
def findmodel(n,f):
 i=lookup.get(n.casefold());
 if i is None:return 'model header missing'
 base=next((q for q in range(i+1,min(i+20,len(modelrows))) if re.fullmatch(r'\d+',modelrows[q].strip())),None)
 if base is None:return f'model {i+1}, table unparsed'
 n=int(modelrows[base].strip())
 owned={}
 for k in range(n):
  j=base+1+4*k
  own=modelrows[j].split(maxsplit=1)
  if len(own)!=2:return f'model {i+1}, table unparsed'
  owned[own[1].strip()]=modelrows[j+1:j+4]
 fx=f if f in owned else factions[f]['culture'] if factions[f]['culture'] in owned else None
 if fx is None:return f'model {i+1}, no exact/culture texture assignment'
 evidence=[]
 for x in modelrows[i+1:base]:
  q=re.search(r' (unit_models/.*?\.mesh)\s+\d+\s*$',x,re.I)
  if q:evidence.append(q[1])
 for x in owned[fx]:
  q=re.search(r' (unit_(?:models|sprites)/.*)$',x,re.I)
  if q:evidence.append(q[1])
 missing=[x for x in evidence if not (M/x).is_file()]
 return f'model {i+1}, texture {fx}, {len(evidence)-len(missing)}/{len(evidence)} mod-local'+(' missing: '+ ' | '.join(missing) if missing else '')
def exactpaths(d,f,kind):
 folder,n=('units','#'+d+'.tga') if kind=='card' else ('unit_info',d+'_info.tga')
 for owner in [f,factions[f]['culture']]:
  p=M/'ui'/folder/owner/n
  if p.is_file():return str(p.relative_to(M))
 return ''
def binding(f,u,group):
 a=units[u];d=a['dictionary'];m=a['soldier'].split(',')[0];classes=a.get('armour_ug_models',m).split(',')
 flags=[]
 modelst=' | '.join(findmodel(x.strip(),f) for x in dict.fromkeys(classes))
 pools=[x for x in E[u] if not x['owners'] or f in x['owners'] or factions[f]['culture'] in x['owners']]
 card=exactpaths(d,f,'card');info=exactpaths(d,f,'info')
 if not card or not info:flags.append('signature runtime alias to verify' if d.startswith('DLVA_Sig_') else 'missing card/info candidate')
 if 'missing' in modelst or 'unparsed' in modelst or 'no exact/culture' in modelst:flags.append('model files/texture review')
 if not pools:flags.append('no explicit applicable EDB row found')
 if 'is_peasant' in token(a.get('attributes','')):flags.append('not regular garrison: is_peasant')
 if len(token(a.get('ownership','')))==1:flags.append('faction-local only')
 return dict(faction=f,culture=factions[f]['culture'],role=group,unit=u,edu_line=a['line'],dictionary=d,title=' | '.join(texts[d]),localization_complete=all(any(texts[d+s]) for s in ('','_descr','_descr_short')),era0=a.get('era 0','see raw EDU'),soldier=m,models=modelst,card=card,info=info,edb_pool_count=len(pools),edb_first=' | '.join(f"{p['line']} {p['building']}/{p['level']}: {p['pool']} {p['conditions']}" for p in pools[:3]),flags='; '.join(flags))
west={
'england':('Town Militia','Spear Militia','Archer Militia','DLVA england Peasant Archers','Levy Spearmen'),
'france':('Town Militia','Spear Militia','Crossbow Militia','Peasant Archers','Sergeant Spearmen'),
'castile':('Town Militia','Spear Militia','Crossbow Militia','Peasant Archers','DLVA leon Town Militia'),
'portugal':('Town Militia','Spear Militia','DLVA portugal Crossbow Militia','Peasant Archers','Swordsmen Militia'),
'aragon':('Town Militia','Spear Militia','DLVA aragon Crossbow Militia','Peasant Archers','Swordsmen Militia'),
'leon':('DLVA leon Town Militia','Spear Militia','Crossbow Militia','Peasant Archers','Town Militia'),
'navarre':('Town Militia','Spear Militia','Crossbow Militia','Peasant Archers','Swordsmen Militia'),
}
def owned(u,f):
 return f in token(units[u].get('ownership','')) or factions[f]['culture'] in token(units[u].get('ownership',''))
def write(n,rows):
 with (W/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)

import csv,re,collections,itertools,hashlib,json
C='world/maps/campaign/imperial_campaign/descr_strat.txt'
S=read(C)
def scrape(k):
 m=re.search(rf'(?ms)^{k}[ \t]*\r?\n(.*?)^end[ \t]*\r?$',S)
 return re.findall(r'(?m)^[ \t]*([a-z]\w+)[ \t]*$',m[1])
play=scrape('playable');non=scrape('nonplayable'); unlock=scrape('unlockable')
sections={}
for m in re.finditer(r'(?ms)^faction[ \t]+([a-z_0-9]+),[^\r\n]*\r?\n(.*?)(?=^faction\s|^; >>>|^; >--|\Z)',S):sections[m[1]]=m[2]
print('play',len(play),'unlock',len(unlock),'non',len(non),'strat sections',len(sections))
fs=list(dict.fromkeys(play+unlock))
assert len(fs)==len(play)+len(unlock) and all(f in factions and f in sections for f in fs)
def cats(a):
 c=a.get('category');cl=a.get('class');p=token(a.get('stat_pri',''))
 if c=='siege' or cl=='artillery':return 'siege'
 if c=='ship':return 'naval'
 m=p[2].lower() if len(p)>2 else ''
 if 'gun' in m or 'bullet' in m or 'musket' in m or 'pistol' in m:return 'gunpowder'
 if c=='cavalry':
  if cl in ('missile','skirmish'):return 'mounted ranged'
  return 'shock cavalry' if cl=='heavy' else 'light cavalry'
 if c=='infantry':
  if cl=='spearmen' or 'long_pike' in a.get('stat_pri_attr',''):return 'spear/pike'
  if cl=='skirmish' or (len(p)>5 and p[5]=='thrown'):return 'foot skirmish'
  if cl=='missile':return 'crossbow infantry' if 'bolt' in m or 'crossbow' in m else 'bow infantry'
  return 'heavy melee infantry' if cl=='heavy' else 'light melee infantry'
 return 'other'
def kit(a):
 return '|'.join([cats(a),a.get('mount',''),a.get('soldier','').split(',')[0].lower(),a.get('stat_pri',''),a.get('stat_sec',''),a.get('stat_pri_armour',''),a.get('formation','')])
def regular(u,a):
 attrs=token(a.get('attributes',''))
 return a.get('category') in ('infantry','cavalry','siege') and not any(x in attrs for x in ('general_unit','mercenary_unit')) and 'bodyguard' not in u.lower()
def fields(f):
 text=sections[f]
 first=re.split(r'(?m)^character[ \t]+',text,maxsplit=1)[0]
 structures=set(re.findall(r'(?m)^\s*type[ \t]+(\w+)[ \t]+(\w+)[ \t]*\r?$',first))
 settlements=len(re.findall(r'(?m)^\s*region[ \t]+\w+',first))
 army=collections.Counter()
 for l in text.splitlines():
  m=re.search(r'^\s*unit[ \t]+(.+?)[ \t]+exp[ \t]+',l)
  if m: army[m[1].strip()]+=1
 return structures,settlements,army
profiles={}; opening={}; fleet={}; tags=collections.defaultdict(list); missing=[]
for f in fs:
 bs,sc,ast=fields(f)
 own={u for u,a in units.items() if regular(u,a) and (f in token(a.get('ownership','')) or factions[f]['culture'] in token(a.get('ownership','')))}
 pools={}
 for u in own:
  match=[r for r in E[u] if f in r['owners'] or factions[f]['culture'] in r['owners'] or not r['owners']]
  if match:
   pools[u]=match
 early={u for u,pp in pools.items() if any((r['building'],r['level']) in bs for r in pp)}
 # EDB conditions are preserved as written; opening-building intersection is a ceiling, not verified recruitment.
 def normalized(names):
  return {kit(units[u]) for u in names}
 native_kit=normalized(own)
 early_kit=normalized(early)
 used=collections.Counter()
 for u,n in ast.items():
  if u not in units:missing.append((f,u,n));continue
  if regular(u,units[u]):used[cats(units[u])]+=n
 roles=collections.Counter(k.split('|',1)[0] for k in early_kit)
 broadroles=collections.Counter(k.split('|',1)[0] for k in normalized(pools))
 # Exclude siege/guns and peasants from judging alternate ordinary opening forces.
 supported={u for u in early if cats(units[u]) not in ('siege','gunpowder','other') and 'is_peasant' not in token(units[u].get('attributes',''))}
 regular_roles=collections.Counter(k.split('|',1)[0] for k in normalized(supported))
 profile=(bs,sc,ast,used,roles,broadroles,own,pools,early,native_kit,early_kit,supported,regular_roles)
 profiles[f]=profile
 for k in normalized(supported):tags[k].append(f)
 opening[f]=normalized(supported)
def near(a,b):
 return len(a&b)/len(a|b) if a|b else 0
ranked={}
for f in fs:
 p=profiles[f]; sc=p[1]; rr=p[12]
 candidates=sorted(((near(opening[f],opening[q]),q) for q in fs if f!=q),key=lambda x:(-x[0],x[1]))
 best=candidates[:3];n=len(opening[f]); maxj=best[0][0]
 priority='P0 verify local roster access' if sc==0 or n==0 else 'P1 one opening pattern / missing support' if len(rr)<2 else 'P2 mechanically flattened shortlist' if maxj>=.8 and n>=3 else 'P3 differentiation playtest'
 ranked[f]=(priority,best)
 print('',end='')
def out(n,rows):
 with (W/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def compact(counter):return ' | '.join(f'{k}={v}' for k,v in sorted(counter.items(),key=lambda x:(-x[1],x[0])))
ledger=[]; exact=[]
for f,p in profiles.items():
 bs,sc,ast,used,er,br,own,pools,early,_,_,supported,rr=p
 priority,best=ranked[f]
 distinctive=[u for u in supported if len(tags[kit(units[u])])<=3]
 weak=[r for r in br if r not in rr and r not in ('siege','gunpowder','other')]
 capabilities=' | '.join(r for r,_ in rr.most_common(3)) or 'not evidenced'
 first='field-test strongest opening role plus inexpensive support' if rr else 'verify first access through actual town, castle, or local modifiers'
 alternate='develop a second build around different tempo/position or unlock, not a mirror counter' if len(rr)>=2 else 'check later recruitment or reinforce diplomacy, local hire, and withdrawal alternatives before proposing extra core units'
 ledger.append(dict(faction=f,culture=factions[f]['culture'],priority=priority,starting_settlements=sc,starting_regular_army_roles=compact(used),all_edb_land_combat_units=len(pools),opening_building_join_count=len(early),opening_regular_nonpeasant_options=len(supported),opening_distinct_kits=len(opening[f]),opening_roles=compact(rr),recruitable_potential_all_tiers=compact(br),later_only_roles=' | '.join(sorted(weak)),rare_kit_candidates=' | '.join(sorted(distinctive)),potential_identity_from_opening=capabilities,nearest_opening_kit_overlap=' | '.join(f'{q}:{score:.3f}' for score,q in best if score),test_primary=first,test_alternate=alternate))
 for u in sorted(early):
  matches=[r for r in pools[u] if (r['building'],r['level']) in bs]
  exact.append(dict(faction=f,unit=u,role=cats(units[u]),edu_line=units[u]['line'],base_model=units[u]['soldier'].split(',')[0],dictionary=units[u]['dictionary'],opening_regular_nonpeasant=u in supported,kit_hash=hashlib.sha256(kit(units[u]).encode()).hexdigest()[:16],matched_building_rows=' | '.join(f"{r['line']} {r['building']}/{r['level']} {r['conditions']}" for r in matches)))
pairs=[]
for f,q in itertools.combinations(sorted(fs),2):
 a=opening[f];b=opening[q]
 score=near(a,b)
 if score<.75 or min(len(a),len(b))<3: continue
 shared=a&b
 pairs.append(dict(faction_a=f,faction_b=q,culture_a=factions[f]['culture'],culture_b=factions[q]['culture'],same_kit_percentage=round(score*100,2),exact_equal=a==b,distinct_a=len(a),distinct_b=len(b),shared_kits=len(shared),shared_roles=compact(collections.Counter(k.split('|',1)[0] for k in shared)),verification='conditional opening-building ceiling; test live, not an instruction to add counters'))
out('ACTIVE-FACTION-ASYMMETRY-LEDGER.csv',ledger)
out('OPENING-ROLE-SOURCE-JOINS.csv',exact)
if pairs:out('HIGH-OVERLAP-PAIRS.csv',sorted(pairs,key=lambda r:(-r['same_kit_percentage'],r['faction_a'],r['faction_b'])))
membership={'playable':len(play),'unlockable':len(unlock),'nonplayable':len(non),'sections':len(sections),'active_audited':len(ledger),'priorities':dict(collections.Counter(r['priority'] for r in ledger)),'pairs_over_75':len(pairs),'exact_equal_pairs':sum(r['exact_equal'] for r in pairs),'opening_source_rows':len(exact),'input_sha256':{p:hashlib.sha256((M/p).read_bytes()).hexdigest() for p in [C,edu,edb,fac]}}
(W/'COUNTS-AND-SOURCE-SHA256.json').write_text(json.dumps(membership,indent=2),encoding='utf-8')
print(json.dumps(membership,indent=2))



