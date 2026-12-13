import sys,numpy as np
from scipy import ndimage
def rd(p):
    b=open(p,'rb').read();a=np.frombuffer(b,np.uint8,offset=18+b[0],count=(b[12]|b[13]<<8)*(b[14]|b[15]<<8)*3).reshape(b[14]|b[15]<<8,b[12]|b[13]<<8,3)
    return (a[...,2].astype(np.int32)<<16)|(a[...,1].astype(np.int32)<<8)|a[...,0]
k=rd(sys.argv[1]);land=k!=0x298ce9;eu=np.load('reference/eu5_rivers_on_dlva.npz')['cls']*land
for f in sys.argv[2:]:
    ft=rd(f);net=np.isin(ft,[0xff,0xffff,0xffffff]);dr=ndimage.distance_transform_edt(~net)
    print(f.split('/')[-2] if '/' in f else f, {c:round(float((dr[eu==c]<=4).mean()),3) for c in (5,11,15)}, 'major within 4:',round(float((dr[eu>=5]<=4).mean()),3))
