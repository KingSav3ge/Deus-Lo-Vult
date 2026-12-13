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
units=grab(read(edu),'type'); factions=grab(read(fac),'faction')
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
world=[binding(f,u,g) for f in factions for g,ns in families.items() for u in ns if owned(u,f)]
write('WORLD-ROLE-CANDIDATES.csv',world)
west_rows=[]
for f,ns in west.items():
 for g,u in zip(['civic','shared spear','primary ranged town','secondary ranged','retained local/supplemental'],ns):
  assert owned(u,f),(f,u)
  west_rows.append(binding(f,u,g))
write('WESTERN-TEMPLATE.csv',west_rows)
write('WORLD-COVERAGE-SUMMARY.csv',[dict(faction=f,culture=factions[f]['culture'],civic=' | '.join(r['unit'] for r in world if r['faction']==f and 'civic' in r['role']),spear=' | '.join(r['unit'] for r in world if r['faction']==f and 'spear' in r['role']),missile=' | '.join(r['unit'] for r in world if r['faction']==f and 'missile' in r['role'])) for f in factions])
h={p:hashlib.sha256((M/p).read_bytes()).hexdigest() for p in [edu,edb,fac,model,loc]}
(W/'SOURCE-SHA256.json').write_text(json.dumps(h,indent=2))
for r in west_rows:
 print(r['faction'],r['unit'],r['edb_pool_count'],r['flags'])
print('world',len(world),'factions',len(factions))



