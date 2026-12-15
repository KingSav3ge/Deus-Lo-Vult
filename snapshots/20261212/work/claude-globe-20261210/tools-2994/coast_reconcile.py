"""Make heights and ground agree with the re-projected region map (the authority), tile by tile at the centre node:
sea tile -> centre height < 0 (lakes <= -20), water ground (lakes and coast shallow); land/marker/port tile -> centre
height >= 5, non-water ground; every port gets a shallow, lowered dock tile and touches exactly its own region (moved if
not); no rough ground within 2 nodes of a marker. usage: coast_reconcile.py OUT MARKERS.json"""
import sys, json, numpy as np
from scipy import ndimage
O, MJ = sys.argv[1:3]; B = '/world/maps/base/'; W, H, NW, NH = 3400, 1540, 6801, 3081
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
G = dict(low=0x657c00, ocean=0x400000, deep=0x800000, shallow=0xc40000, impsea=0x000040)
WATER = [0x400000, 0x800000, 0xc40000, 0x000040]; ROUGH = [0x808040, 0x624141, 0xc48080, 0x004000, 0x008080, 0x00ff80]
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; o = 18 + b[0]
    return b[:o], np.frombuffer(b, np.uint8, offset=o, count=w * h * 3).reshape(h, w, 3).copy(), b[o + w * h * 3:]
