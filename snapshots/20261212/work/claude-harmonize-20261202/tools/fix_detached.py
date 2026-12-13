"""Give small detached land pieces (<= MAX tiles, no marker, not islands) to the neighbouring region they share the
longest border with, when that region has the same owner. usage: fix_detached.py STAGE_DATA INVENTORY.json [MAX]"""
import sys, re, json, collections, numpy as np
from scipy import ndimage
O, INV = sys.argv[1], sys.argv[2]; MAX = int(sys.argv[3]) if len(sys.argv) > 3 else 200
W, H = 3400, 1540
p = O + '/world/maps/base/map_regions.tga'
b = bytearray(open(p, 'rb').read()); off = 18 + b[0]
a = np.frombuffer(bytes(b), np.uint8, offset=off, count=W * H * 3).reshape(H, W, 3).copy()
k = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
inv = {e['region']: e for e in json.load(open(INV))['entries']}
col = {((e['rgb'][0] << 16) | (e['rgb'][1] << 8) | e['rgb'][2]): r for r, e in inv.items()}
st = open(O + '/world/maps/campaign/imperial_campaign/descr_strat.txt', encoding='latin-1').read()
own = {}; fac = None
for m in re.finditer(r'^faction\s+(\w+)|^settlement\b[^{]*\{(.*?)^\}', st, re.M | re.S):
    if m.group(1): fac = m.group(1); continue
    rg = re.search(r'^\s*region\s+(\S+)', m.group(2), re.M)
    if rg: own[rg.group(1)] = fac
moved = []
for c in list(np.unique(k)):
    if c in (SEA, PORT, CITY) or col.get(c) not in own: continue
    m = k == c
    lab, n = ndimage.label(m)
    if n <= 1: continue
    sizes = np.bincount(lab.ravel())[1:]; main = np.argmax(sizes) + 1
    mk = ndimage.binary_dilation((k == CITY) | (k == PORT))
    for i in range(1, n + 1):
        if i == main or sizes[i - 1] > MAX: continue
        piece = lab == i
        if (piece & mk).any(): continue
        ring = ndimage.binary_dilation(piece) & ~piece
        nb = collections.Counter(k[ring].tolist())
        for q in (SEA, PORT, CITY, c): nb.pop(q, None)
        if not nb: continue                                  # island
        best = None
        for q, n_ in nb.most_common():
            if own.get(col.get(q)) == own[col[c]]: best = q; break
        if best is None: continue
        a[piece] = (best & 255, (best >> 8) & 255, best >> 16); k[piece] = best
        moved.append((col[c], col[best], int(sizes[i - 1])))
b[off:off + W * H * 3] = a.tobytes(); open(p, 'wb').write(bytes(b))
print('pieces reassigned', len(moved), 'tiles', sum(t for *_, t in moved)); print(moved[:15])
