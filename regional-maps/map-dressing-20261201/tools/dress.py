"""DLVA map dressing pass: ground types and mountain climates from the new heights and ESA WorldCover 2021.

Water ground, impassable land, beaches and sea climates are never changed. Settlement and port
nodes keep their ground within SETTLE_KEEP nodes. Writes candidate TGAs with the installed header,
row order and footer."""
import json, sys, numpy as np, georef as g
from common import *
OUT=sys.argv[1]
SETTLE_KEEP=2
HILLS_R, MOUNT_R, HIGH_R = 350, 750, 1500
HILLS_E, MOUNT_E, HIGH_E = 1100, 1600, 2400

h=heights(); land=h>0
relief=np.load('../relief.npy')
hg, g0, gfoot = read_tga(B+'map_ground_types.tga', W, H)
hc, c0, cfoot = read_tga(B+'map_climates.tga', W, H)
_, reg, _ = read_tga(B+'map_regions.tga', 3400, 1540)
_, feat, _ = read_tga(B+'map_features.tga', 3400, 1540)
G0=key(g0); C0=key(c0)
gk={n:k(v) for n,v in GROUND.items()}; ck={n:k(v) for n,v in CLIM.items()}
water_g=np.isin(G0,[gk[n] for n in ('ocean','deep','shallow','impsea')])
fixed=water_g | (G0==gk['impass']) | (G0==gk['beach']) | ~land

# node lon/lat
J,I=np.mgrid[0:H,0:W]
lon,lat=g.from_logical(I/2.0,J/2.0); lon=(lon+180)%360-180
del I,J

# settlements
def up2(m):
    big=np.repeat(np.repeat(m,2,0),2,1); out=np.zeros((H,W),bool); out[:big.shape[0],:big.shape[1]]=big
    out[-1]|=out[-2]; out[:,-1]|=out[:,-2]; return out
mk=up2((reg==0).all(-1)|(reg==255).all(-1))
keep=maxf(mk.astype(np.uint8),SETTLE_KEEP).astype(bool)
near_settle=box(maxf(mk.astype(np.uint8),5).astype(np.float32),8)  # 0..1 soft farmland halo
halo_wide=box(maxf(mk.astype(np.uint8),12).astype(np.float32),6)
river=up2((feat[...,0]==255)&(feat[...,1]==0)&(feat[...,2]==0) | (feat[...,0]==255)&(feat[...,1]==255)&(feat[...,2]==0))  # BGR: blue river, cyan crossing
near_river=box(maxf(river.astype(np.uint8),2).astype(np.float32),3)

# land cover fractions (0..1), smoothed
d=np.load('../landcover_nodes.npz'); lc=d['lc'].astype(np.float32)/16; cov=d['cov']
def sm(x): return box(x,2)
tree=sm(lc[0]); shrub=sm(lc[1]); grass=sm(lc[2]); crop=sm(lc[3]); bare=sm(lc[5]); snow=sm(lc[6]); wet=sm(lc[8]+lc[9]); moss=sm(lc[10])
del lc
landfrac=np.maximum(tree+shrub+grass+crop+bare+snow+wet+moss+sm(np.zeros(1)) if False else tree+shrub+grass+crop+bare+snow+wet+moss, 1e-3)
fr=lambda x: x/landfrac
tree,shrub,grass,crop,bare,snow,wet,moss=map(fr,(tree,shrub,grass,crop,bare,snow,wet,moss))

