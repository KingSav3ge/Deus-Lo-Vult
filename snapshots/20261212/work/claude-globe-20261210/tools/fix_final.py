"""Last touches: (a) a land character standing on a river tile steps to the nearest free land tile of the same region;
(b) a port marker that ended with no sea tile beside it moves to the nearest sea tile touching its region.
usage: fix_final.py DATA STRAT"""
import sys, re, numpy as np
from scipy import ndimage
D, ST = sys.argv[1:3]; B = '/world/maps/base/'; W, H = 3400, 1750; SEA = 0x298ce9
b = open(D + B + 'map_regions.tga', 'rb').read(); o = 18 + b[0]; A = np.frombuffer(b, np.uint8, offset=o, count=W * H * 3).reshape(H, W, 3).copy()
K = (A[..., 2].astype(np.int64) << 16) | (A[..., 1].astype(np.int64) << 8) | A[..., 0]
def rd(p, w=W, h=H):
    q = open(p, 'rb').read(); a = np.frombuffer(q, np.uint8, offset=18 + q[0], count=w * h * 3).reshape(h, w, 3); return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
F = rd(D + B + 'map_features.tga'); Gc = rd(D + B + 'map_ground_types.tga', 6801, 3501)[1::2, 1::2][:H, :W]; riv = np.isin(F, [0xff, 0xffff, 0xffffff])
K4 = ((1, 0), (-1, 0), (0, 1), (0, -1)); pm = 0
for y, x in np.argwhere(K == 0xffffff):
    nb = [K[y + dy, x + dx] for dy, dx in K4 if 0 <= y + dy < H and 0 <= x + dx < W]
    if SEA in nb: continue
    c = [v for v in nb if v not in (0, 0xffffff, SEA)]; reg = max(set(c), key=c.count)
    cand = (K == SEA) & ndimage.binary_dilation(K == reg, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]])) & ~ndimage.binary_dilation((K == 0) | (K == 0xffffff), np.ones((3, 3), bool))
    K[y, x] = reg; pts = np.argwhere(cand)
    if len(pts): d = ((pts - (y, x)) ** 2).sum(1); yy, xx = pts[d.argmin()]; K[yy, xx] = 0xffffff
    pm += 1
out = np.stack([K & 255, (K >> 8) & 255, (K >> 16) & 255], -1).astype(np.uint8); open(D + B + 'map_regions.tga', 'wb').write(b[:o] + out.tobytes() + b[o + W * H * 3:])
st = open(ST, encoding='latin-1', newline='').read()
occ = set((int(a), int(c)) for a, c in re.findall(r'(?m)^character\s.*?x\s+(\d+),\s*y\s+(\d+)', st))
BAD = [0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000]
ok = ~riv & (K != SEA) & (K != 0) & (K != 0xffffff) & ~np.isin(Gc, BAD); cm = 0
def fx(m):
    global cm
    x, y = int(m.group(2)), int(m.group(4))
    if 'admiral' in m.group(0) or not riv[y, x] or K[y, x] == 0: return m.group(0)
    for r in range(1, 8):
        ys, xs = np.mgrid[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
        cand = [(abs(a - y) + abs(c - x), c, a) for a, c in zip(ys.ravel(), xs.ravel()) if ok[a, c] and K[a, c] == K[y, x] and (c, a) not in occ]
        if cand: _, bx, by = min(cand); occ.add((bx, by)); cm += 1; return f'{m.group(1)}{bx}{m.group(3)}{by}{m.group(5)}'
    return m.group(0)
st = re.sub(r'(?m)^(character\s.*?x\s+)(\d+)(,\s*y\s+)(\d+)(.*)$', fx, st); open(ST, 'w', encoding='latin-1', newline='').write(st)
print('ports re-seated', pm, 'characters moved off rivers', cm)
