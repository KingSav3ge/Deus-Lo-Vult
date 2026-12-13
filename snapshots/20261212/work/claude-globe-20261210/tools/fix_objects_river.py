"""Move resources and watchtowers standing on a river or sea tile to the nearest free land tile of the same region (<= 6
tiles away: not sea/marker/river, ground not rough-forbidden); drop if none. usage: fix_objects_river.py DATA STRAT"""
import sys, re, numpy as np
D, ST = sys.argv[1:3]; B = '/world/maps/base/'; W, H = 3400, 1750; SEA = 0x298ce9
def rd(p, w=W, h=H):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K = rd(D + B + 'map_regions.tga'); F = rd(D + B + 'map_features.tga'); Gc = rd(D + B + 'map_ground_types.tga', 6801, 3501)[1::2, 1::2][:H, :W]
riv = np.isin(F, [0xff, 0xffff, 0xffffff]); mark = (K == 0) | (K == 0xffffff)
BAD = [0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000]
from scipy import ndimage
near = ndimage.binary_dilation(mark, np.ones((5, 5)))
ok = ~riv & ~mark & (K != SEA) & ~np.isin(Gc, BAD) & ~near
st = open(ST, encoding='latin-1', newline='').read()
occ = set((int(a), int(b)) for a, b in re.findall(r'(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)', st)) | set((int(a), int(b)) for a, b in re.findall(r'(?m)^resource\s+\w+,\s*(\d+),\s*(\d+)', st))
moved = dropped = 0
def fixline(m, fmt):
    global moved, dropped
    x, y = int(m.group(2)), int(m.group(4))
    if not (riv[y, x] or K[y, x] == SEA): return m.group(0)
    reg = None
    for r in range(1, 4):
        w = K[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]; c = [v for v in w.ravel() if v not in (SEA, 0, 0xffffff)]
        if c: reg = max(set(c), key=c.count); break
    best = None
    if reg is not None:
        for r in range(1, 7):
            ys, xs = np.mgrid[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
            cand = [(abs(a - y) + abs(b - x), b, a) for a, b in zip(ys.ravel(), xs.ravel()) if ok[a, b] and K[a, b] == reg and (b, a) not in occ]
            if cand: best = min(cand); break
    if best is None: dropped += 1; return ''
    _, bx, by = best; occ.add((bx, by)); moved += 1
    return f'{m.group(1)}{bx}{m.group(3)}{by}{m.group(5)}'
st = re.sub(r'(?m)^(resource\s+\w+,\s*)(\d+)(,\s*)(\d+)(.*)$', lambda m: fixline(m, 0), st)
st = re.sub(r'(?m)^(watchtower\s+)(\d+)(\s+)(\d+)(.*)$', lambda m: fixline(m, 0), st)
st = re.sub(r'\n\n+(?=watchtower|resource)', '\n', st) if False else st
open(ST, 'w', encoding='latin-1', newline='').write(st)
print('objects on river/sea moved', moved, 'dropped', dropped)
