"""lon/lat of every tile of the live globe map (quarter resolution grid), fitted from the settlements' real
positions. Regions parked in the east strip (x >= 3000 with a western longitude) are left out."""
import csv,sys,io,contextlib,numpy as np
from pathlib import Path
from scipy.interpolate import RBFInterpolator
sys.path.insert(0,str(Path(__file__).parent))
import build_reveal as B
def cities():
    from PIL import Image
    d=B.MOD/'world/maps/base'; im=np.array(Image.open(d/'map_regions.tga').convert('RGB')).astype(np.int64); H,W=im.shape[:2]
    k=(im[:,:,0]<<16)|(im[:,:,1]<<8)|im[:,:,2]; by={r['rgb']:r['name'] for r in B.parse_regions(d/'descr_regions.txt')}; out={}
    for y,x in zip(*np.where(k==0)):
        for yy,xx in((y-1,x),(y+1,x),(y,x-1),(y,x+1),(y-1,x-1),(y-1,x+1),(y+1,x-1),(y+1,x+1)):
            if 0<=yy<H and 0<=xx<W and int(k[yy,xx]) in by: out[by[int(k[yy,xx])]]=(int(x),int(H-1-y)); break
    return out,k,H,W
def fit():
    new,k,H,W=cities()
    pos={r['region']:(float(r['lon']),float(r['lat'])) for r in csv.DictReader(open(Path(__file__).parent.parent.parent/'claude-wincond-20261203/settlements-live.csv',encoding='utf-8'))}
    P=[(new[r],pos[r],r) for r in new if r in pos]
    P=[p for p in P if not (p[0][0]>=2950 and (p[1][0]<20 or p[1][0]>110))]
    xy=np.array([p[0] for p in P],float); ll=np.array([p[1] for p in P]); keep=np.ones(len(P),bool)
    drop=[P[i][2] for i in np.flatnonzero(~keep)]
    f=RBFInterpolator(xy[keep],ll[keep],neighbors=40,kernel='linear',smoothing=2.0)
    gx,gy=np.meshgrid(np.arange(0,W,8),np.arange(0,H,8)); v=f(np.c_[gx.ravel(),gy.ravel()].astype(float)).reshape(gx.shape+(2,))
    return v,k,H,W,new,pos,drop          # v[y//8,x//8] = lon,lat ; y counts up from the south
if __name__=='__main__':
    v,k,H,W,new,pos,drop=fit(); print(W,H,'dropped',len(drop),drop[:40])
    r=[(np.hypot(*(v[min(y//8,v.shape[0]-1),x//8]-np.array(pos[n]))),n) for n,(x,y) in new.items() if n not in drop and n in pos and x<2950]
    r.sort(reverse=True); print('median err deg',np.median([a for a,_ in r]),r[:12])
    xs=[(new[n][0],pos[n][0],n) for n in new if n in pos]; print('x>2700',[(a,b) for a,b,_ in sorted(xs) if a>2700][::6])
    for q in [(1900,1300),(2050,1330),(1500,1200),(1300,900),(2300,1030),(2600,700),(2000,1080)]: print(q,v[q[1]//8,q[0]//8].round(1))
