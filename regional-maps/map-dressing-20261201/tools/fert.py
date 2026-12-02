import sys,numpy as np,json
from common import *
out=sys.argv[1]
_,g0,_=read_tga(B+'map_ground_types.tga',W,H); G0=key(g0); G=np.load(out+'/G.npy')
_,reg,_=read_tga(B+'map_regions.tga',3400,1540); R=key(reg)
Rn=np.zeros((H,W),np.int32); Rn[:3080,:6800]=np.repeat(np.repeat(R,2,0),2,1)[:3080,:6800]
wt={'high':3,'medium':2,'low':1,'sparse':0.5,'hills':0.5}   # assumed weights, not engine values
gk={k(v):n for n,v in GROUND.items()}
def idx(K):
    w=np.zeros((H,W),np.float32)
    for kk,n in gk.items():
        if n in wt: w[K==kk]=wt[n]
    return w
w0=idx(G0); w1=idx(G)
# region names from descr_regions
names={}; lines=[l.split(';')[0].strip() for l in open(B.replace('maps/base/','maps/base/')+'descr_regions.txt',encoding='latin1') if True] if False else None
u=np.unique(Rn); s0=np.bincount(np.searchsorted(u,Rn).ravel(),w0.ravel()); s1=np.bincount(np.searchsorted(u,Rn).ravel(),w1.ravel())
n=np.bincount(np.searchsorted(u,Rn).ravel())
rows=[(int(u[i]),float(s0[i]),float(s1[i]),int(n[i])) for i in range(len(u)) if n[i]>200 and s0[i]+s1[i]>0]
ch=np.array([(b-a)/max(a,1) for _,a,b,_ in rows])
print('regions',len(rows),'world idx %.0f -> %.0f'%(w0.sum(),w1.sum()))
print('pct change p10/p50/p90', np.percentile(ch*100,[10,50,90]).round(1), 'n<-30%',int((ch<-.3).sum()),'n>+30%',int((ch>.3).sum()))
json.dump(rows,open(out+'/fert_rows.json','w'))
