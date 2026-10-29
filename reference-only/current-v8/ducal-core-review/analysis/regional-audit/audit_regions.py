from pathlib import Path
import re,json,csv
import numpy as np
from PIL import Image
S=Path(r'C:\Users\ian_c\Documents\DLVA\artifacts\v8-region-refinement\source-v8\ascendance-geography-factions-v8')
O=Path(__file__).parent
raw=(S/'data/world/maps/base/descr_regions.txt').read_text(encoding='utf-8-sig')
lines=[s.strip() for rawline in raw.splitlines() if (s:=rawline.split(';',1)[0]).strip() and not re.match(r'(?i)^\s*legion\s*:',s)]
rows=[]
for i in range(len(lines)-8):
 if re.fullmatch(r'\d{1,3}\s+\d{1,3}\s+\d{1,3}',lines[i+4]) and lines[i+8].startswith('religions'):
  rows.append(dict(region=lines[i],settlement=lines[i+1],creator=lines[i+2],rebel=lines[i+3],rgb=list(map(int,lines[i+4].split()))))
a=np.array(Image.open(S/'data/world/maps/base/map_regions.tga'))
code=(a[:,:,0].astype('uint32')<<16)|(a[:,:,1].astype('uint32')<<8)|a[:,:,2]
byrgb={sum(c<<s for c,s in zip(r['rgb'],(16,8,0))):r for r in rows}
strat=(S/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt').read_text(encoding='utf-8-sig')
owners={rid:b.split(',',1)[0].strip() for b in re.split(r'(?m)^faction\s+',strat)[1:] for rid in re.findall(r'(?m)^\s*region\s+(\w+)',b)}
for y,x in np.argwhere(code==0):
 ns=code[max(0,y-1):y+2,max(0,x-1):x+2].ravel(); vals,n=np.unique(ns,return_counts=True); best=sorted(zip(n,vals),reverse=True)
 for count,val in best:
  if int(val) in byrgb:
   r=byrgb[int(val)];r['city_x']=int(x);r['city_y']=int(a.shape[0]-1-y);break
for c,r in byrgb.items():
 ys,xs=np.where(code==c)
 r['area']=int(len(xs));r['owner']=owners.get(r['region'],'');r['bbox_xy_image']=[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())] if len(xs) else []
O.mkdir(parents=True,exist_ok=True)
(O/'catalogue.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
with (O/'catalogue.csv').open('w',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for r in rows:
 if any(s in r['region'].lower()+' '+r['settlement'].lower() for s in ['hesse','kassel','baden','stutt','wurm','wurtt','mecklen','schwer','rostock','saxon','saxony','meissen','dresden','leipzig','bruns','luneb','magdeb','bamb','nurn','munich','regens','bayern','bavaria','palat','manheim','heidelb','treves','trier','mainz','worms','speyer','nassau','mark_','cleves','kleve','berg_']):print(r)
print('COUNT',len(rows))
