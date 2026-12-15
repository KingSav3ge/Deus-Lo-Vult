import re,sys,csv
sys.path.insert(0,'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202')
import georef as gr, numpy as np
D='C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/'
st=open(D+'world/maps/campaign/imperial_campaign/descr_strat.txt',encoding='latin-1').read()
dr=[l.split(';')[0].rstrip() for l in open(D+'world/maps/base/descr_regions.txt',encoding='latin-1').read().splitlines()]
dr=[l for l in dr if l.strip()]
reg={}
for j in range(len(dr)-6):
    if dr[j].startswith((' ','\t')): continue
    o=1 if dr[j+1].strip().startswith('legion') else 0
    if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$',dr[j+4+o]):
        reg[dr[j].strip()]=(dr[j+1+o].strip(),tuple(map(int,dr[j+4+o].split())))
b=open(D+'world/maps/base/map_regions.tga','rb').read();a=np.frombuffer(b,np.uint8,offset=18+b[0],count=3400*1540*3).reshape(1540,3400,3)
blk=np.argwhere((a==0).all(-1))
k=(a[...,2].astype(int)<<16)|(a[...,1].astype(int)<<8)|a[...,0]
# city pixel -> region: neighbour colour
pos={}
for y,x in blk:
    nb=[k[y+dy,x+dx] for dy,dx in ((1,0),(-1,0),(0,1),(0,-1))]
    nb=[c for c in nb if c not in (0,0xffffff,0x298ce9)]
    if nb: pos[max(set(nb),key=nb.count)]=(x,y)
rows=[]
fac=None
for m in re.finditer(r'(?m)^faction\s+(\w+)|^settlement(\s+castle)?\s*\{\s*level\s+(\w+)\s*region\s+(\w+)',st):
    if m.group(1): fac=m.group(1); continue
    r=m.group(4); name,col=reg.get(r,('?',None)); c=(col[0]<<16)|(col[1]<<8)|col[2] if col else None
    x,y=pos.get(c,(None,None)); lo,la=gr.from_logical(x+.5,y+.5) if x is not None else (None,None)
    rows.append([fac,r,name,m.group(3),'castle' if m.group(2) else 'city',x,y,round(lo,2) if lo else '',round(la,2) if la else ''])
w=csv.writer(open('settlements.csv','w',newline='',encoding='utf-8')); w.writerow(['faction','region','settlement','level','type','x','y','lon','lat']); w.writerows(rows)
print(len(rows))
