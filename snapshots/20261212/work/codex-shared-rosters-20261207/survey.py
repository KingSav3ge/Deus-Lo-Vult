from pathlib import Path
import re,collections
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
def rd(p):return (M/p).read_text(encoding='cp1252',errors='replace')
def blocks(text,k):
 out={}
 for l in text.splitlines():
  a=l.partition(';')[0].split(None,1)
  if len(a)!=2:continue
  if a[0]==k:out[a[1].strip()]=v={}
  elif out:v[a[0]]=a[1].strip()
 return out
F={k:v['culture'] for k,v in blocks(rd('descr_sm_factions.txt'),'faction').items()}
U=blocks(rd('export_descr_unit.txt'),'type')
for u in ('Town Militia','EE Town Militia','ME Town Militia'):
 a=U[u]; print(u,collections.Counter(F.get(f.strip(),'UNDEFINED') for f in a['ownership'].split(',')));print(a['ownership'])
S=['england','france','portugal','castile','aragon','leon','navarre']
pool=collections.defaultdict(list)
building=level=''
for i,l in enumerate(rd('export_descr_buildings.txt').splitlines(),1):
 m=re.match(r'^\s*building\s+(\w+)',l)
 if m:building=m[1]
 m=re.match(r'^\s*(\w+)\s+(?:city|castle|settlement_min)\b',l)
 if m:level=m[1]
 m=re.match(r'^\s*recruit_pool\s+"([^"]+)"\s+\S+\s+\S+\s+\S+\s+\S+\s*(.*)',l)
 if not m:continue
 owner=re.search(r'\bfactions\s*{([^}]*)}',m[2])
 if owner:pool[m[1]].append((i,building,level,set(re.findall(r'\w+',owner[1])),m[2]))
for name,a in U.items():
 owners=set(x.strip() for x in a.get('ownership','').split(','))
 if name.startswith('DLVA') or not (owners&set(S)) or 'militia' not in name.lower() and not any(z in name.lower() for z in ('archer','spearm','spearmen','crossbow','levy')):continue
 print(name,'edu',','.join(sorted(owners&set(S))),'edb',' '.join(f+':'+str(next((x[:3] for x in pool[name] if f in x[3] or F[f] in x[3]),'-')) for f in S if f in owners))

