"""Add the major rivers the map lacks, traced from EU5 rivers (reference/eu5_rivers_on_dlva.npz) and routed along the heightmap.
Conventions copied from the live network: blue river 0000ff, white source ffffff (one neighbour), cyan ford 00ffff (two
neighbours, not next to another ford), every other end is a mouth 4-adjacent to sea, no 2x2 blocks, nothing on settlement tiles.
A missing river = EU5 river class >= 5 tiles more than 4 from any map river, components >= MIN tiles whose median distance
to map rivers is > 8 (closer ones are the same river drawn a few tiles off). Route: upstream end -> downstream end (least cost:
stay on the EU5 trace, prefer valleys), then downstream end -> nearest mouth (land 4-adjacent to sea) or junction with an
existing blue river tile. Forbidden: sea, settlement markers and their 4-neighbours, impassable ground, tiles holding a
character / resource / fort / watchtower, and anything 4-adjacent to another river except the junction. Fords every ~10 tiles.
usage: add_rivers.py DATA STRAT FEATURES_OUT REPORT_CSV [MIN]"""
import sys, re, csv, heapq, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
D, ST, OUT, REP = sys.argv[1:5]; MIN = int(sys.argv[5]) if len(sys.argv) > 5 else 20
B = D + '/world/maps/base/'; W, H = 3400, 1540
def raw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; o = 18 + b[0]
    return b, o, np.frombuffer(b, np.uint8, offset=o, count=w * h * 3).reshape(h, w, 3).copy()
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
k = key(raw(B + 'map_regions.tga')[2]); fb, fo, fa = raw(B + 'map_features.tga'); ft = key(fa)
gd = key(raw(B + 'map_ground_types.tga')[2])[1::2, 1::2][:H, :W]
hm = np.fromfile(B + 'map_heights.hgt', '<f4', offset=8).reshape(3081, 6801)[1::2, 1::2][:H, :W].astype(float)
eu = np.load('C:/Users/ian_c/Documents/DLVA/work/claude-harmonize-20261202/reference/eu5_rivers_on_dlva.npz')['cls']
SEA = 0x298ce9; sea = k == SEA; land = ~sea & (k != 0xffffff)
K4 = np.array([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
adj4 = lambda m: ndimage.convolve(m.astype(np.int8), K4, mode='constant') > 0
net = np.isin(ft, [0xff, 0xffff, 0xffffff]); blue = ft == 0xff
st = open(ST, encoding='latin-1').read(); obj = np.zeros((H, W), bool)
for pat in (r'(?m)^resource\s+\w+,\s*(\d+),\s*(\d+)', r'(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)', r'(?m)^character\b[^\n]*?x\s+(\d+),\s*y\s+(\d+)'):
    for m in re.finditer(pat, st): obj[int(m.group(2)), int(m.group(1))] = True
mark = k == 0
base_forbid = ~land | mark | adj4(mark) | (gd == 0x404040) | obj
seaadj = adj4(sea) & land
valley = np.clip((hm - ndimage.minimum_filter(hm, 5)) / 50., 0, 10)
dr = ndimage.distance_transform_edt(~(net | sea))   # sea includes the navigable river channels
miss = (eu >= 5) & land & (dr > 4)
lab, n = ndimage.label(ndimage.binary_dilation(miss, iterations=2) & land, structure=np.ones((3, 3)))
comps = []
for i, sl in enumerate(ndimage.find_objects(lab)):
    mm = (lab[sl] == i + 1) & miss[sl]; sz = int(mm.sum())
    if sz < MIN: continue
    ys, xs = np.nonzero(mm); ys = ys + sl[0].start; xs = xs + sl[1].start
    if np.median(dr[ys, xs]) <= 8: continue
    comps.append((ys, xs))
def far(ys, xs, y, x):
    j = int(np.argmax((ys - y) ** 2 + (xs - x) ** 2)); return ys[j], xs[j]
def dijkstra(cost, starts, goal, limit=1e9):
    h, w = cost.shape; dist = np.full((h, w), np.inf); prev = -np.ones((h, w), np.int64); pq = []
    for (y, x) in starts: dist[y, x] = 0; heapq.heappush(pq, (0., y, x))
    while pq:
        d, y, x = heapq.heappop(pq)
        if d > dist[y, x]: continue
        if goal(y, x):
            path = [(y, x)]
            while prev[path[-1]] >= 0: p = prev[path[-1]]; path.append((p // w, p % w))
            return path[::-1], d
        if d > limit: break
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < h and 0 <= xx < w and np.isfinite(cost[yy, xx]):
                nd = d + cost[yy, xx]
                if nd < dist[yy, xx]: dist[yy, xx] = nd; prev[yy, xx] = y * w + x; heapq.heappush(pq, (nd, yy, xx))
    return None, None
E = [r for r in csv.DictReader(open('C:/Users/ian_c/Documents/DLVA/work/eu5-reference/eu5_locations_on_dlva_map.csv', encoding='utf-8')) if r['in_dlva_frame'] == 'yes']
T = cKDTree(np.array([[float(r['dlva_x']), float(r['dlva_y'])] for r in E]))
def place(y, x): return E[T.query([x, y])[1]]['location']
# iterative: each round routes one remaining trace piece, so branches (main stem + tributaries) are drawn one at a time
rows = []; added = np.zeros((H, W), bool); fords = 0
trace_all = np.zeros((H, W), bool)
for ys, xs in comps: trace_all[ys, xs] = True
big = eu >= 11
done = np.zeros((H, W), bool)
def geod(mask, seeds):
    """8-connected BFS distance inside mask from seeds (bool arrays, window)."""
    d = np.full(mask.shape, -1, np.int32); q = list(zip(*np.nonzero(seeds & mask)))
    for y, x in q: d[y, x] = 0
    h_ = 0
    while h_ < len(q):
        y, x = q[h_]; h_ += 1
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if 0 <= yy < mask.shape[0] and 0 <= xx < mask.shape[1] and mask[yy, xx] and d[yy, xx] < 0:
                    d[yy, xx] = d[y, x] + 1; q.append((yy, xx))
    return d
def near_start(st_, y0, x0, r=15):
    m = np.zeros((H, W), bool); y, x = st_[0] + y0, st_[1] + x0; m[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1] = True; return m
dsea_full = ndimage.distance_transform_edt(~sea)
for it in range(800):
    allnet = net | added
    near_added = ndimage.binary_dilation(added, iterations=3) if added.any() else np.zeros_like(added)
    resid = trace_all & ~done & ~near_added
    lab, n = ndimage.label(ndimage.binary_dilation(resid, iterations=1) & land, structure=np.ones((3, 3)))
    if n == 0: break
    sizes = ndimage.sum(resid, lab, range(1, n + 1))
    drainable = (dsea_full <= 4) | (ndimage.distance_transform_edt(~(net | added)) <= 5)
    hasG = ndimage.maximum(drainable & resid, lab, range(1, n + 1))
    order = [i_ for i_ in sorted(range(n), key=lambda i_: (-int(hasG[i_]), -sizes[i_])) if sizes[i_] >= MIN]
    if not order: break
    li = order[0] + 1
    piece_full = (lab == li) & resid
    ys, xs = np.nonzero(piece_full)
    y0, y1 = max(1, ys.min() - 40), min(H - 1, ys.max() + 41); x0, x1 = max(1, xs.min() - 40), min(W - 1, xs.max() + 41)
    S = np.s_[y0:y1, x0:x1]; trace = piece_full[S]
    dE = ndimage.distance_transform_edt(~trace)
    forbid = base_forbid[S] | allnet[S] | adj4(allnet)[S]
    cost = 1.5 + 2 * np.minimum(dE, 10) + valley[S]; cost[trace & big[S]] -= 0.5; cost[forbid] = np.inf
    bl = (ft == 0xff)[S]; fs = np.isin(ft[S], [0xffff, 0xffffff]); ford_or_src = fs | adj4(fs)
    whA = (ft == 0xffffff)[S]
    junc = adj4(bl | (ft == 0xffff)[S]) & ~(whA | adj4(whA)) & ~(base_forbid[S] | allnet[S]) & (ndimage.convolve(allnet[S].astype(np.int8), K4, mode='constant') == 1)
    whS = (ft == 0xffffff)[S]; fdS = (ft == 0xffff)[S]
    srcj = adj4(whS) & ~adj4(fdS) & ~(base_forbid[S] | allnet[S]) & (ndimage.convolve(allnet[S].astype(np.int8), K4, mode='constant') == 1)
    goal = seaadj[S] & ~forbid | junc | srcj
    # start: the piece end farthest (along the trace) from where it can drain; ties to the higher end
    dnet = ndimage.distance_transform_edt(~allnet[S]); dsea = ndimage.distance_transform_edt(~sea[S])
    G = trace & ((dsea <= 4) | (dnet <= 5))
    if G.any():
        tr2 = ndimage.binary_dilation(trace, iterations=1); gd_ = geod(tr2, G); gd_[~trace] = -1; cand = np.argwhere(gd_ == gd_.max())
        gl = ndimage.label(G, structure=np.ones((3, 3)))[1]
        if gl >= 2 and len(ys) < 80 and gd_.max() < len(ys) * 0.45:
            # both ends drain somewhere: start at the higher end
            glab = ndimage.label(G, structure=np.ones((3, 3)))[0]
            lows = [(hm[y0:y1, x0:x1][glab == g].mean(), g) for g in range(1, glab.max() + 1)]
            gd2 = geod(tr2, glab == min(lows)[1]); gd2[~trace] = -1; st_ = tuple(np.argwhere(gd2 == gd2.max())[0])
        else: st_ = tuple(cand[0])
    else:
        a = far(ys - y0, xs - x0, (ys - y0).mean(), (xs - x0).mean()); b = far(ys - y0, xs - x0, *a)
        st_ = a if hm[a[0] + y0, a[1] + x0] >= hm[b[0] + y0, b[1] + x0] else b
    okm = np.isfinite(cost) & trace & ~goal
    yy, xx = np.nonzero(okm)
    rec = dict(river_near=place(st_[0] + y0, st_[1] + x0), up=f'{st_[1] + x0},{st_[0] + y0}', trace_tiles=len(ys))
    if not len(yy):
        done |= piece_full & near_start(st_, y0, x0); rec['result'] = 'skipped: no legal start'; rows.append(rec); continue
    j_ = int(np.argmin((yy - st_[0]) ** 2 + (xx - st_[1]) ** 2)); u = (yy[j_], xx[j_])
    path, c_ = dijkstra(cost, [u], lambda y, x: goal[y, x])
    if path is None or len(path) < 6:
        done |= piece_full & near_start(st_, y0, x0); rec['result'] = 'skipped: no route to sea or river' if path is None else 'skipped: too short'; rec['end'] = 'goals %d imp %d' % (int(goal.sum()), int((gd[S] == 0x404040).sum())); rows.append(rec); continue
    P = np.zeros_like(trace); [P.__setitem__(q, True) for q in path]
    off = np.array([dE[q] > 3 for q in path])
    runs = np.diff(np.r_[0, off.astype(int), 0]); starts_ = np.nonzero(runs == 1)[0]; ends_ = np.nonzero(runs == -1)[0]
    longest = int((ends_ - starts_).max()) if len(starts_) else 0
    if (seaadj[S][path[-1]] and (off.mean() > 0.3 or longest > 12)) or (not seaadj[S][path[-1]] and (off.mean() > 0.5 or longest > 20)):
        done |= piece_full & near_start(st_, y0, x0); rec['result'] = 'skipped: route leaves the trace'; rec['end'] = '%d,%d off %.2f run %d len %d %s' % (path[-1][1] + x0, path[-1][0] + y0, off.mean(), longest, len(path), 'sea' if seaadj[S][path[-1]] else 'river'); rows.append(rec); continue
    par = np.mean([dr[q[0] + y0, q[1] + x0] <= 6 for q in path])
    if par > 0.7:
        done |= piece_full & near_start(st_, y0, x0); rec['result'] = 'skipped: runs beside an existing river'; rows.append(rec); continue
    touch = adj4(allnet[S]) & P; touch[path[-1]] = False
    if touch.any() or (P[:-1, :-1] & P[1:, :-1] & P[:-1, 1:] & P[1:, 1:]).any():
        done |= piece_full & near_start(st_, y0, x0); rec['result'] = 'skipped: touches another river'; rows.append(rec); continue
    for i, (y, x) in enumerate(path):
        Y, X = y + y0, x + x0; c = (255, 0, 0)
        if i == 0: c = (255, 255, 255)
        elif 3 <= i <= len(path) - 4 and i % 10 == 5: c = (255, 255, 0); fords += 1
        fa[Y, X] = c; added[Y, X] = True
    ey, ex = path[-1]
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if (ft == 0xffff)[ey + dy + y0, ex + dx + x0]: fa[ey + dy + y0, ex + dx + x0] = (255, 0, 0)   # a ford cannot be a confluence
    if srcj[ey, ex]:
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if whS[ey + dy, ex + dx]: fa[ey + dy + y0, ex + dx + x0] = (255, 0, 0)
    ft = key(fa)
    # the piece is done where the path ran along it; leftovers come back next round
    done |= piece_full & ndimage.binary_dilation(added, iterations=3)
    end = path[-1]
    rec.update(result='added', tiles=len(path), mouth='sea' if seaadj[S][end] else ('extends a river upstream' if srcj[end] else 'joins river'), end=f'{end[1] + x0},{end[0] + y0}'); rows.append(rec)
open(OUT, 'wb').write(fb[:fo] + fa.tobytes() + fb[fo + fa.size:])
with open(REP, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['river_near', 'up', 'trace_tiles', 'result', 'tiles', 'mouth', 'end']); w.writeheader(); w.writerows(rows)
ok_ = [r for r in rows if r['result'] == 'added']
print('candidates', len(rows), 'added', len(ok_), 'new river tiles', int(added.sum()), 'fords', fords)
from collections import Counter; print(Counter(r['result'] for r in rows))
