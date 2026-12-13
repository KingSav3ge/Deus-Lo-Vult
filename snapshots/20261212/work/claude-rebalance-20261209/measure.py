"""Region balance: CK3 1178 counties (a proxy for medieval weight) per live DLVA region, plus area and neighbours."""
import csv, re, numpy as np, collections, json
from scipy import ndimage
D='C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
b=open(D+'map_regions.tga','rb').read();a=np.frombuffer(b,np.uint8,offset=18+b[0],count=3400*1540*3).reshape(1540,3400,3)
k=(a[...,2].astype(np.int64)<<16)|(a[...,1].astype(np.int64)<<8)|a[...,0]
dr=[l.split(';')[0].rstrip() for l in open(D+'descr_regions.txt',encoding='latin-1').read().splitlines()]; dr=[l for l in dr if l.strip()]
col={}
for j in range(len(dr)-6):
    if dr[j].startswith((' ','\t')): continue
    o=1 if dr[j+1].strip().startswith('legion') else 0
    if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$',dr[j+4+o]):
        r,g,bb=map(int,dr[j+4+o].split()); col[(r<<16)|(g<<8)|bb]=dr[j].strip()
own={r['region']:r for r in csv.DictReader(open('../claude-castles-20261209/settlements.csv',encoding='utf-8'))}
# fill markers/ports with neighbour colour for lookup
kk=k.copy(); m=(kk==0)|(kk==0xffffff)
idx=ndimage.distance_transform_edt(m,return_distances=False,return_indices=True); kk[m]=kk[idx[0][m],idx[1][m]]
cnt=collections.Counter(); names=collections.defaultdict(list)
for r in csv.DictReader(open('../ck3-reference/ck3_counties_on_dlva_map.csv',encoding='utf-8')):
    if r['in_dlva_frame']!='yes' or not r['dlva_x']: continue
    x,y=int(float(r['dlva_x'])),int(float(r['dlva_y']))
    c=kk[y,x]; reg=col.get(int(c))
    if reg: cnt[reg]+=1; names[reg].append(r['county_name'])
u,ar=np.unique(kk,return_counts=True); area={col.get(int(c)):int(n) for c,n in zip(u,ar) if col.get(int(c))}
# adjacency (land, 4-neighbour)
adj=collections.defaultdict(set)
for A,B in ((kk[:,:-1],kk[:,1:]),(kk[:-1,:],kk[1:,:])):
    d=A!=B; pa=np.stack([A[d],B[d]],1); pa=np.unique(pa,axis=0)
    for p,q in pa:
        ra,rb=col.get(int(p)),col.get(int(q))
        if ra and rb: adj[ra].add(rb); adj[rb].add(ra)
out=[]
for reg,o in own.items():
    if reg not in area: continue
    out.append(dict(region=reg,settlement=o['settlement'],owner=o['faction'],level=o['level'],x=o['x'],y=o['y'],lon=o['lon'],lat=o['lat'],area=area[reg],ck3=cnt.get(reg,0),counties='|'.join(names.get(reg,[])),nbrs='|'.join(sorted(n for n in adj[reg] if n in own))))
w=csv.DictWriter(open('regions_balance.csv','w',newline='',encoding='utf-8'),fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
cov=[r for r in out if r['ck3']>0]
v=np.array([r['ck3'] for r in cov]); print('regions with CK3 counties',len(cov),'counties',v.sum(),'per region median',np.median(v),'p90',np.percentile(v,90),'max',v.max())
print('distribution',collections.Counter(np.minimum(v,10).tolist()))
cov.sort(key=lambda r:-r['ck3']); print('COARSEST',[(r['settlement'],r['owner'],r['ck3']) for r in cov[:40]])
