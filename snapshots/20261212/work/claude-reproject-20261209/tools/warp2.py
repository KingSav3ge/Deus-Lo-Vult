"""Preview v2: (1) slide the Old World west as one rigid block by N tiles (N tapers only where the Atlantic is narrow, in the Arctic);
(2) a smooth lens that enlarges Europe, the Mediterranean and the Near East and squeezes the ring around them.
Builds the inverse map (new -> old) so every layer can be resampled the same way. usage: warp2.py N MAG OUT.png"""
import sys, numpy as np
from scipy import ndimage
from PIL import Image
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202')
import georef as gr
N, MAG, OUT = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
D = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
b = open(D + 'map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=3400 * 1540 * 3).reshape(1540, 3400, 3)[..., ::-1]
H, W = 1540, 3400
sea = (a[..., 0] == 41) & (a[..., 1] == 140) & (a[..., 2] == 233)
# --- step 1: per-row seam inside the Atlantic run that contains lon -30 (fallback -20 / -10 in the north)
shift = np.zeros(H); seam = np.full(H, -1)
for y in range(H):
    best = None
    for lo in (-30, -20, -12, -40):
        x0, _ = gr.to_logical(lo, gr.from_logical(1700, y + .5)[1]); x = int(np.clip(x0, 0, W - 1))
        if not sea[y, x]: continue
        l = r = x
        while l > 0 and sea[y, l - 1]: l -= 1
        while r < W - 1 and sea[y, r + 1]: r += 1
        if best is None or r - l > best[1] - best[0]: best = (l, r)
    if best: seam[y] = (best[0] + best[1]) // 2; shift[y] = max(0, min(N, best[1] - best[0] - 60))
    else: shift[y] = 0
shift = ndimage.minimum_filter1d(shift, 31); shift = ndimage.gaussian_filter1d(shift, 12)
seam = np.where(seam < 0, 1900, seam); seam = ndimage.median_filter(seam, 15)
# --- step 2: lens on the shifted map, centred on the Mediterranean
cxl, cyl = gr.to_logical(22, 41); cxl -= N
R0, R1 = 420.0, 900.0      # full magnification inside R0, back to identity at R1
def lens_fwd(r):
    r = np.asarray(r, float); out = r * MAG
    k = r > R0
    t = np.clip((r - R0) / (R1 - R0), 0, 1); s = t * t * (3 - 2 * t)
    # blend from magnified to identity, keeping it monotone
    out = np.where(k, (R0 * MAG + (r - R0) * (MAG + (1 - MAG) * s)) * (1 - s) + r * s, out)
    return out
rr = np.linspace(0, 3000, 30001); ff = lens_fwd(rr)
assert np.all(np.diff(ff) > 0), 'lens not monotone'
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
dx, dy = xx - cxl, (yy - cyl) * 1.0; r = np.hypot(dx, dy) + 1e-6
r_old = np.interp(r, ff, rr); xs = cxl + dx * r_old / r; ys = cyl + dy * r_old / r      # shifted-map coords
# undo step 1: old x = xs + shift[y] if xs is east of the seam
yi = np.clip(np.round(ys).astype(int), 0, H - 1)
xo = np.where(xs >= seam[yi] - shift[yi], xs + shift[yi], xs)
ok = (xo >= 0) & (xo < W) & (ys >= 0) & (ys < H)
out = np.zeros_like(a); out[...] = (41, 140, 233)
out[ok] = a[np.clip(np.round(ys[ok]).astype(int), 0, H - 1), np.clip(np.round(xo[ok]).astype(int), 0, W - 1)]
np.savez_compressed('inverse_map.npz', xo=xo.astype(np.float32), yo=ys.astype(np.float32), ok=ok)
for la_ in (45, 38, 10):
    y0 = int(gr.to_logical(-30, la_)[1]); print(f'lat {la_}: shift {shift[y0]:.0f}')
print('east columns freed (approx):', int(W - 1 - np.max(np.where(~sea.all(0))[0]) + N), '(before lens)')
show = lambda img: Image.fromarray(np.ascontiguousarray(img[::-1])).resize((W // 2, H // 2), Image.NEAREST)
c = Image.new('RGB', (W // 2, H + 10), 'white'); c.paste(show(a), (0, 0)); c.paste(show(out), (0, H // 2 + 10)); c.save(OUT)
