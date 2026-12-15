"""Settlement seat tile per region from live map_regions.tga (black city pixel). Returns {region: (x, y)} with y from
the bottom (descr_strat convention). usage as module: seats(LIVE_DATA)"""
import re, numpy as np
from scipy import ndimage
def seats(D):
    dr = [l.split(';')[0].rstrip() for l in open(D + '/world/maps/base/descr_regions.txt', encoding='latin-1').read().splitlines()]; dr = [l for l in dr if l.strip()]
    col = {}
    for j in range(len(dr) - 6):
        if dr[j].startswith((' ', '\t')): continue
        o = 1 if dr[j + 1].strip().startswith('legion') else 0
        if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$', dr[j + 4 + o]):
            r, g, b = map(int, dr[j + 4 + o].split()); col[(r << 16) | (g << 8) | b] = dr[j].strip()
    bb = open(D + '/world/maps/base/map_regions.tga', 'rb').read(); w = bb[12] | bb[13] << 8; h = bb[14] | bb[15] << 8
    a = np.frombuffer(bb, np.uint8, offset=18 + bb[0], count=w * h * 3).reshape(h, w, 3)
    if bb[17] & 0x20: a = a[::-1]          # make row 0 = bottom
    K = (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
    out = {}
    ys, xs = np.nonzero(K == 0)
    for y, x in zip(ys, xs):
        nb = [K[yy, xx] for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)) if 0 <= yy < h and 0 <= xx < w]
        regs = [col[k] for k in nb if k in col]
        if regs: out.setdefault(regs[0], (int(x), int(y)))
    return out
if __name__ == '__main__':
    import sys; s = seats(sys.argv[1]); print(len(s))
    for r in sys.argv[2:]: print(r, s.get(r))
