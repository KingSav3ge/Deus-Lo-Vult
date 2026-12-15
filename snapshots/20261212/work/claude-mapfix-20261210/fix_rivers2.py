"""Break river loops and drop rivers with no mouth in map_features.tga (raw byte edit, header/footer kept).
usage: fix_rivers2.py REGIONS FEATURES OUT"""
import sys, numpy as np
from scipy import ndimage
RG, FT, OUT = sys.argv[1:4]
raw = bytearray(open(FT,'rb').read()); w = raw[12]|raw[13]<<8; h = raw[14]|raw[15]<<8; off = 18+raw[0]
a = np.frombuffer(raw, np.uint8, offset=off, count=w*h*3).reshape(h,w,3).copy()
rb = open(RG,'rb').read(); r = np.frombuffer(rb, np.uint8, offset=18+rb[0], count=w*h*3).reshape(h,w,3)
code = lambda x: (x[...,2].astype(np.int32)<<16)|(x[...,1].astype(np.int32)<<8)|x[...,0]
sea = code(r)==0x298ce9
K4 = np.array([[0,1,0],[1,0,1],[0,1,0]]); deg = lambda m: ndimage.convolve(m.astype(int),K4,mode='constant')
WHITE, BLACK = (255,255,255), (0,0,0)   # stored BGR, symmetric
log = []
def net_of(a): f = code(a); return (f==0xff)|(f==0xffff)|(f==0xffffff)
for it in range(50):
    net = net_of(a); lab, n = ndimage.label(net)
    nodes = np.bincount(lab.ravel(), minlength=n+1)
    eh = net[:,1:]&net[:,:-1]; ev = net[1:,:]&net[:-1,:]
    edges = np.bincount(lab[:,1:][eh], minlength=n+1)+np.bincount(lab[1:,:][ev], minlength=n+1)
    cyc = [c for c in range(1,n+1) if edges[c] >= nodes[c]]
    if not cyc: break
    d = deg(net)
    for c in cyc:
        core = lab==c
        while True:            # prune leaves to get the loop core
            leaves = core & (deg(core)<=1)
            if not leaves.any(): break
            core &= ~leaves
        cand = np.argwhere(core & (d==2) & (code(a)==0xff))
        done = False
        for y,x in cand:
            nb = [(y+dy,x+dx) for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)) if net[y+dy,x+dx]]
            if all(d[p]==2 and code(a[p][None])[0]==0xff for p in nb):
                a[y,x] = BLACK
                for p in nb: a[p] = WHITE
                log.append(f'loop cut {x} {h-1-y} (sources at {[(p[1],h-1-p[0]) for p in nb]})'); done = True; break
        if not done: log.append(f'loop comp {c}: no clean cut found')
# rivers with no mouth: remove whole component
net = net_of(a); lab, n = ndimage.label(net)
seaadj = deg(sea)>0
mouth = np.zeros(n+1,bool); mouth[np.unique(lab[net&seaadj])] = True
for c in range(1,n+1):
    if not mouth[c]:
        ys,xs = np.nonzero(lab==c); a[lab==c] = BLACK
        log.append(f'no-mouth river removed: {len(ys)} tiles x {xs.min()}-{xs.max()} y {h-1-ys.max()}-{h-1-ys.min()}')
raw[off:off+w*h*3] = a.tobytes(); open(OUT,'wb').write(raw)
print('\n'.join(log))
