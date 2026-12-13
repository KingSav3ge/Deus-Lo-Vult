from pathlib import Path
import re,sys,csv,collections
m=Path(sys.argv[1]);w=Path(sys.argv[2]);raw=(m/'data/export_descr_unit.txt').read_text('latin1')
old=w.parent/'codex-opening-forces-20261206'
fs={r['owner']:r['owner_culture'] for r in csv.DictReader((old/'SETTLEMENT-GARRISON-DESIGN.csv').open(encoding='utf-8-sig'))}
er=(m/'data/text/english/export_units.txt').read_text('utf-16')
names=dict(re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)',er))
fav={}
for b in re.split(r'(?m)(?=^type[ \t])',raw):
 def f(k):
  p=re.search(r'(?m)^'+re.escape(k)+r'[ \t]+([^;\r\n]+)',b)
  return p[1].strip() if p else ''
 k=f('type')
 if not k or f('category')!='infantry':continue
 s=f('stat_cost').split(',')
 owners={z.strip() for z in f('ownership').split(',')}; cs=collections.Counter(fs.get(z) for z in owners if z in fs and z!='slave')
 if len(s)<3:continue
 costs=(int(s[1]),int(s[2]))
 attrs=f('attributes')
 if costs[0]>1400 or re.search(r'peasant|gun|bodyguard|rocket|grenad|janissar|muskete|arquebus|handgun', k+' '+attrs,re.I) or not owners:continue
 fav[k]=(names.get(f('dictionary'),'').strip(),f('class'),costs,owners,cs,attrs)
with (w/'inexpensive-land.csv').open('w',encoding='utf-8-sig',newline='') as o:
 c=csv.writer(o);c.writerow(['id','display','class','cost','upkeep','owned_by_independents','cultures','owners'])
 for k,(n,r,cost,own,cs,attrs) in sorted(fav.items(),key=lambda v:v[1][2]):
  c.writerow([k,n,r,*cost,'slave'in own,dict(cs),';'.join(sorted(own))])
for cul in sorted(set(fs.values())):
 print(cul,[(k,c[2],c[4][cul]) for k,c in sorted(fav.items(),key=lambda v:(-v[1][4][cul],v[1][2])) if c[4][cul]][:27])
print('independents',[(k,c[2]) for k,c in fav.items() if 'slave'in c[3]])
