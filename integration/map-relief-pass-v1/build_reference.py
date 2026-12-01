"""Sample Terrarium z6 elevation (metres) at every raw height node of the installed map.
Output: reference/ref_z6.npy float32 [3081, 6801] in SW order (row 0 = south)."""
import os, sys, math, numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__)); import georef as g
Z = 6; N = 1 << Z
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 6801, 3081
cache = {}
def tile(x, y):
    k = (x % N, y)
    if k not in cache:
        p = os.path.join(ROOT, 'terrarium', str(Z), '%d_%d.png' % k)
        if not os.path.exists(p):
            cache[k] = None
        else:
            a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
            cache[k] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    return cache[k]
out = np.full((H, W), np.nan, np.float32)
ii = np.arange(W)
for j in range(H):
    lon, lat = g.from_logical(ii / 2.0, np.full(W, j / 2.0))
    lon = ((lon + 180) % 360) - 180
    lat = np.clip(lat, -85, 85)
    px = (lon + 180) / 360 * N * 256
    py = (1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / math.pi) / 2 * N * 256
    x0 = np.floor(px - .5).astype(int); y0 = np.floor(py - .5).astype(int)
    fx = px - .5 - x0; fy = py - .5 - y0
    vals = np.zeros((4, W), np.float32)
    for k, (dx, dy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        X = (x0 + dx) % (N * 256); Y = np.clip(y0 + dy, 0, N * 256 - 1)
        tx, ty = X // 256, Y // 256; lx, ly = X % 256, Y % 256
        v = np.full(W, np.nan, np.float32)
        for (a, b) in set(zip(tx.tolist(), ty.tolist())):
            t = tile(a, b)
            if t is None: continue
            m = (tx == a) & (ty == b)
            v[m] = t[ly[m], lx[m]]
        vals[k] = v
    out[j] = (vals[0] * (1 - fx) * (1 - fy) + vals[1] * fx * (1 - fy) + vals[2] * (1 - fx) * fy + vals[3] * fx * fy)
    if j % 500 == 0: print(j, flush=True)
os.makedirs(os.path.join(ROOT, 'reference'), exist_ok=True)
np.save(os.path.join(ROOT, 'reference', 'ref_z6.npy'), out)
print('done', np.nanmin(out), np.nanmax(out), np.isnan(out).mean())
