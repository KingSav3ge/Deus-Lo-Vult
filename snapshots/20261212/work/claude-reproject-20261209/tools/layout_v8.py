"""Layout v8 (Ian 12-09 23:19Z). Two blocks, no shear:
 - Americas (plus Greenland and Iceland): moved west rigidly, source column CUT -> x 0. Land west of true 110W stays land
   but becomes impassable.
 - Old World: re-drawn as a cylindrical (Mercator-style) map from real lon/lat: x = A + C*(lon - LON0), y = P(lat).
   Meridians straight, parallels straight. C sets Europe at 1.3x across. Rows per degree = C*sec(lat)*a(lat): a=1 is a
   true-shape Mercator; a<1 squashes vertically where the row budget runs out (tropics, far north).
usage: layout_v8.py OUT_PREFIX [A] [EUROPE_SCALE] [TOPLAT] [BOTLAT] [NORTH_A]"""
import sys, math, json, numpy as np
from PIL import Image
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202'); import georef as gr
arg = lambda i, d: float(sys.argv[i]) if len(sys.argv) > i else d
OUT = sys.argv[1]; A = arg(2, 1500); ES = arg(3, 1.3); TOP = arg(4, 71.0); BOT = arg(5, -10.0); NA = arg(6, 0.6); EA = arg(7, 1.0)
W, H = 3400, 1540; CUT = int(__import__('os').environ.get('CUT', 757)); LON0 = -9.5; ALIGN = __import__('os').environ.get('ALIGN'); YSH = int(__import__('os').environ.get('YSH', 0)); FIXS = __import__('os').environ.get('FIXS')
LV = 'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/base/'
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K = rd(LV + 'map_regions.tga', W, H); G = rd(LV + 'map_ground_types.tga', 6801, 3081)[1::2, 1::2][:H, :W]
F = rd(LV + 'map_features.tga', W, H); sea = K == 0x298ce9
# source tiles per degree of longitude at 48N, so Europe comes out ES times wider
x1 = gr.to_logical(10, 48)[0]; x2 = gr.to_logical(11, 48)[0]; C = ES * (x2 - x1) * 1.0
C = C / (1 / math.cos(math.radians(48))) * (1 / math.cos(math.radians(48)))   # C is columns per degree lon (constant)
C = ES * (x2 - x1)
# rows per degree: true Mercator would be C*sec(lat). Fit the budget with a(lat).
lat = np.linspace(BOT, TOP, 20001); d = lat[1] - lat[0]; sec = 1 / np.cos(np.radians(lat))
sm = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
north = EA - (EA - NA) * sm(lat, 60, 70)
def rows(at):
    a = np.minimum(north, at + (EA - at) * sm(lat, 14, 30)); return C * sec * a
if ALIGN:
    # coasts aligned by latitude: lat 40 sits on the Americas' own row for 40N; the top row is TOP; Europe's scale is solved
    AT = EA; r1 = rows(AT) / C; i40 = np.searchsorted(lat, 40.0)
    need = (H - 1) - gr.to_logical(-60, 40)[1]; have = ((r1[i40 + 1:] + r1[i40:-1]) / 2 * d).sum()
    C = need / have; ES = C / (x2 - x1); r = rows(AT)
    P = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2 * d)]); P += gr.to_logical(-60, 40)[1] - np.interp(40, lat, P)
elif FIXS:
    AT = float(FIXS); r = rows(AT); P = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2 * d)]); P += (H - 1) - P[-1]
else:
    lo, hi = 0.05, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        if (rows(m) * d).sum() > H - 2: hi = m
        else: lo = m
    AT = lo; r = rows(AT); P = np.concatenate([[0], np.cumsum((r[1:] + r[:-1]) / 2 * d)]); P += (H - 1 - P[-1]) / 2
print('Americas rows', {la: round(gr.to_logical(-60, la)[1]) + YSH for la in (0, 20, 30, 40, 50, 60)}); print(f'Europe scale {ES}  cols/deg {C:.2f}  tropical squash a={AT:.2f}  rows used {P[-1]-P[0]:.0f}')
for la in (-20, -10, 0, 20, 30, 40, 50, 60): print(f'  lat {la:4d} -> row {np.interp(la, lat, P):7.1f}')
# Old World inverse: target (X,Y) -> lon,lat -> source tile
Ys = np.arange(H) + .5; latY = np.interp(Ys, P, lat, left=np.nan, right=np.nan)
Xs = np.arange(W) + .5; lonX = LON0 + (Xs - A) / C
LO, LA = np.meshgrid(lonX, latY)
# Cape Verde (an island group, kept whole) is moved CVD degrees nearer Africa so it clears South America
CVD = float(__import__("os").environ.get("CVD", "5")); cv = (LA > 13.8) & (LA < 17.6) & (LO > -25.6 + CVD) & (LO < -22.3 + CVD); LO = np.where(cv, LO - CVD, LO)
LO = np.where((LA > 13.8) & (LA < 17.6) & (LO > -25.6) & (LO < -22.3) & ~cv, 999, LO)
ok = np.isfinite(LA)
sx = np.full((H, W), -1.0); sy = np.full((H, W), -1.0)
# georef to_logical is vectorisable? do it row by row with numpy if supported
try:
    sx[ok], sy[ok] = gr.to_logical(LO[ok], LA[ok])
