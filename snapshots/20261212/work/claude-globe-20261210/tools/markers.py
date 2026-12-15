"""After reproject_layers.py: drop the regions lost to the 110W cut from the main map, park them as placeholder cells in the
free eastern strip (one coastal band, two rows of cells, each with a port), and re-place every settlement and port marker.
usage: markers_placeholders.py DATA OUT REPORT.json   (OUT = stage data dir holding the re-projected rasters)"""
import sys, os, re, json, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__)); import warp as WP
D, O, REP = sys.argv[1:4]
B = '/world/maps/base/'; W, H, NW, NH = 3400, 1750, 6801, 3501; SEAK = 0x298ce9
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; bpp = b[16] // 8; o = 18 + b[0]
    return b[:o], np.frombuffer(b, np.uint8, offset=o, count=w * h * bpp).reshape(h, w, bpp).copy(), b[o + w * h * bpp:]
def wr(p, hdr, a, tail): open(p, 'wb').write(hdr + np.ascontiguousarray(a).tobytes() + tail)
key = lambda a: (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
def unkey(k): return np.stack([k & 255, (k >> 8) & 255, (k >> 16) & 255], -1).astype(np.uint8)
dr = [l.split(';')[0].rstrip() for l in open(D + B + 'descr_regions.txt', encoding='latin-1').read().splitlines()]; dr = [l for l in dr if l.strip()]
col2reg = {}
for j in range(len(dr) - 6):
    if dr[j].startswith((' ', '\t')): continue
    o = 1 if dr[j + 1].strip().startswith('legion') else 0
    if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$', dr[j + 4 + o]):
        r, g, b_ = map(int, dr[j + 4 + o].split()); col2reg[(r << 16) | (g << 8) | b_] = dr[j].strip()
K0 = key(rd(D + B + 'map_regions.tga')[1])
K4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def landnb(K, y, x):
    c = [K[y + dy, x + dx] for dy, dx in K4 if 0 <= y + dy < K.shape[0] and 0 <= x + dx < W]
    c = [v for v in c if v not in (0, 0xffffff, SEAK)]; return max(set(c), key=c.count) if c else None
city, ports = {}, {}
for y, x in np.argwhere(K0 == 0):
    c = landnb(K0, y, x)
    if c is not None: city[c] = (x, y)
for y, x in np.argwhere(K0 == 0xffffff):
    c = landnb(K0, y, x)
    if c is not None: ports[c] = (x, y)
removed_area = WP.west_mask().copy(); removed_area[:, :WP.CROP] = True
present = set(np.unique(K0).tolist()) - {0, 0xffffff, SEAK}
removed = set()
for c in present:
    if c in city: 
        x, y = city[c]
        if removed_area[y, x]: removed.add(c)
    else:
        m = K0 == c
        if removed_area[m].mean() > 0.5: removed.add(c)
print('removed regions', len(removed))
# ---- new map: give remnant pixels of removed regions to neighbours
hdr, A, tail = rd(O + B + 'map_regions.tga'); K = key(A)
rem = np.isin(K, list(removed))
keep_land = ~rem & (K != SEAK)
idx = ndimage.distance_transform_edt(~keep_land, return_distances=False, return_indices=True)
K[rem] = K[idx[0][rem], idx[1][rem]]
# ---- the lost regions take over the new land (holding colour 0x010203): one Voronoi cell each, seeds spread evenly
T = np.load(O + '/TILES.npz'); lat = T['lat']; newland = K == 0x010203
hh0 = np.frombuffer(open(O + B + 'map_heights.hgt', 'rb').read(), '<f4', offset=8).reshape(NH, NW)[1::2, 1::2][:H, :W]
rl = sorted(removed, key=lambda c: col2reg.get(c, ''))
WC = json.load(open(O + '/WC.json'))['WC']; XX = np.mgrid[0:H, 0:W][1]
core = newland & ndimage.binary_erosion(newland, iterations=4) & (XX < WC - 10) & (T['blk'] == 2) & (hh0 < 2500)
pts = np.argwhere(core)[::3]; rng = np.random.default_rng(7); seeds = [pts[rng.integers(len(pts))]]
dmin = ((pts - seeds[0]) ** 2).sum(1).astype(float)
while len(seeds) < len(rl):
    i = int(dmin.argmax()); seeds.append(pts[i]); dmin = np.minimum(dmin, ((pts - pts[i]) ** 2).sum(1))
seeds = np.array(seeds); lab = np.zeros((H, W), np.int32) - 1
for sl in range(0, H, 64):
    yy, xx = np.nonzero(newland[sl:sl + 64]); 
    if not len(yy): continue
    d = (yy[:, None] + sl - seeds[None, :, 0]) ** 2 + (xx[:, None] - seeds[None, :, 1]) ** 2; lab[yy + sl, xx] = d.argmin(1)
order = np.lexsort((seeds[:, 0], seeds[:, 1])); cells = {}
for rank, si in enumerate(order):
    c = rl[rank]; K[lab == si] = c; cells[c] = (int(seeds[si][1]), int(seeds[si][0]), 0)
assert not (K == 0x010203).any()
# ---- markers
out_city, out_port, moved = {}, {}, []
used = np.zeros((H, W), bool); used[:6] = True; used[-6:] = True; used[:, :6] = True; used[:, -6:] = True   # no marker within 6 tiles of the map edge
def snap_land(c, x, y):
    m = K == c
    if 0 <= y < H and 0 <= x < W and m[y, x] and not used[y, x]: return x, y
    if not m.any(): print('NO TILES', col2reg.get(c), x, y); K[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = c; m = K == c
    inner = m & ~used & (ndimage.binary_erosion(m) if m.sum() > 9 else m)
    if not inner.any(): inner = m & ~used
    pts = np.argwhere(inner); d = (pts[:, 0] - y) ** 2 + (pts[:, 1] - x) ** 2; yy, xx = pts[d.argmin()]; return int(xx), int(yy)
seaarr = K == SEAK
def snap_port(c, x, y):
    m = K == c; cand = seaarr & ndimage.binary_dilation(m, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & ~used
    pts = np.argwhere(cand)
    if not len(pts): return None
    d = (pts[:, 0] - y) ** 2 + (pts[:, 1] - x) ** 2; yy, xx = pts[d.argmin()]; return int(xx), int(yy)
for c, (x, y) in sorted(city.items(), key=lambda t: t[1]):
    if c in removed:
        nx, ny = snap_land(c, cells[c][0], cells[c][1])
    else:
        nx, ny = WP.tile(x, y); nx, ny = snap_land(c, nx, ny)
        tx, ty = WP.tile(x, y)
        if (nx, ny) != (tx, ty): moved.append([col2reg.get(c), [tx, ty], [nx, ny]])
    out_city[c] = (nx, ny); used[max(0, ny - 1):ny + 2, max(0, nx - 1):nx + 2] = True
for c, (x, y) in ports.items():
    if c not in out_city: continue
    if c in removed:
        p = snap_port(c, cells[c][0], cells[c][1])
        if p is None: continue
        px, py = p
    else:
        p = snap_port(c, *WP.tile(x, y))
        if p is None: print('NO PORT SPOT', col2reg.get(c)); continue
        px, py = p
    out_port[c] = (px, py); used[py, px] = True
for c, (x, y) in out_city.items(): K[y, x] = 0
for c, (x, y) in out_port.items(): K[y, x] = 0xffffff
wr(O + B + 'map_regions.tga', hdr, unkey(K), tail)
# parked seats: a small passable patch inside the impassable ground
hg_, GA, gt_ = rd(O + B + 'map_ground_types.tga')
for c in removed:
    if c in out_city:
        x, y = out_city[c]; sub = GA[2 * y - 3:2 * y + 6, 2 * x - 3:2 * x + 6]; sub[(sub == (0x40, 0x40, 0x40)).all(-1) | (sub == (0x80, 0x80, 0xc4)).all(-1) | (sub == (0x41, 0x41, 0x62)).all(-1) | (sub == (0x00, 0x40, 0x00)).all(-1)] = (0x00, 0x7c, 0x65)
wr(O + B + 'map_ground_types.tga', hg_, GA, gt_)
json.dump(dict(removed=sorted(col2reg.get(c, str(c)) for c in removed), placeholder_cells={col2reg.get(c, str(c)): v for c, v in cells.items()},
               settlements=len(out_city), ports=len(out_port), port_pos={str(c): v for c, v in out_port.items()}, city_pos={str(c): v for c, v in out_city.items()}, ports_old=len(ports), snapped=moved), open(REP, 'w'), indent=1)
print('settlements', len(out_city), 'ports', len(out_port), 'of', len(ports), 'snapped', len(moved), 'new-land regions', len(cells))
