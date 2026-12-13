"""Globe-style layout: two Lambert azimuthal equal-area views (one centred on the Americas, one on the Old World) at ONE
scale, placed side by side with the mid-Atlantic cut out. Preview only.
usage: layout_globe.py OUT R XA XO [LATC] [LONA] [LONO]"""
import sys, math, json, numpy as np
from PIL import Image
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202'); import georef as gr
arg = lambda i, d: float(sys.argv[i]) if len(sys.argv) > i else d
OUT = sys.argv[1]; R = arg(2, 1010); XA = arg(3, 640); XO = arg(4, 2250); LATC = arg(5, 28); LONA = arg(6, -78); LONO = arg(7, 35)
W, H = 3400, 1540; YC = arg(8, 790); YCO = arg(9, YC); ROTA = math.radians(arg(10, 0)); ROTO = math.radians(arg(11, 0))
LV = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K = rd(LV + 'map_regions.tga', W, H); G = rd(LV + 'map_ground_types.tga', 6801, 3081)[1::2, 1::2][:H, :W]
F = rd(LV + 'map_features.tga', W, H); sea = K == 0x298ce9; riv = np.isin(F, [0xff, 0xffff, 0xffffff])
def fwd(lon, lat, lon0):
    p, l, p0 = math.radians(lat), math.radians(lon - lon0), math.radians(LATC)
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l)))
    return k * math.cos(p) * math.sin(l), k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l))
def inv(x, y, lon0):
    p0 = math.radians(LATC); rho = np.hypot(x, y); rho = np.where(rho == 0, 1e-12, rho); ok = rho < 1.99
    c = 2 * np.arcsin(np.clip(rho / 2, 0, 1))
    lat = np.arcsin(np.clip(np.cos(c) * math.sin(p0) + y * np.sin(c) * math.cos(p0) / rho, -1, 1))
    lon = math.radians(lon0) + np.arctan2(x * np.sin(c), rho * math.cos(p0) * np.cos(c) - y * math.sin(p0) * np.sin(c))
    return np.degrees(lon), np.degrees(lat), ok
