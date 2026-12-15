"""Rivers from the map's own heightmap (which follows real elevation), so they sit in the map's valleys.
Priority-flood from every water tile (sea and river channels) over land with 4-neighbour steps: the flood parent is each tile's
downstream neighbour, so every flow path is 4-connected and ends at water. Drainage area = tiles upstream.
A stream is kept where drainage >= AREA and it is new: its head is more than 5 tiles from any map river or water, it is confirmed
by an EU5 river within 12 tiles along >= 60% of its length (rejects dry desert valleys), and it is not in sandy/rocky desert.
Each stream runs from its head down the flow path until the tile before it would touch an existing river (junction) or reaches
land next to water (mouth). Same conventions and exclusions as add_rivers.py.
usage: flow_rivers.py DATA STRAT FEATURES_IN FEATURES_OUT REPORT_CSV [AREA]"""
import sys, re, csv, heapq, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
D, ST, FIN, OUT, REP = sys.argv[1:6]; AREA = int(sys.argv[6]) if len(sys.argv) > 6 else 1500
B = D + '/world/maps/base/'; W, H = 3400, 1540
def raw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; o = 18 + b[0]
    return b, o, np.frombuffer(b, np.uint8, offset=o, count=w * h * 3).reshape(h, w, 3).copy()
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
k = key(raw(B + 'map_regions.tga')[2]); fb, fo, fa = raw(FIN); ft = key(fa)
gd = key(raw(B + 'map_ground_types.tga')[2])[1::2, 1::2][:H, :W]
cl = key(raw(B + 'map_climates.tga')[2])[1::2, 1::2][:H, :W]
hm = np.fromfile(B + 'map_heights.hgt', '<f4', offset=8).reshape(3081, 6801)[1::2, 1::2][:H, :W].astype(float)
eu = np.load('C:/Users/ian_c/Documents/DLVA/work/claude-harmonize-20261202/reference/eu5_rivers_on_dlva.npz')['cls']
sea = k == 0x298ce9; land = ~sea & (k != 0xffffff)
K4 = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
adj4 = lambda m: ndimage.convolve(m.astype(np.int8), K4, mode='constant') > 0
cnt4 = lambda m: ndimage.convolve(m.astype(np.int8), K4, mode='constant')
net0 = np.isin(ft, [0xff, 0xffff, 0xffffff])
# ---- priority flood
par = -np.ones(H * W, np.int64); seen = ~land.copy(); order = []
pq = []
sy, sx = np.nonzero(land & adj4(sea))
for y, x in zip(sy, sx): heapq.heappush(pq, (hm[y, x], int(y), int(x), -1)); seen[y, x] = True
hf = hm.copy()
while pq:
    h_, y, x, p = heapq.heappop(pq); i = y * W + x; par[i] = p; order.append(i)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yy, xx = y + dy, x + dx
        if 0 <= yy < H and 0 <= xx < W and not seen[yy, xx]:
            seen[yy, xx] = True; hf[yy, xx] = max(hm[yy, xx], h_ + 0.01); heapq.heappush(pq, (hf[yy, xx], yy, xx, i))
order = np.array(order, np.int64)
acc = np.ones(H * W, np.int64)
for i in order[::-1]:
    p = par[i]
    if p >= 0: acc[p] += acc[i]
acc2 = acc.reshape(H, W); acc2[~land] = 0
np.save('C:/Users/ian_c/Documents/DLVA/work/claude-harmonize-20261202/reference/flow_acc.npy', acc2.astype(np.int32))
print('existing river tiles: drainage percentiles 10/30/50 =', [int(np.percentile(acc2[net0], q)) for q in (10, 30, 50)])
# ---- streams
st = open(ST, encoding='latin-1').read(); obj = np.zeros((H, W), bool)
for pat in (r'(?m)^resource\s+\w+,\s*(\d+),\s*(\d+)', r'(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)', r'(?m)^character\b[^\n]*?x\s+(\d+),\s*y\s+(\d+)'):
    for m in re.finditer(pat, st): obj[int(m.group(2)), int(m.group(1))] = True
