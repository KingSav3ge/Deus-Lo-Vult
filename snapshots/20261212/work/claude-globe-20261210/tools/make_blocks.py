"""Where a map tile is valid in both views (mid-ocean), give it to the view whose land is nearer. Writes blockmap.npy."""
import sys, os, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__)); import globe as g
g.BLK = None; W, H = g.W, g.H
D = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
b = open(D + 'map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * g.SH * 3).reshape(g.SH, W, 3)
land0 = ((a[..., 2].astype(int) << 16) | (a[..., 1].astype(int) << 8) | a[..., 0]) != 0x298ce9
VH = np.load(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'vic3_h8k.npy'))
mil = lambda p: np.degrees(1.25 * np.log(np.tan(np.pi / 4 + 0.4 * np.radians(np.clip(p, -89, 89)))))
Y, X = np.mgrid[0:H, 0:W].astype(float); res = []
for k in (1, 2):
    lo, la, ok = g._inv(X, Y, g.BL[k]); am = g.is_am(lo, la); v = ok & (la < g.TOPLAT) & (am if k == 1 else ~am)
    sx, sy = g.gr.to_logical(lo, la); live = v & (sx > -.5) & (sx < W - .5) & (sy > -.5) & (sy < g.SH - .5)
    ld = np.zeros((H, W), bool); ld[live] = land0[np.rint(sy[live]).astype(int), np.rint(sx[live]).astype(int)]
    px = ((lo + 179.8905) / 0.043935).astype(int) % VH.shape[1]; py = np.clip((-22.85514 * mil(la) + 2108.57).astype(int), 0, VH.shape[0] - 1)
    ld |= v & ~live & (VH[py, px] > 4880); res.append((v, ld))
(v1, l1), (v2, l2) = res; print('land in both views', int((l1 & l2).sum()))
d1 = ndimage.distance_transform_edt(~l1); d2 = ndimage.distance_transform_edt(~l2)
blk = np.where(v1 & v2, np.where(l1, 1, np.where(l2, 2, np.where(d1 <= d2, 1, 2))), np.where(v1, 1, np.where(v2, 2, 0))).astype(np.uint8)
np.save(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'blockmap.npy'), blk); print('tiles: none', int((blk == 0).sum()), 'americas', int((blk == 1).sum()), 'old world', int((blk == 2).sum()), 'contested', int((v1 & v2).sum()))
