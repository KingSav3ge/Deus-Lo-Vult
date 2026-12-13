import numpy as np,sys
from scipy import ndimage
sys.path.insert(0,'tools'); import warp as WP
sys.path.insert(0,'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202'); import georef as gr
def rd(p):
    b=open(p,'rb').read();a=np.frombuffer(b,np.uint8,offset=18+b[0],count=3400*1540*3).reshape(1540,3400,3)
    return (a[...,2].astype(int)<<16)|(a[...,1].astype(int)<<8)|a[...,0]
k=rd(sys.argv[1]+'/world/maps/base/map_regions.tga');ft=rd(sys.argv[1]+'/world/maps/base/map_features.tga')
sea=k==0x298ce9;net=np.isin(ft,[0xff,0xffff,0xffffff]);K4=np.array([[0,1,0],[1,0,1],[0,1,0]])
sa=ndimage.convolve(sea.astype(int),K4,mode='constant')>0
lab,n=ndimage.label(net,structure=K4);ok=set(np.unique(lab[net&sa]));ds=ndimage.distance_transform_edt(~sa)
for i in range(1,n+1):
    if i in ok: continue
    ys,xs=np.nonzero(lab==i); j=ds[ys,xs].argmin(); x,y=xs[j],ys[j]; lo,la=gr.from_logical(float(WP.ix(x))+.5,float(WP.iy(y))+.5)
    print(len(ys),(x,y),f'{lo:.1f},{la:.1f}','dist',round(ds[y,x],1),'touches edge',bool((ys==0).any() or (ys==1539).any() or (xs==0).any() or (xs>=int(WP.XMAX)-1).any()))
