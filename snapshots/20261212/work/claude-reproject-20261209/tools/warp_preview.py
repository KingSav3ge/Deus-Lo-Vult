"""Preview a smooth re-projection: per-row x warp from a density field (bigger where weight > 1), plus a y warp from row means.
usage: warp_preview.py OUT.png"""
import sys, numpy as np
from scipy import ndimage
from PIL import Image
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202')
import georef as gr
D = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
b = open(D + 'map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=3400 * 1540 * 3).reshape(1540, 3400, 3)[..., ::-1]
H, W = 1540, 3400
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
lon, lat = gr.from_logical(xx + .5, yy + .5)
def box(lo0, lo1, la0, la1, soft=4.0):
    f = lambda v, a_, b_: 1 / (1 + np.exp(-(v - a_) / soft)) * (1 - 1 / (1 + np.exp(-(v - b_) / soft)))
    return f(lon, lo0, lo1) * f(lat, la0, la1)
w = np.ones((H, W), np.float32)
w += 0.30 * box(-11, 62, 28, 60)                      # Europe, Mediterranean, Near East, Iran
w -= 0.50 * box(-62, -12, -40, 66, 3)                 # open Atlantic
w -= 0.30 * box(-15, 35, 15, 30)                      # Sahara
w -= 0.30 * box(36, 56, 15, 30)                       # Arabian interior
w -= 0.30 * box(55, 180, 58, 90)                      # Siberia
w -= 0.30 * box(-140, -60, 60, 90)                    # Arctic Canada
w -= 0.30 * box(-60, -15, 60, 90)                     # Greenland
w = np.clip(ndimage.gaussian_filter(w, 25), 0.35, 2)
cx = np.cumsum(w, 1); cx = cx / cx[:, -1:] * (W - 1)  # new x of each old column, per row
rowm = w.mean(1); cy = np.cumsum(rowm); cy = cy / cy[-1] * (H - 1)
# inverse map: for each new (y', x') find old (y, x)
oy = np.interp(np.arange(H), cy, np.arange(H)).astype(np.float32)
out = np.zeros_like(a)
for yn in range(H):
    y = int(round(oy[yn])); ox = np.interp(np.arange(W), cx[y], np.arange(W))
    out[yn] = a[y, np.clip(np.round(ox).astype(int), 0, W - 1)]
# Atlantic width after, at 40N and 10N
for la_ in (45, 38, 10):
    x0, y0 = gr.to_logical(-30, la_); y0 = int(y0)
    sea = (a[y0] == (233, 140, 41)[::-1]).all(-1) if False else ((a[y0, :, 0] == 41) & (a[y0, :, 1] == 140) & (a[y0, :, 2] == 233))
    l = r = int(x0)
    while l > 0 and sea[l - 1]: l -= 1
    while r < W - 1 and sea[r + 1]: r += 1
    print(f'lat {la_}: ocean {r - l} -> {int(cx[y0, r] - cx[y0, l])} tiles')
def show(img):
    im = Image.fromarray(np.ascontiguousarray(img[::-1])); return im.resize((W // 2, H // 2), Image.NEAREST)
A, B = show(a), show(out)
c = Image.new('RGB', (W // 2, H + 10), 'white'); c.paste(A, (0, 0)); c.paste(B, (0, H // 2 + 10)); c.save(sys.argv[1])
np.save('w_field.npy', w)