# 1180 woodland: return part of today's cropland to forest where the climate is wooded
wooded=np.isin(C0,[ck['deciduous'],ck['coniferous'],ck['tropical'],ck['unused1']])
americas=lon<-30
meso=(lon>-106)&(lon<-86)&(lat>13)&(lat<23)
kback=np.where(americas & ~meso, 0.85, np.where(wooded, 0.40, np.where(C0==ck['mediterranean'],0.15,0.0)))
kback=np.where(wooded|americas, kback, kback)*(1-near_settle)   # farmland stays around settlements
kback=np.where(americas & ~meso & ~wooded, 0.0, kback)          # prairie and dry west stay open
kback=kback*(1-near_settle) if False else kback
crop_back=crop*kback
T=tree+0.5*shrub*np.isin(C0,[ck['mediterranean'],ck['semi_arid'],ck['tropical']])+crop_back
cropn=crop-crop_back
# low-frequency deterministic noise so big woods break into dense cores, open woods and glades
rng=np.random.default_rng(1180)
nz=np.zeros((H,W),np.float32)
for r_,a_ in ((40,0.6),(12,0.4)):
    n_=box(rng.standard_normal((H,W)).astype(np.float32),r_); nz+=a_*n_/n_.std()
T=T-0.2*nz

G=G0.copy()
flat=land & ~fixed
# land cover classes
F=cropn+0.55*grass+0.6*near_river*(cropn>0.2)
cls=np.full((H,W),gk['low'],np.int32)
cls[F>=0.35]=gk['medium']
cls[(cropn>=0.55)|((cropn>=0.35)&(near_river>0.2))]=gk['high']
cls[(bare+snow>=0.55)|(moss>=0.5)]=gk['wild']
cls[T>=0.35]=gk['sparse']
cls[T>=0.72]=gk['dense']
cls[wet>=0.35]=gk['swamp']
# no WorldCover tile -> keep the installed type
cls=np.where(cov,cls,G0)
# relief
hills=(relief>HILLS_R)|((h>HILLS_E)&(relief>250))
mount=((relief>MOUNT_R)&(h>500))|((h>MOUNT_E)&(relief>300))
high=((relief>HIGH_R)&(h>1400))|((h>HIGH_E)&(relief>500))
rel=np.where(high,gk['highmount'],np.where(mount,gk['mount'],np.where(hills&(cls!=gk['dense']),gk['hills'],0)))
cls=np.where(rel>0,rel,cls)
# settlement and port nodes: the new type, but never relief, forest, swamp or wilderness under the marker itself
safe=np.where(np.isin(cls,[gk['highmount'],gk['mount'],gk['dense'],gk['sparse'],gk['swamp'],gk['hills']]),
              np.where(np.isin(G0,[gk['high'],gk['medium'],gk['low']]),G0,gk['medium']),cls)
G=np.where(flat, np.where(keep, safe, cls), G0)

# keep each region's farmland value: retier open farmland (low/medium/high) inside the region, and clear
# sparse woods next to settlements when the region is still short. Weights are an assumed index.
BALANCE = '--balance' in sys.argv
WT={gk['high']:3,gk['medium']:2,gk['low']:1,gk['sparse']:0.5,gk['hills']:0.5}
def widx(K):
    w=np.zeros(K.shape,np.float32)
    for kk,v in WT.items(): w[K==kk]=v
    return w
