"""Preview v3: rigid Old-World slide (Atlantic cut) + a Gastner-Newman diffusion cartogram that enlarges the areas Ian cares
about and squeezes empty ones, topology-preserving and smooth. Writes the inverse map new->old for all layers.
usage: cartogram.py N OUT.png"""
import sys, numpy as np
from scipy import ndimage
from scipy.fft import dctn, idctn
from PIL import Image
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202')
import georef as gr
N, OUT = int(sys.argv[1]), sys.argv[2]
D = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
b = open(D + 'map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=3400 * 1540 * 3).reshape(1540, 3400, 3)[..., ::-1]
H, W = 1540, 3400
sea = (a[..., 0] == 41) & (a[..., 1] == 140) & (a[..., 2] == 233)
# ---- step 1 seam/shift (same as v2)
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
shift = ndimage.gaussian_filter1d(ndimage.minimum_filter1d(shift, 31), 12)
seam = ndimage.median_filter(np.where(seam < 0, 1900, seam), 15)
# ---- density on the ORIGINAL map (old coords), then carried to shifted coords
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
lon, lat = gr.from_logical(xx + .5, yy + .5)
def box(lo0, lo1, la0, la1, soft=3.0):
    f = lambda v, a_, b_: 1 / (1 + np.exp(-(v - a_) / soft)) * (1 - 1 / (1 + np.exp(-(v - b_) / soft)))
    return f(lon, lo0, lo1) * f(lat, la0, la1)
rho = np.ones((H, W), np.float32)
rho += 0.8 * box(-11, 60, 30, 60)            # Europe, Med, Near East, Iran: area x1.8 (~x1.34 linear)
rho -= 0.45 * box(-15, 33, 16, 29.5)         # Sahara
rho -= 0.45 * box(38, 56, 16, 28)            # Arabian interior
rho -= 0.45 * box(58, 180, 58, 90)           # Siberia
rho -= 0.45 * box(-170, -15, 62, 90)         # Arctic Canada + Greenland
rho = np.clip(ndimage.gaussian_filter(rho, 12), 0.3, 3)
# shifted-coords density: east of seam moves left by shift
rho_s = np.full((H, W), 0.55, np.float32)    # freed eastern strip is cheap space
for y in range(H):
    s = int(round(shift[y])); sm = int(seam[y])
    rho_s[y, :sm] = rho[y, :sm]
    rho_s[y, sm - 0: W - s] = rho[y, sm + s: W] if W - s > sm else rho_s[y, sm:W - s]
# ---- diffusion cartogram on a coarse grid
F = 4; h, w = H // F, W // F
r0 = rho_s[:h * F, :w * F].reshape(h, F, w, F).mean((1, 3)).astype(np.float64)
ky = np.pi * np.arange(h) / h; kx = np.pi * np.arange(w) / w
K2 = ky[:, None] ** 2 + kx[None, :] ** 2
R0 = dctn(r0, norm='ortho')
py, px = np.mgrid[0:h, 0:w].astype(np.float64) + 0.5
t, dt = 0.0, 0.5
for it in range(4000):
    def field(tt):
        R = idctn(R0 * np.exp(-K2 * tt), norm='ortho')
        gy, gx = np.gradient(R)
        return -gx / R, -gy / R
    vx, vy = field(t)
    sx = ndimage.map_coordinates(vx, [py - .5, px - .5], order=1, mode='nearest')
    sy = ndimage.map_coordinates(vy, [py - .5, px - .5], order=1, mode='nearest')
    px = np.clip(px + dt * sx, 0, w); py = np.clip(py + dt * sy, 0, h); t += dt
    if it % 200 == 0:
        m = np.abs(sx).max() + np.abs(sy).max()
        if m < 1e-3: break
        dt = min(4.0, dt * 1.5)
print('cartogram steps', it, 't', round(t))
# forward map coarse (shifted coords -> new coords); invert by scattered interpolation
from scipy.interpolate import griddata
src = np.stack([(py.ravel()) * F, (px.ravel()) * F], 1)
orig = np.stack([(np.mgrid[0:h, 0:w][0].ravel() + .5) * F, (np.mgrid[0:h, 0:w][1].ravel() + .5) * F], 1)
gy_, gx_ = np.mgrid[0:H:2, 0:W:2]
inv = griddata(src, orig, (gy_, gx_), method='linear')
inv_y = ndimage.zoom(np.nan_to_num(inv[..., 0], nan=-1), 2, order=1)[:H, :W]; inv_x = ndimage.zoom(np.nan_to_num(inv[..., 1], nan=-1), 2, order=1)[:H, :W]
ys, xs = inv_y, inv_x                      # shifted-map coords
yi = np.clip(np.round(ys).astype(int), 0, H - 1)
xo = np.where(xs >= seam[yi], xs + shift[yi], xs)
ok = (xo >= 0) & (xo < W) & (ys >= 0) & (ys < H)
out = np.empty_like(a); out[...] = (41, 140, 233)
out[ok] = a[np.clip(np.round(ys[ok]).astype(int), 0, H - 1), np.clip(np.round(xo[ok]).astype(int), 0, W - 1)]
np.savez_compressed('inverse_map_v3.npz', xo=xo.astype(np.float32), yo=ys.astype(np.float32), ok=ok)
# linear scale reached: Europe vs before
def lin(lo, la):
    x, y = gr.to_logical(lo, la); return x, y
print('done')
show = lambda img: Image.fromarray(np.ascontiguousarray(img[::-1])).resize((W // 2, H // 2), Image.NEAREST)
c = Image.new('RGB', (W // 2, H + 10), 'white'); c.paste(show(a), (0, 0)); c.paste(show(out), (0, H // 2 + 10)); c.save(OUT)
Image.fromarray(np.ascontiguousarray(out[::-1])).save('warped_regions_v3.png')
