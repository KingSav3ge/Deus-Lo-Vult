from pathlib import Path
from collections import Counter
import csv,re,sys,json
g,m,w=map(Path,sys.argv[1:])
u=json.loads((w/'UNRESOLVED.json').read_text())
def norm(s):return s.replace('\\','/').lower()
idx=[]
for (root,tag) in [(m/'data/animations','installed local animation index'),(g/'data/animations','base loose animation index')]:
 for p in sorted(root.glob('*.idx')):
  b=p.read_bytes().lower().replace(b'\\',b'/')
  idx.append((tag+' '+p.name,b))
# Probe the file table of installed base packs, not bulk payloads.
for p in sorted((g/'packs').glob('data_*.pack')):
 with p.open('rb') as f: b=f.read(2*1024*1024)
 idx.append(('base pack index candidate '+p.name,b.lower().replace(b'\\',b'/')))
out=[];c=Counter()
for x in u:
 p=x['path'];k=norm(p).encode('cp1252','replace')
 proof=[]
 for label,blob in idx:
  if k in blob:
   proof.append(label)
 for root,tag in [(m/'data','mod alternate extension'),(g/'data','base alternate extension')]:
  pth=root/p
  if pth.suffix.lower()=='.tga':
   for q in (pth.with_suffix('.texture'),pth.with_suffix('.dds'),Path(str(pth)+'.dds')):
    if q.is_file() and q.stat().st_size:proof.append(tag+': '+str(q.relative_to(root)))
 kind='index/extension clue' if proof else 'no additional evidence'
 c[kind]+=1
 out.append({'path':p,'status':x['status'],'classification':kind,'evidence':' | '.join(proof)})
with (w/'PACKED-AND-ALIASES.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(out[0]));wr.writeheader();wr.writerows(out)
print(json.dumps(dict(c),indent=2))
print(Counter(k.split(' ')[0] for r in out for k in r['evidence'].split(' | ') if k))
