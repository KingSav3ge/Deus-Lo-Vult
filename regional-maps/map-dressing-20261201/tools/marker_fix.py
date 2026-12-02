"""Re-apply the settlement-safe rule to the installed ground types after region edits:
no hills, mountains, forest or swamp within 2 nodes of a settlement or port marker."""
import sys, os, json, numpy as np, hashlib
from common import *
OUT=sys.argv[1]
# optional band in logical tile columns/rows: --band x0 x1 y0 y1 (row 0 = south)
BANDS=[]
for i,a in enumerate(sys.argv):
    if a=='--band': BANDS.append(tuple(int(v) for v in sys.argv[i+1:i+5]))
hg,g,gfoot=read_tga(B+'map_ground_types.tga',W,H); G=key(g)
b=open(B+'map_regions.tga','rb').read(); reg=np.frombuffer(b,np.uint8,offset=18,count=3400*1540*3).reshape(1540,3400,3)
assert b[17]&0x20==0
gk={n:k(v) for n,v in GROUND.items()}
mk_l=(reg==0).all(-1)|(reg==255).all(-1)
mk=np.zeros((H,W),bool); big=np.repeat(np.repeat(mk_l,2,0),2,1); mk[:3080,:6800]=big; mk[-1]|=mk[-2]; mk[:,-1]|=mk[:,-2]
keep=maxf(mk.astype(np.uint8),2).astype(bool)
if BANDS:
    bm=np.zeros((H,W),bool)
    for x0,x1,y0,y1 in BANDS: bm[2*y0:2*y1+1,2*x0:2*x1+1]=True
    keep&=bm
bad=np.isin(G,[gk[n] for n in ('highmount','mount','dense','sparse','swamp','hills')])&keep
# which settlements: list logical marker tiles with any bad node nearby
ys,xs=np.nonzero(mk_l); hits=[]
for y,x in zip(ys,xs):
    s=np.s_[max(2*y-2,0):2*y+3, max(2*x-2,0):2*x+3]
    if bad[s].any(): hits.append((int(x),int(y),int(bad[s].sum()), 'port' if (reg[y,x]==255).all() else 'settlement'))
G2=np.where(bad,gk['medium'],G)
enc=lambda K: np.stack([K&255,(K>>8)&255,(K>>16)&255],-1).astype(np.uint8)
os.makedirs(OUT,exist_ok=True)
data=hg+enc(G2).tobytes()+gfoot
open(OUT+'/map_ground_types.tga','wb').write(data)
rep={'base_sha256':hashlib.sha256(open(B+'map_ground_types.tga','rb').read()).hexdigest(),'regions_sha256':hashlib.sha256(b).hexdigest(),
     'out_sha256':hashlib.sha256(data).hexdigest(),'nodes_changed':int((G2!=G).sum()),'markers_fixed':hits}
json.dump(rep,open(OUT+'/REPORT.json','w'),indent=1); print(json.dumps(rep)[:3000])