mark = k == 0
DESERT = {(102 << 16) | (45 << 8) | 145, (146 << 16) | (39 << 8) | 143}
bad = mark | adj4(mark) | (gd == 0x404040) | obj
de = ndimage.distance_transform_edt(eu < 4)
E = [r for r in csv.DictReader(open('C:/Users/ian_c/Documents/DLVA/work/eu5-reference/eu5_locations_on_dlva_map.csv', encoding='utf-8')) if r['in_dlva_frame'] == 'yes']
T = cKDTree(np.array([[float(r['dlva_x']), float(r['dlva_y'])] for r in E]))
big = (acc2 >= AREA) & land
# heads: big tiles none of whose upstream neighbours is big
up_big = np.zeros(H * W, bool)
bi = np.flatnonzero(big.ravel()); pb = par[bi]; up_big[pb[pb >= 0]] = True
heads = [i for i in bi if not up_big[i]]
heads.sort(key=lambda i: -acc[i])            # unimportant; paths are traced to their own end
rows = []; added = np.zeros((H, W), bool); fords = 0
dold = ndimage.distance_transform_edt(~(net0 | sea))
# process by drainage at the END of each path, biggest first, so main stems go before their tributaries
paths = []
for hd in heads:
    p = [hd]
    while par[p[-1]] >= 0: p.append(par[p[-1]])
    paths.append(p)
paths.sort(key=lambda p: -acc[p[-1]])
def detour(ys, xs, allnet):
    """Replace runs of bad tiles with a least-cost detour (downhill-ish) around them; None if impossible."""
    ys, xs = list(ys), list(xs); out_y, out_x = [], []; i = 0; n = len(ys)
    if bad[ys[0], xs[0]] or bad[ys[-1], xs[-1]]: return None
    while i < n:
        if not bad[ys[i], xs[i]]: out_y.append(ys[i]); out_x.append(xs[i]); i += 1; continue
        j = i
        while j < n and bad[ys[j], xs[j]]: j += 1
        a = (out_y[-1], out_x[-1]); b = (ys[j], xs[j])
        y0, y1 = max(1, min(a[0], b[0]) - 12), min(H - 1, max(a[0], b[0]) + 13); x0, x1 = max(1, min(a[1], b[1]) - 12), min(W - 1, max(a[1], b[1]) + 13)
        fb_ = bad[y0:y1, x0:x1] | allnet[y0:y1, x0:x1] | adj4(allnet)[y0:y1, x0:x1]
        cost = 1 + np.clip((hm[y0:y1, x0:x1] - hm[b]) / 50., 0, 5); cost[fb_] = np.inf
        sa, sb = (a[0] - y0, a[1] - x0), (b[0] - y0, b[1] - x0)
        dist = {sa: 0.}; prev = {}; pq = [(0., sa)]; found = False
        while pq:
            d, q = heapq.heappop(pq)
            if q == sb: found = True; break
            if d > dist.get(q, 1e18) or d > 60: continue
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                r = (q[0] + dy, q[1] + dx)
                if 0 <= r[0] < y1 - y0 and 0 <= r[1] < x1 - x0 and np.isfinite(cost[r]) and d + cost[r] < dist.get(r, 1e18):
                    dist[r] = d + cost[r]; prev[r] = q; heapq.heappush(pq, (dist[r], r))
        if not found: return None
        seg = [sb]
        while seg[-1] != sa: seg.append(prev[seg[-1]])
        for q in seg[::-1][1:-1]: out_y.append(q[0] + y0); out_x.append(q[1] + x0)
        i = j
    # keep it a simple path: no tile repeated, every tile with at most 2 path neighbours
    pts = list(zip(out_y, out_x))
    if len(set(pts)) != len(pts): return None
    S_ = set(pts)
    for q in pts:
        if sum((q[0] + dy, q[1] + dx) in S_ for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))) > 2: return None
    return np.array(out_y), np.array(out_x)
