"""Adapter: the old pipeline's warp API on top of the globe transform. NX2/NY2[y, x] = new tile of live tile (x, y)."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import globe as g
W, H = g.W, g.H; CROP = 0
_c = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'warp_cache.npz')
if os.path.exists(_c): _d = np.load(_c); NX2, NY2, GONE = _d['nx'], _d['ny'], _d['gone']
else:
    Y, X = np.mgrid[0:g.SH, 0:W]; fx, fy, ok = g.old_to_new(X, Y)
    NX2 = np.clip(np.rint(fx), 0, W - 1).astype(np.int32); NY2 = np.clip(np.rint(fy), 0, H - 1).astype(np.int32); GONE = ~ok
    lo, la = g.gr.from_logical(X.astype(float), Y.astype(float)); GONE |= g.waste(lo, la) & g.is_am(lo, la)
    np.savez_compressed(_c, nx=NX2, ny=NY2, gone=GONE)
def west_mask(): return GONE
def tile(x, y): return int(NX2[int(y), int(x)]), int(NY2[int(y), int(x)])
