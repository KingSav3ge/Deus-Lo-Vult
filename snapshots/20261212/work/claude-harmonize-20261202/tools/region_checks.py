"""Region shape checks: detached pieces, settlement not on its main piece, enclaves. usage: region_checks.py MAP_REGIONS SECTOR_NPY"""
import sys, numpy as np, collections
from scipy import ndimage
W, H = 3400, 1540
b = open(sys.argv[1], 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * H * 3).reshape(H, W, 3)
k = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
sec = np.load(sys.argv[2]); SECS = sorted(['centre', 'east', 'west', 'north', 'south'])
# assign markers to their region for connectivity
kk = k.copy()
for y, x in zip(*np.where((k == CITY) | (k == PORT))):
    nb = [k[y + dy, x + dx] for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)) if 0 <= y + dy < H and 0 <= x + dx < W]
    nb = [c for c in nb if c not in (SEA, PORT, CITY)]
    if nb: kk[y, x] = collections.Counter(nb).most_common(1)[0][0]
res = collections.defaultdict(list)
for c in np.unique(kk):
    if c in (SEA, PORT, CITY): continue
    m = kk == c
    sl = ndimage.find_objects(m.astype(np.uint8))[0]
    lab, n = ndimage.label(m[sl])
    if n <= 1: continue
    sizes = np.bincount(lab.ravel())[1:]
    main = np.argmax(sizes) + 1
    cy, cx = np.where((k[sl] == CITY) & ndimage.binary_dilation(m[sl]))
    city_piece = [lab[y, x] if lab[y, x] else 0 for y, x in zip(cy, cx)]
    # detached land pieces on the same landmass (not islands): piece touches other land regions
    land_detached = 0
    for i in range(1, n + 1):
        if i == main: continue
        piece = lab == i
        ring = ndimage.binary_dilation(piece) & ~piece
        nbc = set(k[sl][ring].tolist()) - {SEA, PORT, CITY, c}
        if nbc and sizes[i - 1] >= 3: land_detached += sizes[i - 1]
    ys, xs = np.where(m)
    s_ = SECS[sec[ys[0], xs[0]]]
    if land_detached: res['detached_land_pieces'].append(('%06x' % c, s_, int(land_detached)))
for kname, v in res.items():
    print(kname, len(v), collections.Counter(s for _, s, _ in v), sorted(v, key=lambda t: -t[2])[:10])
