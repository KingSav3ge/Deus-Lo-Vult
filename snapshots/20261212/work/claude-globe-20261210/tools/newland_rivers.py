"""Rivers for the land the live map never had, from the staged heightmap: priority-flood from all water, drainage area per tile
(dry climates count for little), streams kept where the drainage is large. Same drawing rules as the live network:
blue 0000ff, white source (one neighbour), cyan ford (two neighbours, never next to a ford), each river ends 4-adjacent to
sea or joins a river, no 2x2 blocks, nothing on or beside a settlement or port marker.
usage: newland_rivers.py OUT [AREA]"""
import sys, heapq, numpy as np
from scipy import ndimage
O = sys.argv[1]; AREA = float(sys.argv[2]) if len(sys.argv) > 2 else 1500.0; B = '/world/maps/base/'; W, H = 3400, 1750; SEAK = 0x298ce9
def rd(p, w, h):
    b = open(p, 'rb').read(); o = 18 + b[0]; return b[:o], np.frombuffer(b, np.uint8, offset=o, count=w * h * 3).reshape(h, w, 3).copy(), b[o + w * h * 3:]
key = lambda a: (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K = key(rd(O + B + 'map_regions.tga', W, H)[1]); hdr, fa, tail = rd(O + B + 'map_features.tga', W, H); F = key(fa)
ctr = lambda a: a[1::2, 1::2][:H, :W]
hg = ctr(np.fromfile(O + B + 'map_heights.hgt', '<f4', offset=8).reshape(2 * H + 1, 2 * W + 1)).astype(np.float64)
cl = ctr(key(rd(O + B + 'map_climates.tga', 2 * W + 1, 2 * H + 1)[1])); gd = ctr(key(rd(O + B + 'map_ground_types.tga', 2 * W + 1, 2 * H + 1)[1]))
import json
T = np.load(O + '/TILES.npz'); new = ~T['live'] & (T['blk'] > 0); new[:, json.load(open(O + '/WC.json'))['WC'] - 3:] = False
sea = K == SEAK; mark = (K == 0) | (K == 0xffffff); riv = np.isin(F, [0xff, 0xffff, 0xffffff])
near_mark = ndimage.binary_dilation(mark, np.ones((3, 3), bool))
box = new.copy(); ys, xs = np.nonzero(new); y0, y1, x0, x1 = max(0, ys.min() - 40), min(H, ys.max() + 41), max(0, xs.min() - 40), min(W, xs.max() + 41)
sl = (slice(y0, y1), slice(x0, x1)); h = hg[sl]; water = (sea | riv)[sl]; block = (near_mark & ~water[...] if False else near_mark[sl]) | (F[sl] == 0xff00); nw = new[sl]
hh, ww = h.shape; rain = np.where(np.isin(cl[sl], [0x662d91, 0x92278f]), 0.04, np.where(cl[sl] == 0x0072bc, 0.45, 1.0))
par = np.full((hh, ww), -1, np.int64); done = water.copy(); pq = []; order = []
rng = np.random.default_rng(3); jit = rng.random((hh, ww)) * 0.5
for y, x in np.argwhere(water & ndimage.binary_dilation(~water, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))): heapq.heappush(pq, (-1e9, int(y), int(x)))
while pq:
    lv, y, x = heapq.heappop(pq)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yy, xx = y + dy, x + dx
        if 0 <= yy < hh and 0 <= xx < ww and not done[yy, xx] and not block[yy, xx]:
            done[yy, xx] = True; par[yy, xx] = y * ww + x; order.append(yy * ww + xx); heapq.heappush(pq, (max(lv, h[yy, xx] + jit[yy, xx]), yy, xx))
area = rain.copy().ravel(); pr = par.ravel(); wf = np.ascontiguousarray(water).ravel()
for i in reversed(order): 
    p = pr[i]
    if not wf[p]: area[p] += area[i]
