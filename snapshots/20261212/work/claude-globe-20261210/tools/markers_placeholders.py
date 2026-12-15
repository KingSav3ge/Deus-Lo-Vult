"""After reproject_layers.py: drop the regions lost to the 110W cut from the main map, park them as placeholder cells in the
free eastern strip (one coastal band, two rows of cells, each with a port), and re-place every settlement and port marker.
usage: markers_placeholders.py DATA OUT REPORT.json   (OUT = stage data dir holding the re-projected rasters)"""
import sys, os, re, json, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__)); import warp as WP
D, O, REP = sys.argv[1:4]
B = '/world/maps/base/'; W, H, NW, NH = 3400, 1540, 6801, 3081; SEAK = 0x298ce9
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
    c = [K[y + dy, x + dx] for dy, dx in K4 if 0 <= y + dy < H and 0 <= x + dx < W]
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
# ---- placeholder band in the free east strip
x0 = int(WP.XMAX) + 40; cw, chh = 24, 30; rows_y = (760, 760 + chh)
rl = sorted(removed, key=lambda c: col2reg.get(c, ''))
ncol = (len(rl) + 1) // 2; assert x0 + ncol * cw < W - 20, 'placeholder band too wide'
cells = {}
for i, c in enumerate(rl):
    r_, q = divmod(i, ncol); xa = x0 + q * cw; ya = rows_y[r_]
    K[ya:ya + chh, xa:xa + cw] = c; cells[c] = (xa, ya, r_)
# ---- markers
out_city, out_port, moved = {}, {}, []
used = np.zeros((H, W), bool)
def snap_land(c, x, y):
    m = K == c
    if m[y, x] and not used[y, x]: return x, y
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
        xa, ya, r_ = cells[c]; nx, ny = xa + cw // 2, ya + chh // 2
    else:
        nx, ny = WP.tile(x, y); nx, ny = snap_land(c, nx, ny)
        tx, ty = WP.tile(x, y)
        if (nx, ny) != (tx, ty): moved.append([col2reg.get(c), [tx, ty], [nx, ny]])
    out_city[c] = (nx, ny); used[max(0, ny - 1):ny + 2, max(0, nx - 1):nx + 2] = True
for c, (x, y) in ports.items():
    if c not in out_city: continue
    if c in removed:
        xa, ya, r_ = cells[c]; px = xa + cw // 2; py = ya - 1 if r_ == 0 else ya + chh
    else:
        p = snap_port(c, *WP.tile(x, y))
        if p is None: print('NO PORT SPOT', col2reg.get(c)); continue
        px, py = p
    out_port[c] = (px, py); used[py, px] = True
for c, (x, y) in out_city.items(): K[y, x] = 0
for c, (x, y) in out_port.items(): K[y, x] = 0xffffff
wr(O + B + 'map_regions.tga', hdr, unkey(K), tail)
# ---- placeholder land in the vertex layers: low grassland, temperate, gentle height
Kold_paris = None
px_, py_ = 2390, 1013   # an old inland temperate tile (northern France)
for nm in ('map_ground_types.tga', 'map_climates.tga', 'map_heights.tga', 'map_fog.tga'):
    h0, src, _ = rd(D + B + nm); hdr2, dst, t2 = rd(O + B + nm)
    v = src[2 * py_ + 1, 2 * px_ + 1].copy()
    for c, (xa, ya, r_) in cells.items(): dst[2 * ya + 1:2 * (ya + chh) , 2 * xa + 1:2 * (xa + cw)] = v
    wr(O + B + nm, hdr2, dst, t2)
hb = open(O + B + 'map_heights.hgt', 'rb').read(); hh = np.frombuffer(hb, '<f4', offset=8).reshape(NH, NW).copy()
hsrc = np.frombuffer(open(D + B + 'map_heights.hgt', 'rb').read(), '<f4', offset=8).reshape(NH, NW)
hv = float(hsrc[2 * py_ + 1, 2 * px_ + 1])
for c, (xa, ya, r_) in cells.items(): hh[2 * ya + 1:2 * (ya + chh), 2 * xa + 1:2 * (xa + cw)] = hv
open(O + B + 'map_heights.hgt', 'wb').write(hb[:8] + hh.astype('<f4').tobytes())
json.dump(dict(removed=sorted(col2reg.get(c, str(c)) for c in removed), placeholder_cells={col2reg.get(c, str(c)): v for c, v in cells.items()},
               settlements=len(out_city), ports=len(out_port), port_pos={str(c): v for c, v in out_port.items()}, city_pos={str(c): v for c, v in out_city.items()}, ports_old=len(ports), snapped=moved), open(REP, 'w'), indent=1)
print('settlements', len(out_city), 'ports', len(out_port), 'of', len(ports), 'snapped', len(moved), 'placeholder height', hv)