Y, X = np.mgrid[0:H, 0:W].astype(float); X += .5; Y += .5
def block(x0, lon0, yc, rot):
    u, v = (X - x0) / R, (Y - yc) / R; u, v = u * math.cos(rot) + v * math.sin(rot), -u * math.sin(rot) + v * math.cos(rot)
    lon, lat, ok = inv(u, v, lon0)
    sx, sy = gr.to_logical(lon, lat); inb = ok & (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    return lon, lat, inb, np.clip(sx.astype(int), 0, W - 1), np.clip(sy.astype(int), 0, H - 1), ok
loa, laa, ia, sxa, sya, oka = block(XA, LONA, YC, ROTA); loo, lao, io, sxo, syo, oko = block(XO, LONO, YCO, ROTO)
TOPLAT = 72.3
isam = lambda lo, la: (lo < -32) | ((la > 66.8) & (lo < -10))
# fill: where the live map has no data, take land/sea and height from the Victoria 3 world heightmap (Miller, 8192x3616)
VH = np.load('vic3_h8k.npy'); mil = lambda p: np.degrees(1.25 * np.log(np.tan(np.pi / 4 + 0.4 * np.radians(np.clip(p, -89, 89)))))
def vic(lon, lat):
    px = ((lon + 179.8905) / 0.043935).astype(int) % VH.shape[1]; py = np.clip((-22.85514 * mil(lat) + 2108.57).astype(int), 0, VH.shape[0] - 1)
    return VH[py, px].astype(np.int32) - 4884
fa = oka & ~ia & isam(loa, laa) & (laa < TOPLAT); fo = oko & ~io & ~isam(loo, lao) & (lao < TOPLAT)
fo &= ~(oka & isam(loa, laa)); fa &= ~(oko & ~isam(loo, lao) & io)
hv = np.where(fo, vic(loo, lao), np.where(fa, vic(loa, laa), -9999)); newland = (fa | fo) & (hv > -4)
ia &= isam(loa, laa) & (laa < TOPLAT); io &= ~isam(loo, lao) & (lao < TOPLAT)
la_ = ia & ~sea[sya, sxa]; lo_ = io & ~sea[syo, sxo]
waste = la_ & (((loa < -105) & (laa > 37.5)) | ((loa < -114.6) & (laa > 32.8)) | ((loa < -95) & (laa > 60)) | ((laa > 68) & (loa < -60)) | ((loa < -117.5) & (laa > 30)))
print('collisions', int((la_ & lo_).sum()))
from scipy import ndimage
dA = ndimage.distance_transform_edt(~la_); dd = np.where(lo_, dA, 1e9)
for nm, rr in (('north half', slice(900, H)), ('south half', slice(0, 600))):
    sub = dd[rr]; i = np.unravel_index(np.argmin(sub), sub.shape); print(f'  narrowest crossing, {nm}: {sub.min():.0f} tiles (x{i[1]} row{i[0]+rr.start})')
PAL = {0x657c00: (150, 160, 90), 0x60a040: (120, 160, 80), 0x008000: (90, 140, 60), 0: (190, 170, 120), 0x004000: (40, 90, 40),
       0x008080: (90, 130, 90), 0x808040: (150, 140, 100), 0x624141: (130, 110, 100), 0xc48080: (235, 235, 235), 0x00ff80: (90, 130, 110), 0x404040: (200, 200, 205)}
def col(gv):
    out = np.full(gv.shape + (3,), (170, 160, 120), np.uint8)
    for v, c in PAL.items(): out[gv == v] = c
    return out
img = np.zeros((H, W, 3), np.uint8); img[:] = (70, 110, 160)
nodata = ~(ia | io) & ~(isam(loa, laa) & (laa >= TOPLAT)); img[nodata] = (58, 92, 135)
nl = np.zeros((H, W, 3), np.uint8); nl[:] = (120, 160, 80)
for t, c in ((1600, (150, 160, 90)), (6000, (150, 140, 100)), (13000, (130, 110, 100)), (22000, (235, 235, 235))): nl[hv > t] = c
img[(fa | fo) & ~newland] = (70, 110, 160); img[newland] = nl[newland]
print('new land tiles', int(newland.sum()), 'max h', int(hv.max()))
img[la_] = col(G[sya[la_], sxa[la_]]); img[lo_] = col(G[syo[lo_], sxo[lo_]])
img[la_ & riv[sya, sxa]] = (60, 100, 190); img[lo_ & riv[syo, syo * 0 + sxo]] = (60, 100, 190)
img[waste] = (img[waste] * 0.45 + np.array([95, 85, 80]) * 0.55).astype(np.uint8); img[la_ & lo_] = (255, 0, 255)
def pt(lon, lat, x0, lon0):
    x, y = fwd(lon, lat, lon0); r = ROTA if x0 == XA else ROTO; x, y = x * math.cos(r) - y * math.sin(r), x * math.sin(r) + y * math.cos(r)
    return x0 + R * x, (YC if x0 == XA else YCO) + R * y
for nm, a, b in (('Virginia-Lisbon', (-76, 37), (-9.4, 38.7)), ('Newfoundland-Ireland', (-52.7, 47.5), (-10, 52)), ('Recife-Dakar', (-34.9, -8), (-17.5, 14.7)), ('Nova Scotia-Brittany', (-60, 45.5), (-4.7, 48.4))):
    p, q = pt(*a, XA, LONA), pt(*b, XO, LONO); print(f'{nm}: {math.hypot(q[0]-p[0], q[1]-p[1]):.0f} tiles   rows {p[1]:.0f} vs {q[1]:.0f}')
for nm, lon, lat, x0, l0 in (('Baja W', -117.1, 32.5, XA, LONA), ('San Francisco', -122.5, 37.8, XA, LONA), ('Lima', -77, -12, XA, LONA), ('North Cape', 25.8, 71.1, XO, LONO), ('Hormuz', 56, 27, XO, LONO), ('Urals', 60, 56, XO, LONO), ('Delhi', 77, 28.6, XO, LONO), ('Calcutta', 88.3, 22.6, XO, LONO), ('Kilwa', 39.5, -9, XO, LONO)):
    p = pt(lon, lat, x0, l0); print(f'  {nm}: x {p[0]:.0f} row {p[1]:.0f}')
print('old world data east edge col', int(np.nonzero(lo_.any(0))[0].max()), ' rows used', np.nonzero((la_ | lo_).any(1))[0][[0, -1]])
Image.fromarray(img[::-1]).save(OUT + '-full.png'); Image.fromarray(img[::-1]).resize((W // 2, H // 2), Image.LANCZOS).convert('RGB').save(OUT + '.jpg', quality=88)
json.dump(dict(R=R, XA=XA, XO=XO, LATC=LATC, LONA=LONA, LONO=LONO, YC=YC), open(OUT + '.json', 'w'))