area = area.reshape(hh, ww); stream = (area >= AREA) & nw & ~water & (par >= 0)
# heads = stream tiles with no stream tile flowing into them; longest first
child = np.zeros(hh * ww, bool); si = np.nonzero(stream.ravel())[0]; child[pr[si]] = True
heads = [i for i in si if not child[i]]
def walk(i):
    p = []
    while not wf[i] and i >= 0: p.append(i); i = pr[i]
    return p, i
heads.sort(key=lambda i: -len(walk(i)[0]))
acc = np.zeros((hh, ww), bool); wat = water.copy(); N8 = [(dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0)]; kept = 0
def touches(y, x, allow):
    for dy, dx in N8:
        yy, xx = y + dy, x + dx
        if 0 <= yy < hh and 0 <= xx < ww and (acc[yy, xx] or (water[yy, xx] and not sea[sl][yy, xx])) and (yy, xx) not in allow: return True
    return False
for hd in heads:
    path = []; i = hd
    while i >= 0 and not wf[i] and not acc.reshape(-1)[i]: path.append(i); i = pr[i]
    if len(path) < 14 or i < 0: continue
    end = divmod(int(i), ww); pts = [divmod(int(q), ww) for q in path]; ok = True; S = set(pts)
    for n, (y, x) in enumerate(pts):
        allow = S | ({(end[0] + a, end[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} if n >= len(pts) - 2 else set())
        if touches(y, x, allow): ok = False; break
        if n < len(pts) - 1 and any(0 <= y + dy < hh and 0 <= x + dx < ww and sea[sl][y + dy, x + dx] for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))): ok = False; break   # hugging the coast
    if not ok: continue
    # a path never forms a 2x2 block with itself unless it doubles back; check
    for (y, x) in pts:
        for oy in (0, -1):
            for ox in (0, -1):
                if all(((y + oy + a, x + ox + b) in S) or (0 <= y + oy + a < hh and 0 <= x + ox + b < ww and acc[y + oy + a, x + ox + b]) for a in (0, 1) for b in (0, 1)): ok = False
    if not ok: continue
    for (y, x) in pts: acc[y, x] = True
    kept += 1
# write: blue, white sources, cyan fords
A = np.zeros((hh, ww), np.int64); A[acc] = 0xff; allr = acc | (water & ~sea[sl])
nb = sum(np.roll(np.roll(np.pad(allr, 1), dy, 0), dx, 1)[1:-1, 1:-1] for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)))
seaadj = ndimage.binary_dilation(sea[sl], np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]))
A[acc & (nb == 1) & ~seaadj] = 0xffffff
ford = np.zeros((hh, ww), bool); cnt = 0
for hd in heads:
    i = hd; n = 0
    while i >= 0 and acc.reshape(-1)[i]:
        y, x = divmod(int(i), ww); n += 1
        if n >= 9 and nb[y, x] == 2 and A[y, x] == 0xff and not ford[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any() and not (F[sl][max(0, y - 1):y + 2, max(0, x - 1):x + 2] == 0xffff).any():
            ford[y, x] = True; A[y, x] = 0xffff; n = 0; cnt += 1
        i = pr[i]
Fs = F[sl]; Fs[acc] = A[acc]; F[sl] = Fs
rv = np.isin(F, [0xff, 0xffff, 0xffffff]); pp = np.pad(rv, 1); n4 = pp[2:, 1:-1].astype(int) + pp[:-2, 1:-1] + pp[1:-1, 2:] + pp[1:-1, :-2]; F[(F == 0xffffff) & (n4 != 1)] = 0xff   # a source that ended up with two neighbours is plain river
out = np.stack([F & 255, (F >> 8) & 255, (F >> 16) & 255], -1).astype(np.uint8); open(O + B + 'map_features.tga', 'wb').write(hdr + out.tobytes() + tail)
print('new-land rivers', kept, 'tiles', int(acc.sum()), 'fords', cnt, 'sources', int((A == 0xffffff).sum()))
