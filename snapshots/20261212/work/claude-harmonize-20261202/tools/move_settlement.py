"""Move a region's settlement marker to the nearest legal tile to a target point, carrying its garrison along.
Legal: own region, its 4 neighbours also own region (or sea for a coastal seat), not a river/feature tile, centre ground not
on the engine reject list, no other object on the tile. The old marker tile takes the region colour; characters standing on
the old marker move to the new one.
usage: move_settlement.py DATA STRAT_IN STRAT_OUT REGION X Y   (DATA has world/maps/base; rewrites its map_regions.tga)"""
import sys, re, numpy as np
D, SIN, SOUT, REG, TX, TY = sys.argv[1:7]; TX, TY = int(TX), int(TY)
B = D + '/world/maps/base/'; W, H = 3400, 1540
def raw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; o = 18 + b[0]
    return b, o, np.frombuffer(b, np.uint8, offset=o, count=w * h * 3).reshape(h, w, 3).copy()
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
rb, ro, ra = raw(B + 'map_regions.tga'); k = key(ra)
g = key(raw(B + 'map_ground_types.tga')[2])[1::2, 1::2][:H, :W]; feat = key(raw(B + 'map_features.tga')[2])
dr = open(B + 'descr_regions.txt', encoding='latin-1').read()
m = re.search(r'(?m)^%s\s*\r?\n(?:[ \t][^\n]*\n)*?\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?$' % re.escape(REG), dr)
col = (int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))
N4 = ((0, 1), (0, -1), (1, 0), (-1, 0))
old = [(int(x), int(y)) for y, x in np.argwhere(k == 0) if any(k[y + dy, x + dx] == col for dy, dx in N4)]
assert len(old) == 1, old; ox, oy = old[0]
st = open(SIN, encoding='latin-1', newline='').read()
objs = set()
for mm in re.finditer(r'(?m)^resource\s+\w+,\s*(\d+),\s*(\d+)', st): objs.add((int(mm.group(1)), int(mm.group(2))))
for mm in re.finditer(r'(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)', st): objs.add((int(mm.group(1)), int(mm.group(2))))
for mm in re.finditer(r'(?m)^character\b[^\n]*?x\s+(\d+),\s*y\s+(\d+)', st):
    if (int(mm.group(1)), int(mm.group(2))) != (ox, oy): objs.add((int(mm.group(1)), int(mm.group(2))))
BADG = {0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000, 0x00ff80}
best = None
for r in range(0, 15):
    for y in range(TY - r, TY + r + 1):
        for x in range(TX - r, TX + r + 1):
            if k[y, x] != col or feat[y, x] or int(g[y, x]) in BADG or (x, y) in objs: continue
            if not all(k[y + dy, x + dx] in (col, 0x298ce9) for dy, dx in N4): continue
            if any(abs(x - a) <= 1 and abs(y - b) <= 1 for a, b in objs): continue
            d = (x - TX) ** 2 + (y - TY) ** 2
            if best is None or d < best[0]: best = (d, x, y)
    if best: break
assert best, 'no legal tile'
_, nx, ny = best
c = (col & 255, (col >> 8) & 255, col >> 16)
ra[oy, ox] = c; ra[ny, nx] = (0, 0, 0)
open(B + 'map_regions.tga', 'wb').write(rb[:ro] + ra.tobytes() + rb[ro + ra.size:])
n = [0]
def mv(mm):
    n[0] += 1; return mm.group(1) + 'x %d, y %d' % (nx, ny)
st = re.sub(r'(?m)(^character\b[^\n]*?)x\s+%d,\s*y\s+%d(?=\D)' % (ox, oy), mv, st)
open(SOUT, 'w', encoding='latin-1', newline='').write(st)
print('moved %s marker %d,%d -> %d,%d; characters moved %d' % (REG, ox, oy, nx, ny, n[0]))