except Exception:
    for (yy, xx) in zip(*np.nonzero(ok)): sx[yy, xx], sy[yy, xx] = gr.to_logical(LO[yy, xx], LA[yy, xx])
inb = ok & (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
sxi = np.clip(sx.astype(int), 0, W - 1); syi = np.clip(sy.astype(int), 0, H - 1)
# Old World source = east of the Atlantic seam (Iceland and Greenland stay with the Americas)
seam_x = np.array([gr.to_logical(-30.0 if gr.from_logical(2000, y + .5)[1] < 6 else -33.0, gr.from_logical(2000, y + .5)[1])[0] for y in range(H)])
seam_x = np.where(np.arange(H) > gr.to_logical(0, 58)[1], gr.to_logical(-12.5, 62)[0], seam_x)
ow = inb & (sxi >= seam_x[syi])
land_o = ow & ~sea[syi, sxi]
# Americas: rigid shift
YT, XX = np.mgrid[0:H, 0:W]; xa = XX + CUT; YY = np.clip(YT - YSH, 0, H - 1)   # YY = source row of an Americas tile
am = (xa < W) & (xa < seam_x[YY]) & (YT >= YSH)
xai = np.clip(xa, 0, W - 1); land_a = am & ~sea[YY, xai]
# wasteland = land Europeans could not have reached by 1700 (source-tile lon/lat test, Americas block only)
west = np.zeros((H, W), bool)
try:
    lo_s, la_s = gr.from_logical(xai + .5, YY + .5)
except Exception:
    lo_s = np.zeros((H, W)); la_s = np.zeros((H, W))
    for yy in range(H):
        for xx in range(0, 1500): lo_s[yy, xx], la_s[yy, xx] = gr.from_logical(xx + CUT + .5, yy + .5)
west = am & ((((lo_s < -105) & (la_s > 37.5)) | ((lo_s < -114.6) & (la_s > 32.8)) | ((lo_s < -95) & (la_s > 60)) | ((la_s > 68) & (lo_s < -60)) | ((la_s > 72) & (lo_s < -10))))
coll = land_a & land_o; print('collisions', int(coll.sum()))
from scipy import ndimage
dA = ndimage.distance_transform_edt(~land_a); dd = np.where(land_o, dA, 1e9)
for nm, rr in (('north (lat>40)', slice(int(np.interp(40, lat, P)), H)), ('mid', slice(int(np.interp(15, lat, P)), int(np.interp(40, lat, P)))), ('south (<15N)', slice(0, int(np.interp(15, lat, P))))):
    sub = dd[rr]; i = np.unravel_index(np.argmin(sub), sub.shape); print(f'  closest Old World land to the Americas, {nm}: {sub.min():.0f} tiles at x{i[1]} row{i[0]+rr.start}')
PAL = {0x657c00: (150, 160, 90), 0x60a040: (120, 160, 80), 0x008000: (90, 140, 60), 0: (190, 170, 120), 0x004000: (40, 90, 40),
       0x008080: (90, 130, 90), 0x808040: (150, 140, 100), 0x624141: (130, 110, 100), 0xc48080: (235, 235, 235), 0x00ff80: (90, 130, 110), 0x404040: (200, 200, 205)}
def col(gv):
    out = np.full(gv.shape + (3,), (170, 160, 120), np.uint8)
    for v, c in PAL.items(): out[gv == v] = c
    return out
img = np.zeros((H, W, 3), np.uint8); img[:] = (70, 110, 160)
img[land_a] = col(G[YY[land_a], xai[land_a]]); img[land_o] = col(G[syi[land_o], sxi[land_o]])
riv = np.isin(F, [0xff, 0xffff, 0xffffff])
img[land_a & riv[YY, xai]] = (60, 100, 190); img[land_o & riv[syi, sxi]] = (60, 100, 190)
img[land_a & west] = (img[land_a & west] * 0.45 + np.array([95, 85, 80]) * 0.55).astype(np.uint8)
img[coll] = (255, 0, 255)
def gap(la):
    ya = int(gr.to_logical(-60, la)[1]) + YSH; yo = int(np.interp(la, lat, P))
    ea = np.nonzero(land_a[ya, :1500 - CUT + 757 - 760])[0].max() if False else np.nonzero(land_a[ya, :int(gr.to_logical(-50, la)[0]) - CUT])[0].max(); wo = np.nonzero(land_o[yo, 1000:])[0].min() + 1000
    return ea, wo
for la in (45, 38, 30):
    try: ea, wo = gap(la); print(f'Atlantic at {la}N: Americas coast x{ea}, Old World coast x{wo}, gap {wo-ea}')
    except Exception as e: print(la, e)
print('old world east edge col', int(np.nonzero(land_o.any(0))[0].max()))
Image.fromarray(img[::-1]).save(OUT + '-full.png'); Image.fromarray(img[::-1]).resize((W // 2, H // 2), Image.LANCZOS).save(OUT + '.png')
json.dump(dict(A=A, ES=ES, C=C, TOP=TOP, BOT=BOT, NA=NA, AT=AT, CUT=CUT, LON0=LON0), open(OUT + '.json', 'w'))
np.savez_compressed(OUT + '-P.npz', lat=lat, P=P)