_,regt,_=read_tga(B+'map_regions.tga',3400,1540); RK=key(regt)
Rn=np.zeros((H,W),np.int32); Rn[:3080,:6800]=np.repeat(np.repeat(RK,2,0),2,1)[:3080,:6800]; Rn[3080]=Rn[3079]; Rn[:,6800]=Rn[:,6799]
bal={'regions':0,'short_after':0,'over_after':0,'sparse_cleared':0}
if BALANCE:
    w0=widx(G0); w1=widx(G)
    ids,inv_=np.unique(Rn,return_inverse=True); inv_=inv_.reshape(H,W)
    order=np.argsort(inv_,axis=None,kind='stable'); starts=np.searchsorted(inv_.ravel()[order],np.arange(len(ids)+1))
    Gf=G.ravel().copy(); Ff=F.ravel(); Nf=halo_wide.ravel(); w0f=w0.ravel(); flatf=(flat&~keep).ravel()
    openk=np.array([gk['low'],gk['medium'],gk['high']])
    for ri in range(len(ids)):
        nodes=order[starts[ri]:starts[ri+1]]
        nodes=nodes[flatf[nodes]]
        if len(nodes)==0: continue
        t=w0f[order[starts[ri]:starts[ri+1]]].sum()
        g_=Gf[nodes]; op=np.isin(g_,openk)
        allw=widx(Gf[order[starts[ri]:starts[ri+1]]]).sum()
        fixed_part=allw-widx(g_[op]).sum()
        D=t-fixed_part; n_o=int(op.sum())
        cur=widx(g_).sum()+ (allw-widx(g_).sum())
        if cur<t:   # assarts: clear sparse woods nearest settlements, to the open tier the land cover suggests
            sp=nodes[np.isin(g_,[gk['sparse'],gk['dense']])&(Nf[nodes]>0.02)]; sp=sp[np.argsort(-Nf[sp]-0.3*(Gf[sp]==gk['sparse']),kind='stable')]
            nat=np.where(Ff[sp]>=0.35,gk['medium'],gk['low']); gain=np.where(nat==gk['medium'],2.0,1.0)-np.where(Gf[sp]==gk['sparse'],0.5,0)
            cs=np.cumsum(gain); m=int(np.searchsorted(cs,t-cur))+1; m=min(m,len(sp))
            Gf[sp[:m]]=nat[:m]; bal['sparse_cleared']+=m
            if m==len(sp) and (cs[-1] if len(cs) else 0)<t-cur: bal['short_after']+=1
        bal['regions']+=1
    G=Gf.reshape(H,W)

# climates: altitude zones on land
alat=np.abs(lat)
tl=np.maximum(np.where(alat<15,4200,4200-70*(alat-15)),500).astype(np.float32)
C=C0.copy()
desert=np.isin(C0,[ck['sandy_desert'],ck['rocky_desert']])
hl=land & (h>tl-900) & (relief>300)
C=np.where(hl & ~desert, ck['highland'], C)
C=np.where(land & desert & (C0==ck['sandy_desert']) & (relief>400), ck['rocky_desert'], C)
C=np.where(land & ((h>tl)|((snow>0.5)&cov)) , ck['alpine'], C)
C=np.where(land, C, C0)

def enc(Kc):
    o=np.empty((H,W,3),np.uint8); o[...,2]=(Kc>>16)&255; o[...,1]=(Kc>>8)&255; o[...,0]=Kc&255; return o
import os; os.makedirs(OUT,exist_ok=True)
open(os.path.join(OUT,'map_ground_types.tga'),'wb').write(hg+enc(G).tobytes()+gfoot)
open(os.path.join(OUT,'map_climates.tga'),'wb').write(hc+enc(C).tobytes()+cfoot)
np.save(os.path.join(OUT,'G.npy'),G); np.save(os.path.join(OUT,'C.npy'),C)
inv={v:n for n,v in gk.items()}; cinv={v:n for n,v in ck.items()}
def hist(K,m,names):
    u,c=np.unique(K[m],return_counts=True); return {names.get(int(a),str(a)):int(b) for a,b in zip(u,c)}
rep={'ground_before':hist(G0,land,inv),'ground_after':hist(G,land,inv),'climate_before':hist(C0,land,cinv),'climate_after':hist(C,land,cinv),
     'ground_changed':int((G!=G0).sum()),'climate_changed':int((C!=C0).sum()),
     'water_ground_changed':int((G!=G0)[water_g].sum()),'sea_climate_changed':int((C!=C0)[~land].sum()),
     'settlement_nodes_on_relief_forest_swamp':int(np.isin(G,[gk['highmount'],gk['mount'],gk['dense'],gk['sparse'],gk['swamp'],gk['hills']])[keep & flat].sum()),'balance':bal,'impassable_changed':int((G!=G0)[G0==gk['impass']].sum())}
json.dump(rep,open(os.path.join(OUT,'REPORT.json'),'w'),indent=1); print(json.dumps(rep,indent=1))