for p in paths:
    allnet = net0 | added
    ys = np.array([i // W for i in p]); xs = np.array([i % W for i in p])
    # cut where the path reaches existing water/rivers
    touch = adj4(allnet)[ys, xs] | allnet[ys, xs]
    cut = int(np.argmax(touch)) if touch.any() else len(p)
    # path ends at tile `cut` (adjacent to a river) if it's a legal junction, else mouth at land next to sea
    seg = list(range(0, min(cut + 1, len(p))))
    ys, xs = ys[seg], xs[seg]
    if len(seg) < 12: continue
    hd_y, hd_x = ys[0], xs[0]
    rec = dict(near=E[T.query([hd_x, hd_y])[1]]['location'], head=f'{hd_x},{hd_y}', tiles=len(seg), drainage=int(acc[p[min(cut, len(p) - 1)]]))
    if ndimage.distance_transform_edt(~(allnet | sea))[hd_y, hd_x] <= 5 if False else False: pass
    dwat = ndimage.distance_transform_edt(~(net0 | sea)[max(0, hd_y - 8):hd_y + 9, max(0, hd_x - 8):hd_x + 9])
    if dwat.min() == 0 and (np.argwhere(dwat == 0) - [min(8, hd_y), min(8, hd_x)]).__abs__().max(1).min() <= 5:
        rec['result'] = 'skipped: head next to an existing river'; rows.append(rec); continue
    near_old = float((dold[ys, xs] <= 5).mean())
    if near_old > 0.4: rec['result'] = 'skipped: same as an existing river (%.2f)' % near_old; rows.append(rec); continue
    conf = float((de[ys, xs] <= 12).mean())
    if conf < 0.6: rec['result'] = 'skipped: no EU5 river nearby (%.2f)' % conf; rows.append(rec); continue
    if np.isin(cl[ys, xs], list(DESERT)).mean() > 0.3: rec['result'] = 'skipped: desert'; rows.append(rec); continue
    if bad[ys, xs].any():
        r_ = detour(ys, xs, allnet)
        if r_ is None: rec['result'] = 'skipped: crosses a settlement, object or impassable tile'; rows.append(rec); continue
        ys, xs = r_; rec['tiles'] = len(ys)
    P = np.zeros((H, W), bool); P[ys, xs] = True
    end = (ys[-1], xs[-1]); last_ok = True
    if touch.any():
        # junction tile must touch exactly one network tile, a blue one, and not a source/ford neighbourhood
        n_ = cnt4(allnet)[end]; nb = [(end[0] + dy, end[1] + dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        touching = [q for q in nb if allnet[q]]
        if allnet[end] or n_ != 1 or ft[touching[0]] == 0xffffff:
            rec['result'] = 'skipped: no clean junction'; rows.append(rec); continue
        mouth = 'joins river'
    else:
        if not adj4(sea)[end]: rec['result'] = 'skipped: no mouth'; rows.append(rec); continue
        mouth = 'sea'
    inner = P.copy(); inner[end] = False
    if (adj4(allnet) & inner).any(): rec['result'] = 'skipped: touches another river'; rows.append(rec); continue
    if (P[:-1, :-1] & P[1:, :-1] & P[:-1, 1:] & P[1:, 1:]).any(): rec['result'] = 'skipped: 2x2'; rows.append(rec); continue
    for j, (y, x) in enumerate(zip(ys, xs)):
        c = (255, 0, 0)
        if j == 0: c = (255, 255, 255)
        elif 3 <= j <= len(ys) - 4 and j % 10 == 5: c = (255, 255, 0); fords += 1
        fa[y, x] = c; added[y, x] = True
    if mouth == 'joins river' and ft[touching[0]] == 0xffff: fa[touching[0]] = (255, 0, 0)
    ft = key(fa)
    rec.update(result='added', mouth=mouth); rows.append(rec)
open(OUT, 'wb').write(fb[:fo] + fa.tobytes() + fb[fo + fa.size:])
with open(REP, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['near', 'head', 'tiles', 'drainage', 'result', 'mouth']); w.writeheader(); w.writerows(rows)
from collections import Counter
print('streams', len(rows), 'added', sum(r['result'] == 'added' for r in rows), 'tiles', int(added.sum()), 'fords', fords)
print(Counter(r['result'].split(' (')[0] for r in rows))
