"""Break closed loops in map_features.tga rivers (M2EX's river walk recurses forever round a loop).
python break_loops.py IN OUT  -> removes one plain river tile per loop, marks the two new heads as sources."""
import sys,struct,json
from collections import deque
src,out=sys.argv[1],sys.argv[2]
d=bytearray(open(src,'rb').read());W,H=struct.unpack_from('<HH',d,12);off=18+d[0]
RIV,FORD,SRC=(0,0,255),(0,255,255),(255,255,255)
def get(x,y):o=off+(y*W+x)*3;return (d[o+2],d[o+1],d[o])
def put(x,y,c):o=off+(y*W+x)*3;d[o],d[o+1],d[o+2]=c[2],c[1],c[0]
def isr(p):x,y=p;return 0<=x<W and 0<=y<H and get(x,y) in(RIV,FORD,SRC)
def nb(p):x,y=p;return [q for q in((x+1,y),(x-1,y),(x,y+1),(x,y-1)) if isr(q)]
log=[]
while True:
    R=[(i%W,i//W) for i in range(W*H) if get(i%W,i//W) in(RIV,FORD,SRC)]
    par={};found=None
    for s in R:
        if s in par:continue
        par[s]=None;q=deque([s])
        while q and not found:
            u=q.popleft()
            for v in nb(u):
                if v not in par:par[v]=u;q.append(v)
                elif par[u]!=v and par.get(v)!=u:found=(u,v);break
        if found:break
    if not found:break
    u,v=found
    def path(a):
        p=[a]
        while par[p[-1]] is not None:p.append(par[p[-1]])
        return p
    pu,pv=path(u),path(v);su=set(pu)
    lca=next(t for t in pv if t in su)
    cyc=pu[:pu.index(lca)+1]+pv[:pv.index(lca)][::-1]
    cand=[t for t in cyc if get(*t)==RIV and len(nb(t))==2 and all(len(nb(n))==2 for n in nb(t))]
    if not cand: cand=[t for t in cyc if get(*t)==RIV and len(nb(t))==2]
    if not cand: sys.exit('no clean tile on loop at %s: %s'%(u,[(t,get(*t),len(nb(t))) for t in cyc]))
    t=cand[len(cand)//2]
    heads=nb(t);put(*t,(0,0,0))
    heads=[h for h in heads if len(nb(h))==1]
    for h in heads:put(*h,SRC)
    log.append({'removed':t,'sources':heads,'loop_len':len(cyc)})
    print('loop of %d tiles: removed %s, sources at %s'%(len(cyc),t,heads))
open(out,'wb').write(d)
json.dump(log,open(out+'.json','w'),indent=1)
