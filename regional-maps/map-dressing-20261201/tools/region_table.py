import numpy as np, csv, sys
from common import *
out=sys.argv[1]
L=[l.split(';')[0].rstrip() for l in open(B+'descr_regions.txt',encoding='latin1')]
L=[l.strip() for l in L if l.strip()]
regs={}
i=0
while i<len(L):
    if L[i].startswith('legion:') : i+=1; continue
    if i+9<len(L) and L[i+1].startswith('legion:') and L[i+9].startswith('religions'):
        r,g_,b=map(int,L[i+5].split()); regs[(r<<16)|(g_<<8)|b]=(L[i],L[i+2],int(L[i+7]),int(L[i+8])); i+=10
    else: i+=1
_,g0,_=read_tga(B+'map_ground_types.tga',W,H); G0=key(g0); G=np.load(out+'/G.npy')
_,reg,_=read_tga(B+'map_regions.tga',3400,1540); R=key(reg)
Rn=np.zeros((H,W),np.int32); Rn[:3080,:6800]=np.repeat(np.repeat(R,2,0),2,1)[:3080,:6800]
gk={k(v):n for n,v in GROUND.items()}; wt={'high':3,'medium':2,'low':1,'sparse':0.5,'hills':0.5}
def ix(K):
    w=np.zeros((H,W),np.float32)
    for kk,n in gk.items():
        if n in wt: w[K==kk]=wt[n]
    return w
w0,w1=ix(G0),ix(G)
fo0=np.isin(G0,[k(GROUND['sparse']),k(GROUND['dense'])]); fo1=np.isin(G,[k(GROUND['sparse']),k(GROUND['dense'])])
mo1=np.isin(G,[k(GROUND['mount']),k(GROUND['highmount'])])
land=heights()>0
u,inv=np.unique(Rn,return_inverse=True); inv=inv.ravel()
S=lambda a: np.bincount(inv,a.ravel().astype(np.float64),len(u))
s0,s1,nl,f0,f1,m1=S(w0),S(w1),S(land),S(fo0&land),S(fo1&land),S(mo1&land)
rows=[]
for j,c in enumerate(u):
    if c not in regs or nl[j]==0: continue
    n,st,tri,farm=regs[c]
    pct=100*(s1[j]-s0[j])/max(s0[j],1)
    rows.append([n,st,farm,int(nl[j]),round(s0[j]/nl[j],3),round(s1[j]/nl[j],3),round(pct,1),round(100*f0[j]/nl[j],1),round(100*f1[j]/nl[j],1),round(100*m1[j]/nl[j],1)])
rows.sort(key=lambda r:r[6])
with open(out+'/region-farmland.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['region','settlement','farm_level_now','land_nodes','farm_index_now_per_node','farm_index_candidate_per_node','farm_index_change_pct','forest_pct_now','forest_pct_candidate','mountain_pct_candidate']); w.writerows(rows)
p=np.array([r[6] for r in rows]); print(len(rows),len(regs),np.percentile(p,[10,25,50,75,90]).round(1))
for r in rows[:5]+rows[-5:]: print(r)
