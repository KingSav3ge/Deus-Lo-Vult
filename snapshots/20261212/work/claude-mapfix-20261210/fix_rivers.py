"""Remove river crossroads (a river tile with 4 river neighbours) from map_features.tga.
Prefers deleting neighbouring white (source) pixels. Writes stage2 copy, keeps TGA header layout."""
import sys, numpy as np
from PIL import Image
src, dst = sys.argv[1:3]
im = Image.open(src); f = np.array(im.convert('RGB')).astype(int)
col = lambda c: (f[:,:,0]==c[0])&(f[:,:,1]==c[1])&(f[:,:,2]==c[2])
W_, B_, C_ = (255,255,255), (0,0,255), (0,255,255)
changed = []
for it in range(10):
    R = col(B_)|col(W_)|col(C_); q = np.pad(R,1)
    n = q[:-2,1:-1].astype(int)+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:]
    bad = np.argwhere(R&(n>=4))
    if not len(bad): break
    for r,c in bad:
        nb = [(r+dr,c+dc) for dr,dc in ((-1,0),(1,0),(0,-1),(0,1))]
        rv = [p for p in nb if R[p]]
        if len(rv) < 4: continue
        # delete a white neighbour that is a 1-tile stub first, else any white neighbour
        whites = [p for p in rv if tuple(f[p])==W_]
        if not whites:
            print('no white neighbour at', c, f.shape[0]-1-r); continue
        p = whites[0]; f[p] = 0; R[p] = False; changed.append((int(p[1]), f.shape[0]-1-int(p[0])))
R = col(B_)|col(W_)|col(C_); q = np.pad(R,1)
n = q[:-2,1:-1].astype(int)+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:]
print('removed', len(changed), 'remaining crossroads', int((R&(n>=4)).sum()))
Image.fromarray(f.astype(np.uint8)).save(dst)
open(dst+'.changes.txt','w').write('\n'.join(f'{x} {y}' for x,y in changed))
