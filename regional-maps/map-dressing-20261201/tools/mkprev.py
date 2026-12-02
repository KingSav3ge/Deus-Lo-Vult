import sys,numpy as np
from PIL import Image
from preview import *
out=sys.argv[1]
h=heights(); _,g0,_=read_tga(B+'map_ground_types.tga',W,H); G0=key(g0); G=np.load(out+'/G.npy')
_,c0,_=read_tga(B+'map_climates.tga',W,H); C0=key(c0); C=np.load(out+'/C.npy')
ck={k(v):n for n,v in CLIM.items()}; CP={n:v for n,v in CLIM.items()}
boxes={'west_europe':(-10,36,20,56),'balkans_anatolia':(12,34,45,48),'north_america':(-125,25,-65,52),'middle_east':(30,20,62,42)}
for nm,b in boxes.items():
    for tag,K,pal,keys in (('ground_before',G0,GP,gk),('ground_after',G,GP,gk),('climate_before',C0,CP,ck),('climate_after',C,CP,ck)):
        hh=crop(h,*b); a=render(crop(K,*b),pal,keys,hh)[::-1]
        f=max(1,a.shape[1]//1400); Image.fromarray(np.ascontiguousarray(a[::f,::f])).save(f'{out}/prev_{nm}_{tag}.png')
a=render(G,GP,gk,h)[::-1][::4,::4]; Image.fromarray(np.ascontiguousarray(a)).save(out+'/prev_world_ground_after.png')
a=render(G0,GP,gk,h)[::-1][::4,::4]; Image.fromarray(np.ascontiguousarray(a)).save(out+'/prev_world_ground_before.png')
