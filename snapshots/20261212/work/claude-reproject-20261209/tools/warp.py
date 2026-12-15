"""Shared warp for the DLVA re-projection (v6): Americas cut at true 110W, separable column/row profiles.
All arrays bottom-up (row = strat y). Tile centre of tile x is coordinate x (integers); vertex v of the 2W+1 grid is tile coord (v-1)/2."""
import numpy as np, os
P = np.load(os.path.join(os.path.dirname(__file__), '..', 'warp_v6.npz'))
CX, CY, CROP = P['cx'].astype(np.float64), P['cy'].astype(np.float64), int(P['crop'])
W, H = 3400, 1540
_xs, _ys = np.arange(W, dtype=float), np.arange(H, dtype=float)
XMAX = CX[-1]                                   # new x of the old east edge; beyond it is free sea
def fx(x): return np.interp(x, _xs, CX)          # old tile coord -> new
def fy(y): return np.interp(y, _ys, CY)
def ix(X):                                       # new -> old; NaN for the freed east strip
    X = np.asarray(X, float); o = np.interp(X, CX[CROP:], _xs[CROP:]); return np.where(X > XMAX + 0.5, np.nan, o)
def iy(Y): return np.interp(Y, CY, _ys)
def tile(x, y):
    """old integer tile -> new integer tile"""
    return int(round(float(fx(x)))), int(round(float(fy(y))))
_WEST = None
def west_mask():
    """old tiles removed by the 110W cut (bottom-up, W x H)"""
    global _WEST
    if _WEST is None: _WEST = np.load(os.path.join(os.path.dirname(__file__), '..', 'west_mask.npy'))
    return _WEST
