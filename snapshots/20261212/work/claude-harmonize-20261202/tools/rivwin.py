import sys,numpy as np
D,x0,x1,y0,y1=sys.argv[1],*map(int,sys.argv[2:6]);B='/world/maps/base/'
def rd(p):
    b=open(p,'rb').read();a=np.frombuffer(b,np.uint8,offset=18+b[0],count=(b[12]|b[13]<<8)*(b[14]|b[15]<<8)*3).reshape(b[14]|b[15]<<8,b[12]|b[13]<<8,3)
    return (a[...,2].astype(np.int32)<<16)|(a[...,1].astype(np.int32)<<8)|a[...,0]
k=rd(D+B+'map_regions.tga');ft=rd(D+B+'map_features.tga');eu=np.load('reference/eu5_rivers_on_dlva.npz')['cls']
for y in range(y1,y0-1,-1):
    s=''
    for x in range(x0,x1):
        if k[y,x]==0x298ce9: s+='~'
        elif k[y,x]==0: s+='*'
        elif ft[y,x]: s+='R' if eu[y,x]>=5 else 'r'
        elif eu[y,x]>=5: s+='E'
        elif eu[y,x]: s+='.'
        else: s+=' '
    print('%4d %s'%(y,s))
