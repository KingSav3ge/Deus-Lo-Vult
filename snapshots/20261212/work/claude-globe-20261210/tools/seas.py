import sys, numpy as np
from scipy import ndimage
sys.path.insert(0, 'tools'); import globe as g
W, H = g.W, g.H
b = open('stage/data/world/maps/base/map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * H * 3).reshape(H, W, 3)
k = (a[..., 2].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 0]; sea = k == 0x298ce9
lab, n = ndimage.label(sea); sz = np.bincount(lab.ravel()); sz[0] = 0
for i in np.argsort(sz)[::-1][:7]:
    ys, xs = np.nonzero(lab == i); _, lo, la = g.inv(xs.mean(), ys.mean()); print('sea body', int(sz[i]), 'x', xs.min(), xs.max(), 'y', ys.min(), ys.max(), 'centre lon/lat', round(float(lo), 1), round(float(la), 1))
# narrowest Atlantic gaps between the two land masses
T = np.load('build-data/TILES.npz'); blk = T['blk']; land = ~sea
from scipy.ndimage import distance_transform_edt as edt
d = edt(~(land & (blk == 2))); la1 = land & (blk == 1); ys, xs = np.nonzero(la1); i = d[la1].argmin(); print('narrowest land gap Americas-Old World', round(float(d[la1].min())), 'tiles at', xs[i], ys[i])
for nm, y in (('row of Virginia', 1091), ('row of Newfoundland', 1283)):
    r1 = np.nonzero(la1[y])[0]; r2 = np.nonzero((land & (blk == 2))[y])[0]; print(nm, 'ocean width', int(r2[r2 > r1.max()].min() - r1.max()) if len(r1) and len(r2) else None)
