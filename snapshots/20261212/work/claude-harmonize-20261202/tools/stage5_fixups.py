"""Fixups applied after restore_regions.py for stage5: move Segida off the Ebro (if still on a river), keep one port per
restored region, and drop port buildings from restored regions that have no port. usage: stage5_fixups.py LIVE STAGE"""
import sys, re, json
import numpy as np
from scipy import ndimage
L, O = sys.argv[1:3]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
def rdraw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; off = 18 + b[0]
    return b, off, np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3).copy()
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def wr(p, b, off, a): open(p, 'wb').write(b[:off] + a.tobytes() + b[off + a.size:])
R, G, S = O + B + 'map_regions.tga', O + B + 'map_ground_types.tga', O + C + 'descr_strat.txt'
rb, ro, ra = rdraw(R); gb, go, ga = rdraw(G); feat = key(rdraw(L + B + 'map_features.tga')[2])
st = open(S, encoding='latin-1', newline='').read()
k = key(ra); D4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
# Segida: marker 2346,971 on a river -> 2346,970
if k[971, 2346] == 0 and feat[971, 2346] != 0 and k[970, 2346] == k[972, 2346] and feat[970, 2346] == 0:
    ra[971, 2346] = ra[972, 2346]; ra[970, 2346] = 0
    box = ga[2 * 970 - 1:2 * 970 + 4, 2 * 2346 - 1:2 * 2346 + 4]; kb = key(box)
    box[np.isin(kb, [0x808040, 0x624141, 0x004000, 0x008000])] = [0x40, 0xa0, 0x60]
    n = st.count('x 2346, y 971'); st = st.replace('x 2346, y 971', 'x 2346, y 970'); print('Segida moved, chars', n)
k = key(ra)
rep = json.load(open(O + '/RESTORE.json'))
dr = open(O + B + 'descr_regions.txt', encoding='latin-1').read().split('\n'); col = {}
for i, l in enumerate(dr):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?', l)
    if m:
        j = i - 1
        while dr[j].startswith(('\t', ' ')): j -= 1
        col[dr[j].strip()] = (int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))
for x in rep['restored']:
    r = x['region']; c = col[r]
    P = np.argwhere((k == 0xffffff) & ndimage.binary_dilation(k == c, D4))
    cy, cx = np.argwhere((k == 0) & ndimage.binary_dilation(k == c, D4))[0]
    if len(P) > 1:
        P = sorted(P, key=lambda p: np.hypot(p[0] - cy, p[1] - cx))
        for y, xx in P[1:]: ra[y, xx] = [c & 255, (c >> 8) & 255, c >> 16]
        print(r, 'extra ports dropped', len(P) - 1)
    k = key(ra)
    nports = int((ndimage.binary_dilation(k == c, D4) & (k == 0xffffff)).sum())
    m = re.search(r'(?ms)^settlement\b[^{]*\{(?:(?!^\}).)*?^\s*region\s+%s\s*$.*?^\}' % re.escape(r), st)
    if m and nports == 0:
        blk = m.group(0)
        new = re.sub(r'(?m)^[ \t]*building\r?\n[ \t]*\{\r?\n[ \t]*type (port|shipwright|dockyard)[^\r\n]*\r?\n[ \t]*\}\r?\n', '', blk)
        if new != blk: st = st.replace(blk, new); print(r, 'port building removed')
# characters standing on a river tile (not in a settlement) step to the nearest dry land tile of the same region
k = key(ra)
hg = np.fromfile(L + B + 'map_heights.hgt', '<f4', offset=8, count=6801 * 3081).reshape(3081, 6801)[1::2, 1::2][:1540, :3400]
def fixc(m):
    x, y = int(m.group(2)), int(m.group(3))
    if feat[y, x] == 0 or k[y, x] in (0, 0xffffff): return m.group(0)
    best = None
    for r in range(1, 4):
        for yy in range(y - r, y + r + 1):
            for xx in range(x - r, x + r + 1):
                if k[yy, xx] == k[y, x] and feat[yy, xx] == 0 and hg[yy, xx] > 0:
                    d = (xx - x) ** 2 + (yy - y) ** 2
                    if best is None or d < best[0]: best = (d, xx, yy)
        if best: break
    if not best: return m.group(0)
    print('character moved off river', (x, y), '->', best[1:])
    return '%sx %d, y %d' % (m.group(1), best[1], best[2])
st = re.sub(r'(?m)^(character\b[^\r\n]*?)x\s+(\d+),\s*y\s+(\d+)', fixc, st)
wr(R, rb, ro, ra); wr(G, gb, go, ga); open(S, 'w', encoding='latin-1', newline='').write(st)
