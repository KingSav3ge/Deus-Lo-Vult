"""Layout v7 (Ian 12-09 23:19Z): Americas move west rigidly (110W cut column -> x 0); the Old World moves west and is
scaled conformally by latitude (Mercator-like: the same factor across and down at each latitude), 1.3 over Europe /
North Africa / Near East, smaller over sub-Saharan Africa. Two rigid/conformal blocks split by a mid-Atlantic seam.
usage: layout_v7.py OUT.png [A] [S_SOUTH] [TOPLAT]"""
import sys, numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202'); import georef as gr
OUT = sys.argv[1]; A = float(sys.argv[2]) if len(sys.argv) > 2 else 1122; SS = float(sys.argv[3]) if len(sys.argv) > 3 else 0.7
W, H = 3400, 1540; LV = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K = rd(LV + 'map_regions.tga', W, H); G = rd(LV + 'map_ground_types.tga', 6801, 3081)[1::2, 1::2][:H, :W]
F = rd(LV + 'map_features.tga', W, H); sea = K == 0x298ce9
CUT = 757; XANC = 2259.0                       # Lisbon meridian is the Old World anchor
lat_row = np.array([gr.from_logical(2200.5, y + .5)[1] for y in range(H)])
sm = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
s = SS + (1.3 - SS) * sm(lat_row, 4, 22) - 0.3 * sm(lat_row, 62, 70)
Gy = np.concatenate([[0], np.cumsum(s)])[:-1]
TOP = Gy[-1] + s[-1]; off = 0.0
if TOP > H: off = 0.0                          # anything above the top row falls off (Arctic)
print('Old World rows needed', round(TOP), '-> lost at top', max(0, round(TOP - H)), 'rows; lat at map top', round(float(np.interp(H, Gy, lat_row)), 1))
# seam: middle of the widest sea run near mid-Atlantic, per row, smoothed
seam = np.full(H, 1960.0)
for y in range(H):
    row = sea[y]; best = None; x = 1300
    while x < 2300:
        if row[x]:
            l = x
            while x < 2400 and row[x]: x += 1
            if best is None or x - l > best[1] - best[0]: best = (l, x)
        x += 1
    if best: seam[y] = (best[0] + best[1]) / 2
seam = ndimage.gaussian_filter1d(ndimage.median_filter(seam, 31), 8)
# Iceland and the Faroes stay with the Old World: push the seam west of Iceland in the north
seam[lat_row > 60] = np.minimum(seam[lat_row > 60], 1940)
# render
img_k = np.zeros((H, W), np.int64) - 1; src = np.zeros((H, W), np.int8)
Y, X = np.mgrid[0:H, 0:W].astype(float)
# Americas
xa = X + CUT; ok_a = (xa < seam[Y.astype(int)]) & (xa < W)
# Old World
yo = np.interp(Y, Gy, np.arange(H)); yi = np.clip(np.round(yo).astype(int), 0, H - 1); so = s[yi]
xo = XANC + (X - A) / so; ok_o = (xo >= seam[yi]) & (xo < W) & (Y < TOP)
la = np.zeros((H, W), bool); lo_ = np.zeros((H, W), bool)
xai = np.clip(np.round(xa).astype(int), 0, W - 1); xoi = np.clip(np.round(xo).astype(int), 0, W - 1)
la[ok_a] = ~sea[Y.astype(int)[ok_a], xai[ok_a]]; lo_[ok_o] = ~sea[yi[ok_o], xoi[ok_o]]
print('collision tiles (land on land)', int((la & lo_).sum()))
PAL = {0x657c00: (150, 160, 90), 0x60a040: (120, 160, 80), 0x008000: (90, 140, 60), 0: (190, 170, 120), 0x004000: (40, 90, 40),
       0x008080: (90, 130, 90), 0x808040: (150, 140, 100), 0x624141: (130, 110, 100), 0xc48080: (235, 235, 235), 0x00ff80: (90, 130, 110), 0x404040: (200, 200, 205)}
def col(gv):
    out = np.full(gv.shape + (3,), (170, 160, 120), np.uint8)
    for v, c in PAL.items(): out[gv == v] = c
    return out
img = np.zeros((H, W, 3), np.uint8); img[:] = (70, 110, 160)
ga = G[Y.astype(int), xai]; go = G[yi, xoi]
img[la & ~lo_] = col(ga[la & ~lo_]); img[lo_] = col(go[lo_]); img[la & lo_] = (255, 0, 255)
fa = np.isin(F[Y.astype(int), xai], [0xff, 0xffff, 0xffffff]) & la; fo = np.isin(F[yi, xoi], [0xff, 0xffff, 0xffffff]) & lo_
img[fa | fo] = (60, 100, 190)
# west of the cut is land to the edge (impassable fill), shown darker
for la_ in (38, 10):
    y0 = int(gr.to_logical(-30, la_)[1])
    am = np.where(la[y0])[0]; om = np.where(lo_[y0])[0]
    am = am[am < 1500]; om = om[om > (am.max() if len(am) else 0)]
    if len(am) and len(om): print(f'Atlantic at {la_}N: {om.min() - am.max()} tiles (now {"962" if la_ == 38 else "745"})')
eastfree = W - 1 - (A + 1.3 * (W - XANC)); print('free east columns at 1.3 rows:', int(eastfree))
im = Image.fromarray(img[::-1]).resize((W // 2, H // 2), Image.LANCZOS); im.save(OUT)
