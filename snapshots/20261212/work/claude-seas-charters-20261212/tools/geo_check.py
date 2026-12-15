import sys,re,numpy as np
from pathlib import Path
from PIL import Image
sys.path.insert(0,str(Path(__file__).parent)); import build_reveal as B
def cities(base):
    im=np.array(Image.open(base/'map_regions.tga').convert('RGB')).astype(np.int64); H,W=im.shape[:2]
    k=(im[:,:,0]<<16)|(im[:,:,1]<<8)|im[:,:,2]
    by={r['rgb']:r['name'] for r in B.parse_regions(base/'descr_regions.txt')}
    out={}
    for y,x in zip(*np.where(k==0)):
        for yy,xx in((y-1,x),(y+1,x),(y,x-1),(y,x+1),(y-1,x-1),(y-1,x+1),(y+1,x-1),(y+1,x+1)):
            if 0<=yy<H and 0<=xx<W and int(k[yy,xx]) in by: out[by[int(k[yy,xx])]]=(int(x),int(H-1-y)); break
    return out,(W,H)
old,so=cities(Path('../claude-globe-20261210/backup-20261209-233825/data/world/maps/base')) if Path('../claude-globe-20261210/backup-20261209-233825/data/world/maps/base/descr_regions.txt').exists() else (None,None)
if old is None:
    import tempfile,shutil
    p=Path(tempfile.mkdtemp()); shutil.copy('../claude-globe-20261210/backup-20261209-233825/data/world/maps/base/map_regions.tga',p); shutil.copy(B.MOD/'world/maps/base/descr_regions.txt',p); old,so=cities(p)
new,sn=cities(B.MOD/'world/maps/base')
print('old',so,len(old),'new',sn,len(new))
A=[r for r in old if old[r][0]<1956]; E=[r for r in old if old[r][0]>=1956]
am=[(new[r][0],r) for r in A if r in new]; ew=[(new[r][0],r) for r in E if r in new]
print('americas new x: max',sorted(am)[-40:]); print('old world new x: min',sorted(ew)[:25])
own,_,_=B.parse_strat(B.MOD/'world/maps/campaign/imperial_campaign/descr_strat.txt'); o={r:f for f,l in own.items() for r in l}
print('regions not in old',len([r for r in new if r not in old]))
def yy(t,name):
    v=sorted((abs(old[r][1]-t),r,old[r],new.get(r)) for r in old if old[r][0]>1900 and old[r][0]<2900)[:14]; print(name,v)
yy(1239,'norseY'); yy(1046,'reformY')
