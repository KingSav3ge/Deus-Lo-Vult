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
for a in u:
 d=a['dictionary']; miss=[k for k in [d,d+'_descr',d+'_descr_short'] if not keys[k] or not any(keys[k])]
 if miss: print(d,', '.join(miss))
print('counts',len(u),len(factions))
