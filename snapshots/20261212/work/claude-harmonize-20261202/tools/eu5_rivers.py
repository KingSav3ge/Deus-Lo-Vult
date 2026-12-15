"""Warp EU5 rivers.png onto the DLVA 3400x1540 tile grid using the EU5 registration (local affine on control points).
Writes reference/eu5_rivers_on_dlva.npz: cls (uint8, max EU5 river index per tile; 0 none)."""
import json, numpy as np
from PIL import Image
from scipy.interpolate import RegularGridInterpolator
Image.MAX_IMAGE_PIXELS = None
R = json.load(open('C:/Users/ian_c/Documents/DLVA/work/eu5-reference/tools/_cache/_reg.json'))
PI = np.array(R['PI'], float); QI = np.array(R['QI'], float); WR = R['wrap_x']
def local(pt, k=10):
    d = np.hypot(*(PI - pt).T); nn = np.argsort(d)[:k]
    if d[nn[0]] > 400: nn = np.argsort(d)[:25]
    w = 1 / (d[nn] + 20); A = np.c_[PI[nn], np.ones(len(nn))] * w[:, None]
    s, *_ = np.linalg.lstsq(A, QI[nn] * w[:, None], rcond=None); return np.r_[pt, 1] @ s
a = np.array(Image.open('D:/SteamLibrary/steamapps/common/Europa Universalis V/game/in_game/map_data/rivers.png'))
ys, xs = np.nonzero((a >= 3) & (a < 254)); cls = a[ys, xs]
ux = np.where(xs > WR, xs - 16384, xs).astype(float)
gx = np.arange(ux.min() - 64, ux.max() + 128, 64.); gy = np.arange(0, 8192 + 64, 64.)
G = np.array([[local(np.array([x, y])) for x in gx] for y in gy])
fx = RegularGridInterpolator((gy, gx), G[..., 0]); fy = RegularGridInterpolator((gy, gx), G[..., 1])
P = np.c_[ys.astype(float), ux]; X = np.rint(fx(P)).astype(int); Y = np.rint(fy(P)).astype(int)
ok = (X >= 0) & (X < 3400) & (Y >= 0) & (Y < 1540)
out = np.zeros((1540, 3400), np.uint8); np.maximum.at(out, (Y[ok], X[ok]), cls[ok])
np.savez_compressed('C:/Users/ian_c/Documents/DLVA/work/claude-harmonize-20261202/reference/eu5_rivers_on_dlva.npz', cls=out)
print('river px', len(xs), 'in frame', int(ok.sum()), 'tiles', int((out > 0).sum()), {int(c): int((out == c).sum()) for c in np.unique(out) if c})
