"""Find (and optionally move) strat characters whose start tile the engine rejects: centre ground node is dense forest,
mountains, high mountains, impassable or water, or the tile is sea. Settlement-marker tiles are fine (garrisons).
Each bad one moves to the nearest tile of the same region that is passable, not a marker/port, not a river, not used.
usage: fix_char_tiles.py DATA_DIR STRAT_IN [STRAT_OUT]   (no STRAT_OUT = check only; exit 1 if any bad)"""
import sys, re, numpy as np
D, SIN = sys.argv[1:3]; SOUT = sys.argv[3] if len(sys.argv) > 3 else None
B = D + '/world/maps/base/'
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
k = rd(B + 'map_regions.tga'); g = rd(B + 'map_ground_types.tga'); f = rd(B + 'map_features.tga')
BAD = [0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000]
gc = g[1::2, 1::2][:k.shape[0], :k.shape[1]]
badg = np.isin(gc, BAD)
sea = (k == 0x298ce9) | (k == 0xffffff)
def is_bad(x, y): return k[y, x] != 0 and (sea[y, x] or badg[y, x])
st = open(SIN, encoding='latin-1', newline='').read()
pat = re.compile(r'(?m)^(character\b[^\r\n]*?)x\s+(\d+),\s*y\s+(\d+)')
used = {(int(m.group(2)), int(m.group(3))) for m in pat.finditer(st)}
found = []
def home_of(x, y):
    if not sea[y, x]: return k[y, x]
    for d in range(1, 4):
        w = k[y - d:y + d + 1, x - d:x + d + 1]; v = w[(w != 0x298ce9) & (w != 0xffffff) & (w != 0)]
        if v.size: return np.bincount(np.unique(v, return_inverse=True)[1]).argmax() and np.unique(v)[np.bincount(np.unique(v, return_inverse=True)[1]).argmax()] or np.unique(v)[0]
def sub(m):
    x, y = int(m.group(2)), int(m.group(3))
    if not is_bad(x, y): return m.group(0)
    home = home_of(x, y); best = None
    for d in range(1, 40):
        for yy in range(y - d, y + d + 1):
            for xx in range(x - d, x + d + 1):
                if max(abs(xx - x), abs(yy - y)) != d: continue
                if k[yy, xx] == home and not badg[yy, xx] and f[yy, xx] == 0 and (xx, yy) not in used:
                    dd = (xx - x) ** 2 + (yy - y) ** 2
                    if best is None or dd < best[0]: best = (dd, xx, yy)
        if best: break
    found.append([m.group(1).strip()[:70], (x, y), '%06x' % gc[y, x], best[1:] if best else None])
    if not best: return m.group(0)
    used.add(best[1:]); return '%sx %d, y %d' % (m.group(1), best[1], best[2])
new = pat.sub(sub, st)
for r in found: print(r)
print('characters on rejected tiles:', len(found), '| unresolved:', sum(r[3] is None for r in found))
if SOUT: open(SOUT, 'w', encoding='latin-1', newline='').write(new)
sys.exit(1 if found and not SOUT else 0)
