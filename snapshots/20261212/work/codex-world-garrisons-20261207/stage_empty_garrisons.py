from pathlib import Path
from collections import defaultdict
import sys,re,json,csv,hashlib,difflib
m,p,w,out=map(Path,sys.argv[1:]); a=p.read_bytes();t=a.decode('latin1')
body,sep,tail=t.partition('; >>>> start of regions section');assert sep
namesfile=(m/'data/descr_names.txt').read_text('latin1')
names={}
for b in re.split(r'(?m)(?=^faction:)',namesfile):
 h=re.match(r'^faction:\s*(\w+)',b)
 if not h:continue
 x=re.search(r'(?m)^\s*characters[ \t]*\r?$',b)
 if not x:continue
 names[h[1]]=[n.strip() for n in b[x.end():].splitlines() if re.fullmatch(r'[ \t]*[A-Za-z][A-Za-z_-]*[ \t]*',n) and n.strip() not in ('surnames','women','characters','settlements')]
lines=list(re.finditer(r'(?m)^faction\s+(\w+),[^\r\n]+',body)); groups={}
for i,match in enumerate(lines):
 start=match.start(); end=lines[i+1].start() if i+1<len(lines) else len(body)
 groups[match[1]]=(start,end)
inserts=defaultdict(list); hist=[]
members=set(re.findall(r'(?m)^character\s+([^,\r\n]+),',body))
for row in json.loads((w/'EMPTY-GARRISON-BINDINGS.json').read_text()):
 f=row['owner'];x,y=row['x'],row['y']; nm=row['region']; units=row['units']
 assert 'off-owner' not in row['blocker'],row
 assert len(units)>=2
 locs=re.findall(fr'(?m)^character[^\r\n]+\bx {x}, y {y}[ \t]*\r?$',body)
 assert all(re.search(r', (?:priest|merchant|spy|diplomat),',z) for z in locs),(row,locs)
 ia,ib=groups[f];sub=body[ia:ib]
 assert len(re.findall(fr'(?m)^\s*region {re.escape(nm)}\s*$',sub))==1
 actor=re.search(r'(?m)^character[ \t]+',sub);assert actor
 name=next(k for k in names[f] if k not in members)
 members.add(name)
 end='\r\n' if '\r\n' in sub else '\n'
 insert=end.join([f'character\t{name}, general, male, age 30, x {x}, y {y}','army',*[f'unit\t\t{u}\t\texp 0 armour 0 weapon_lvl 0' for u in units],'',''])
 inserts[ia+actor.start()].append(insert)
 hist.append(dict(**row,generated_captain=name,other_actors=locs))
back=body
for off,st in sorted(inserts.items(),reverse=True):back=back[:off]+''.join(st)+back[off:]
b=(back+sep+tail).encode('latin1')
assert len(hist)==12
assert len(re.findall(rb'(?m)^character[ \t]+',b))-len(re.findall(rb'(?m)^character[ \t]+',a))==len(hist)
assert len(re.findall(rb'(?m)^\s*unit\s+',b))-len(re.findall(rb'(?m)^\s*unit\s+',a))==sum(len(r['units']) for r in hist)
out.write_bytes(b)
(w/'NEW-CAPTAIN-GARRISONS.json').write_text(json.dumps(hist,indent=2),encoding='utf-8')
print(hashlib.sha256(b).hexdigest(),len(hist),sum(len(r['units']) for r in hist))