key = lambda a: (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
def bgr(v): return np.array([v & 255, (v >> 8) & 255, (v >> 16) & 255], np.uint8)
rh, RA, rt = rd(O + B + 'map_regions.tga'); K = key(RA)
gh, GA, gt = rd(O + B + 'map_ground_types.tga'); Gk = key(GA)
th, TA, tt = rd(O + B + 'map_heights.tga'); Tk = key(TA)
hb = open(O + B + 'map_heights.hgt', 'rb').read(); hg = np.frombuffer(hb, '<f4', offset=8).reshape(NH, NW).copy()
sea = K == SEA
lab, n = ndimage.label(sea); sz = np.bincount(lab.ravel()); main = int(np.argmax(sz[1:]) + 1); lake = sea & (lab != main)
landadj = ndimage.binary_dilation(~sea, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & sea
fix = dict()
Tk = key(TA); tsea = lambda T: (T >> 8) == 0
landpx = np.array([[TA[1, 1]]])
# ports: touch exactly one region (their own), dock tile shallow + lowered
mj = json.load(open(MJ)); city = {int(c): tuple(v) for c, v in mj['city_pos'].items()}
moved = 0; docks = 0
D4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
def regat(y, x): return K[y, x] if 0 <= y < H and 0 <= x < W else SEA
for c, (px, py) in [(int(c), tuple(v)) for c, v in mj['port_pos'].items()]:
    if K[py, px] != PORT: continue
    touch = {regat(py + dy, px + dx) for dy, dx in D4} - {SEA, PORT, CITY}
    sl0 = ndimage.label(K == SEA)[0] if 'SL' not in globals() else SL
    globals()['SL'] = sl0
    szs = globals().setdefault('SZS', np.bincount(sl0.ravel()))
    dock_ok = any(0 <= py + dy < H and 0 <= px + dx < W and K[py + dy, px + dx] == SEA and szs[sl0[py + dy, px + dx]] >= 20 for dy, dx in D4)
    if touch != {c} or not dock_ok:
        own = K == c
        cand = sea & ndimage.binary_dilation(own, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
        other = ~sea & ~own & (K != PORT) & (K != CITY)
        cand &= ~ndimage.binary_dilation(other, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
        cand &= ~ndimage.binary_dilation((K == PORT) | (K == CITY), np.ones((3, 3)))
        big = np.isin(sl0, np.nonzero(szs >= 20)[0]) & (sl0 > 0)
        cand2 = ~sea & own & (K != CITY) & ndimage.binary_dilation(big, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
        cand = cand if cand.any() else cand2
        pts = np.argwhere(cand)
        if len(pts):
            d = (pts[:, 0] - py) ** 2 + (pts[:, 1] - px) ** 2; yy, xx = pts[d.argmin()]
            K[py, px] = SEA; RA[py, px] = bgr(SEA); K[yy, xx] = PORT; RA[yy, xx] = bgr(PORT); py, px = int(yy), int(xx); moved += 1
    # port centre is land-height, non-water ground
    hg[2 * py + 1, 2 * px + 1] = max(hg[2 * py + 1, 2 * px + 1], 5.0)
    if key(GA[2 * py + 1, 2 * px + 1][None])[0] in WATER: GA[2 * py + 1, 2 * px + 1] = bgr(G['low'])
    if tsea(Tk[2 * py + 1, 2 * px + 1]): TA[2 * py + 1, 2 * px + 1] = TA[2 * py + 1, 2 * px - 1] if not tsea(Tk[2 * py + 1, 2 * px - 1]) else TA[2 * py + 1, 2 * px - 1]
    best = None
    for dy, dx in D4:
        y2, x2 = py + dy, px + dx
        if 0 <= y2 < H and 0 <= x2 < W and K[y2, x2] == SEA: best = (y2, x2); break
    if best:
        y2, x2 = best; hg[2 * y2 + 1, 2 * x2 + 1] = min(hg[2 * y2 + 1, 2 * x2 + 1], -20.0); GA[2 * y2 + 1, 2 * x2 + 1] = bgr(G['shallow']); docks += 1
fix['ports_moved'] = moved; fix['docks'] = docks
sea = K == SEA
lab, n = ndimage.label(sea); sz = np.bincount(lab.ravel()); main = int(np.argmax(sz[1:]) + 1); lake = sea & (lab != main)
landadj = ndimage.binary_dilation(~sea, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & sea
cy, cx = np.mgrid[0:H, 0:W]; ny, nx = 2 * cy + 1, 2 * cx + 1
hc = hg[ny, nx]; gc = key(GA)[ny, nx]
# sea centres
m = sea & (hc >= 0); hg[ny[m], nx[m]] = -20.0; fix['sea_raised'] = int(m.sum())
m = lake & (hg[ny, nx] > -1); hg[ny[m], nx[m]] = -20.0; fix['lake_lowered'] = int(m.sum())
m = sea & ~np.isin(gc, WATER); want = np.where(lake | landadj, G['shallow'], G['ocean'])
m2 = lake & ~np.isin(gc, [G['shallow'], G['impsea']])
mm = m
GA[ny[mm], nx[mm]] = np.stack([want[mm] & 255, (want[mm] >> 8) & 255, (want[mm] >> 16) & 255], -1); fix['sea_ground'] = int(mm.sum())
# water pixel of the heights tga at sea centres, land pixel at land centres
WPX = bgr(0x0000fe)
tsea = lambda T: (T >> 8) == 0          # heights tga: water is blue-only (0x0000xx, 0 = deepest), land is grey
landpx = TA[ny[~sea & ~tsea(Tk[ny, nx])][:1], nx[~sea & ~tsea(Tk[ny, nx])][:1]]
m = sea & ~tsea(Tk[ny, nx]); TA[ny[m], nx[m]] = WPX; fix['tga_sea'] = int(m.sum())
# land centres
land = ~sea
m = land & (hg[ny, nx] < 5); hg[ny[m], nx[m]] = np.maximum(hg[ny[m], nx[m]], 5.0); fix['land_raised'] = int(m.sum())
gc = key(GA)[ny, nx]
m = land & np.isin(gc, WATER)
if m.any():
    gland = key(GA); okn = ~np.isin(gland, WATER)
    idx = ndimage.distance_transform_edt(~okn, return_distances=False, return_indices=True)
    yy, xx = ny[m], nx[m]; GA[yy, xx] = GA[idx[0][yy, xx], idx[1][yy, xx]]
fix['land_ground'] = int(m.sum())
gc = key(GA)[ny, nx]; m = land & np.isin(gc, [0x624141, 0xc48080]) & (hg[ny, nx] < 150)
GA[ny[m], nx[m]] = bgr(0x808040); fix['low_mountain_to_hills'] = int(m.sum())
Tk = key(TA); m = land & tsea(Tk[ny, nx])
if m.any():
    okt = ~tsea(Tk); idx = ndimage.distance_transform_edt(~okt, return_distances=False, return_indices=True)
    yy, xx = ny[m], nx[m]; TA[yy, xx] = TA[idx[0][yy, xx], idx[1][yy, xx]]
fix['tga_land'] = int(m.sum())
# no rough ground within 2 nodes of a marker
Gk = key(GA); rough = np.isin(Gk, ROUGH); cnt = 0
for y, x in np.argwhere((K == PORT) | (K == CITY)):
    sl = (slice(max(2 * y - 1, 0), 2 * y + 4), slice(max(2 * x - 1, 0), 2 * x + 4))
    r = rough[sl]
    if r.any(): sub = GA[sl]; sub[r] = bgr(G['low']); cnt += int(r.sum())
fix['rough_cleared_nodes'] = cnt
open(O + B + 'map_regions.tga', 'wb').write(rh + RA.tobytes() + rt)
open(O + B + 'map_ground_types.tga', 'wb').write(gh + GA.tobytes() + gt)
open(O + B + 'map_heights.tga', 'wb').write(th + TA.tobytes() + tt)
open(O + B + 'map_heights.hgt', 'wb').write(hb[:8] + hg.astype('<f4').tobytes())
print(fix)
