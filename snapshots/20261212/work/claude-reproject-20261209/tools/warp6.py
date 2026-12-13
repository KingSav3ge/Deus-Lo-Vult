"""Preview v5 (separable: one column profile for all rows + one row profile, so no shear)
Preview v4: separable smooth warp. Each row's new x = running sum of a weight field (no renormalising, west edge fixed),
so any space saved shows up as free columns on the east edge. Rows use one shared latitude profile (enlarged 30-60N).
usage: warp4.py OUT.png"""
import sys, numpy as np
from scipy import ndimage
from PIL import Image
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202')
import georef as gr
D = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
b = open(D + 'map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=3400 * 1540 * 3).reshape(1540, 3400, 3)[..., ::-1]
H, W = 1540, 3400
SEA = np.array([41, 140, 233], np.uint8)
import sys as _s
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
lon, lat = gr.from_logical(xx + .5, yy + .5)
a = a.copy(); WEST = (lon < -110) & (lon > -179) & (xx < 1300); a[WEST] = SEA; print('masked west of 110W:', int(WEST.sum()))
def box(lo0, lo1, la0, la1, soft=3.0):
    f = lambda v, a_, b_: 1 / (1 + np.exp(-(v - a_) / soft)) * (1 - 1 / (1 + np.exp(-(v - b_) / soft)))
    return f(lon, lo0, lo1) * f(lat, la0, la1)
lon_col = gr.from_logical(np.arange(W) + .5, np.full(W, 770.5))[0]
sg = lambda v, a_, b_, k=2.5: 1 / (1 + np.exp(-(v - a_) / k)) * (1 - 1 / (1 + np.exp(-(v - b_) / k)))
wc = 1 + 0.30 * sg(lon_col, -11, 60) - 0.58 * sg(lon_col, -50, -13)
wc = ndimage.gaussian_filter1d(wc, 10)
CROP = int(gr.to_logical(-110, 15)[0]); wc[:CROP] = 0.0; print("crop at column", CROP)
cxc = np.cumsum(wc) - wc[CROP]
cx = np.broadcast_to(cxc, (H, W))
# vertical: enlarge 30-60N by 25%, squeeze the far north and far south
la_row = gr.from_logical(np.full(H, 1700.5), np.arange(H) + .5)[1]
s = lambda v, a_, b_, k=3: 1 / (1 + np.exp(-(v - a_) / k)) * (1 - 1 / (1 + np.exp(-(v - b_) / k)))
rw = 1 + 0.30 * s(la_row, 28, 62) - 0.30 * s(la_row, 66, 99) - 0.20 * s(la_row, 12, 26) - 0.15 * s(la_row, -90, -30)
cy = np.cumsum(rw); cy = (cy - cy[0]) / (cy[-1] - cy[0]) * (H - 1)
oy = np.interp(np.arange(H), cy, np.arange(H))
out = np.empty_like(a); out[...] = SEA
free = []
for yn in range(H):
    y = int(round(oy[yn])); row = cx[y]
    nmax = int(min(W - 1, row[-1])); xs = np.arange(nmax + 1)
    ox = np.interp(xs, row[CROP:], np.arange(CROP, W)); out[yn, :nmax + 1] = a[y, np.round(ox).astype(int)]
    free.append(W - 1 - row[-1])
free = np.array(free); print('free east columns: min', int(free.min()), 'median', int(np.median(free)), 'max', int(free.max()))
if free.min() < 0: print('WARNING: some rows overflow the map')
sea = (a == SEA).all(-1)
for la_ in (55, 45, 38, 20, 10):
    x0, y0 = gr.to_logical(-30, la_); y0 = int(y0); l = r = int(x0)
    while l > 0 and sea[y0, l - 1]: l -= 1
    while r < W - 1 and sea[y0, r + 1]: r += 1
    print(f'lat {la_}: Atlantic {r - l} -> {int(cx[y0, r] - cx[y0, l])} tiles')
for nm, lo, la in (('Iberia-to-Constantinople', None, None),):
    xa, ya = gr.to_logical(-4, 40); xb, yb = gr.to_logical(29, 41); print('Madrid-Constantinople', int(xb - xa), '->', int(cx[int(ya), int(xb)] - cx[int(ya), int(xa)]))
np.savez_compressed('warp_v6.npz', cx=cxc.astype(np.float32), cy=cy.astype(np.float32), crop=CROP)
show = lambda img: Image.fromarray(np.ascontiguousarray(img[::-1])).resize((W // 2, H // 2), Image.NEAREST)
c = Image.new('RGB', (W // 2, H + 10), 'white'); c.paste(show(a), (0, 0)); c.paste(show(out), (0, H // 2 + 10)); c.save(sys.argv[1])
