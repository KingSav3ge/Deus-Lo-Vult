import numpy as np
import os
B=os.environ.get('DLVA_MAP_BASE', r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base').rstrip('/\\')+'/'
H,W=3081,6801
def read_tga(path, w, h):
    b=open(path,'rb').read()
    assert b[2]==2 and tuple(np.frombuffer(b[12:16],'<u2'))==(w,h) and b[16]==24 and not (b[17]&0x20), path
    return b[:18], np.frombuffer(b,np.uint8,offset=18,count=w*h*3).reshape(h,w,3), b[18+w*h*3:]   # BGR, row0=south (bottom-up)
def key(bgr): return (bgr[...,2].astype(np.int32)<<16)|(bgr[...,1].astype(np.int32)<<8)|bgr[...,0]
def k(rgb): return (rgb[0]<<16)|(rgb[1]<<8)|rgb[2]
GROUND={'low':(101,124,0),'medium':(96,160,64),'high':(0,128,0),'wild':(0,0,0),'dense':(0,64,0),'sparse':(0,128,128),
 'hills':(128,128,64),'mount':(98,65,65),'highmount':(196,128,128),'swamp':(0,255,128),'beach':(255,255,255),
 'ocean':(64,0,0),'deep':(128,0,0),'shallow':(196,0,0),'impass':(64,64,64),'impsea':(0,0,64)}
CLIM={'mediterranean':(236,0,140),'sandy_desert':(102,45,145),'rocky_desert':(146,39,143),'unused1':(237,20,91),'steppe':(237,28,36),
 'deciduous':(242,101,34),'coniferous':(247,148,29),'unused2':(255,242,0),'highland':(141,198,63),'alpine':(57,181,74),'tropical':(0,166,81),'semi_arid':(0,114,188)}
def heights(): return np.fromfile(B+'map_heights.hgt','<f4',offset=8).reshape(H,W)
def box(a, r):
    c=np.cumsum(np.cumsum(np.pad(a.astype(np.float64),((r+1,r),(r+1,r)),mode='edge'),0),1); n=2*r+1
    return ((c[n:,n:]-c[:-n,n:]-c[n:,:-n]+c[:-n,:-n])/(n*n)).astype(np.float32)
def maxf(a,r):
    o=a.copy()
    for ax in (0,1):
        p=o.copy()
        for s in range(1,r+1):
            p=np.maximum(p,np.roll(o,s,ax)); p=np.maximum(p,np.roll(o,-s,ax))
        o=p
    return o
