"""Open sea straits that the engine treats as blocked: a sea tile is navigable only when all 4 corner nodes of the
heights grid are below 0 (centre-node checks miss this). Finds sea bodies that the region map joins but the strict
corner rule splits, connects each to the next larger body along the cheapest sea path, and deepens those tiles
(all 9 nodes <= DEPTH, water ground on lowered nodes, heights tga water pixel).
usage: open_straits.py DATA [--apply] [--min 150] [--extra x,y;x,y]  (DATA has world/maps/base; writes DATA/STRAITS.json when --apply)"""
import sys, json, heapq, numpy as np
from scipy import ndimage
D = sys.argv[1]; APPLY = '--apply' in sys.argv
MIN = int(sys.argv[sys.argv.index('--min') + 1]) if '--min' in sys.argv else 150
DEPTH = -40.0; SHALLOW = (0, 0, 196)   # BGR of 0xc40000
B = D + '/world/maps/base/'
def rdraw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; off = 18 + b[0]
    return b, off, np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3).copy()
_, _, ra = rdraw(B + 'map_regions.tga')
k = (ra[..., 2].astype(np.int32) << 16) | (ra[..., 1].astype(np.int32) << 8) | ra[..., 0]
hb = open(B + 'map_heights.hgt', 'rb').read(); hg = np.frombuffer(hb, '<f4', offset=8, count=6801 * 3081).reshape(3081, 6801).copy()
H, W = k.shape
def strict_of(hg):
    c = hg[0::2, 0::2]; allw = (c[:-1, :-1] < 0) & (c[1:, :-1] < 0) & (c[:-1, 1:] < 0) & (c[1:, 1:] < 0)
    return (k == 0x298ce9) & allw[:H, :W]
sea = k == 0x298ce9
L1, _ = ndimage.label(sea)
def bodies(strict):
    L2, n2 = ndimage.label(strict); s2 = np.bincount(L2.ravel())
    out = []
    for comp in np.unique(L1[sea]):
        m = L1 == comp
        sub = [i for i in np.unique(L2[m]) if i and s2[i] >= MIN]
        if len(sub) > 1: out.append(sorted(sub, key=lambda i: -s2[i]))
    return L2, s2, out
strict = strict_of(hg); L2, s2, groups = bodies(strict)
paths = []
for g in groups:
    joined = {g[0]}
    for i in g[1:]:
        # 0-1 Dijkstra from body i through region sea; cost 1 per non-strict tile; stop at any joined body
        src = np.argwhere(L2 == i); dist = {}; prev = {}; pq = []
        for y, x in src: dist[(y, x)] = 0; heapq.heappush(pq, (0, y, x))
        goal = None
        while pq:
            d, y, x = heapq.heappop(pq)
            if d > dist[(y, x)]: continue
            if L2[y, x] in joined: goal = (y, x); break
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < H and 0 <= nx < W and sea[ny, nx]:
                    nd = d + (0 if strict[ny, nx] else 1)
                    if nd < dist.get((ny, nx), 1e9): dist[(ny, nx)] = nd; prev[(ny, nx)] = (y, x); heapq.heappush(pq, (nd, ny, nx))
        t = goal; tiles = []
        while t in prev:
            if not strict[t]: tiles.append(t)
            t = prev[t]
        cy, cx = ndimage.center_of_mass(L2 == i)
        paths.append({'body': int(s2[i]), 'centre': [int(cx), int(cy)], 'into': int(s2[L2[goal]]), 'tiles': [[int(x), int(y)] for y, x in tiles]})
        joined.add(i)
# --extra x,y;x,y : extra sea tiles to deepen (e.g. a harbour's approach)
if '--extra' in sys.argv:
    ex = [tuple(map(int, t.split(','))) for t in sys.argv[sys.argv.index('--extra') + 1].split(';')]
    for x, y in ex: assert sea[y, x], ('not sea', x, y)
    paths.append({'extra': True, 'tiles': [[x, y] for x, y in ex]})
for p in paths: print(p)
if APPLY:
    gb, go, ga = rdraw(B + 'map_ground_types.tga'); tb, to, ta = rdraw(B + 'map_heights.tga')
    nodes = 0
    for p in paths:
        for x, y in p['tiles']:
            sl = (slice(2 * y, 2 * y + 3), slice(2 * x, 2 * x + 3))
            low = hg[sl] > DEPTH
            nodes += int(low.sum())
            was_land = hg[sl] >= 0
            hg[sl][low] = DEPTH
            ga[sl][was_land] = SHALLOW
            ta[sl][low] = (252, 0, 0)
    open(B + 'map_heights.hgt', 'wb').write(hb[:8] + hg.astype('<f4').tobytes() + hb[8 + hg.size * 4:])
    open(B + 'map_ground_types.tga', 'wb').write(gb[:go] + ga.tobytes() + gb[go + ga.size:])
    open(B + 'map_heights.tga', 'wb').write(tb[:to] + ta.tobytes() + tb[to + ta.size:])
    _, _, left = bodies(strict_of(hg))
    json.dump({'paths': paths, 'nodes_lowered': nodes, 'split_groups_left': len(left)}, open(D + '/STRAITS.json', 'w'), indent=1)
    print('nodes lowered', nodes, 'split groups left', len(left))
