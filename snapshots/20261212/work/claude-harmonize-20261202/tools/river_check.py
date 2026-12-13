"""Check map_features river conventions. usage: river_check.py REGIONS_TGA FEATURES_TGA"""
import sys,numpy as np
from scipy import ndimage
def rd(p):
    b=open(p,'rb').read();a=np.frombuffer(b,np.uint8,offset=18+b[0],count=(b[12]|b[13]<<8)*(b[14]|b[15]<<8)*3).reshape(b[14]|b[15]<<8,b[12]|b[13]<<8,3)
    return (a[...,2].astype(np.int32)<<16)|(a[...,1].astype(np.int32)<<8)|a[...,0]
k=rd(sys.argv[1]);ft=rd(sys.argv[2]);sea=k==0x298ce9
blue=ft==0xff;cy=ft==0xffff;wh=ft==0xffffff;net=blue|cy|wh
K4=np.array([[0,1,0],[1,0,1],[0,1,0]]);c=lambda m:ndimage.convolve(m.astype(int),K4,mode='constant')
n4=c(net);seaadj=c(sea)>0
r=dict(river=int(blue.sum()),fords=int(cy.sum()),sources=int(wh.sum()),
 source_not_1_neighbour=int((wh&(n4!=1)).sum()),ford_not_2_neighbours=int((cy&(n4!=2)).sum()),ford_next_to_ford=int((cy&(c(cy)>0)).sum()),
 inland_dead_ends=int((net&(n4==1)&~wh&~seaadj).sum()),on_sea=int((net&sea).sum()),on_settlement=int((net&(k==0)).sum()),
 blocks_2x2=int((net[:-1,:-1]&net[1:,:-1]&net[:-1,1:]&net[1:,1:]).sum()),isolated=int((net&(n4==0)).sum()))
lab,n=ndimage.label(net,structure=K4);r['components']=n
# every component must reach a mouth
mouth=np.zeros(n+1,bool);mouth[np.unique(lab[net&seaadj])]=True;r['components_without_mouth']=int((~mouth[1:]).sum())
print(r)
