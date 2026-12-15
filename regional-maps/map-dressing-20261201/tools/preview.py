import sys, numpy as np, georef as g
from PIL import Image
from common import *
# display palette (readable, not native colours)
GP={'low':(214,206,120),'medium':(150,196,96),'high':(70,170,60),'wild':(222,200,160),'dense':(20,80,30),'sparse':(80,140,70),
    'hills':(170,140,90),'mount':(130,100,80),'highmount':(235,235,240),'swamp':(60,150,150),'beach':(250,240,200),
    'ocean':(20,40,90),'deep':(30,60,120),'shallow':(60,110,170),'impass':(90,90,90),'impsea':(10,20,50)}
gk={k(v):n for n,v in GROUND.items()}
def render(K, pal, keys, h):
    rgb=np.zeros(K.shape+(3,),np.float32)
    for kk,n in keys.items():
        if n in pal: rgb[K==kk]=pal[n]
    gy,gx=np.gradient(h); shade=np.clip(1+(gx-gy)/120,0.6,1.3)*(h>0)+(h<=0)
    return np.clip(rgb*shade[...,None],0,255).astype(np.uint8)
def crop(a, lon0,lat0,lon1,lat1):
    x0,y0=g.to_logical(lon0,lat0); x1,y1=g.to_logical(lon1,lat1)
    return a[int(y0*2):int(y1*2), int(x0*2):int(x1*2)]
