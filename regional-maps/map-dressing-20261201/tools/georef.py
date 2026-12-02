"""Installed DLVA map frame <-> lon/lat, from the pinned world-redraw-review projection
(Robinson lon_0=-60, R=6371008.8) and the legacy archive -> R12 resize -> active SW
tile-centre convention used by work/iberia-registration-holdout-20261123/registration.py.
Logical tile (x, y_sw) on the 3400x1540 region grid; raw node = 2*logical."""
import numpy as np
R = 6371008.8
OX, OY = -9669491.515379231, 8491941.965677958
ST = 5146.083829366276
LAT = np.arange(0, 95, 5.0)
X = np.array([1.0000, 0.9986, 0.9954, 0.9900, 0.9822, 0.9730, 0.9600, 0.9427, 0.9216, 0.8962, 0.8679, 0.8350, 0.7986, 0.7597, 0.7186, 0.6732, 0.6213, 0.5722, 0.5322])
Y = np.array([0.0000, 0.0620, 0.1240, 0.1860, 0.2480, 0.3100, 0.3720, 0.4340, 0.4958, 0.5571, 0.6176, 0.6769, 0.7346, 0.7903, 0.8435, 0.8936, 0.9394, 0.9761, 1.0000])
def _spline(xs, ys):
    n = len(xs) - 1; h = np.diff(xs)
    A = np.zeros((n + 1, n + 1)); b = np.zeros(n + 1)
    A[0, 0] = A[n, n] = 1
    for i in range(1, n):
        A[i, i - 1] = h[i - 1]; A[i, i] = 2 * (h[i - 1] + h[i]); A[i, i + 1] = h[i]
        b[i] = 3 * ((ys[i + 1] - ys[i]) / h[i] - (ys[i] - ys[i - 1]) / h[i - 1])
    c = np.linalg.solve(A, b)
    bb = (np.diff(ys) / h) - h * (2 * c[:-1] + c[1:]) / 3
    d = np.diff(c) / (3 * h)
    def f(x):
        x = np.asarray(x, float)
        i = np.clip(np.searchsorted(xs, x, side='right') - 1, 0, n - 1)
        t = x - xs[i]
        return ys[i] + bb[i] * t + c[i] * t * t + d[i] * t ** 3
    return f
_XS = _spline(LAT, X); _YS = _spline(LAT, Y)
_fine = np.linspace(0, 90, 90001); _yf = _YS(_fine)

def fwd(lon, lat):
    lon = np.asarray(lon, float); lat = np.asarray(lat, float)
    a = np.abs(lat)
    mx = R * 0.8487 * np.radians(lon + 60) * _XS(a)
    my = np.sign(lat) * R * 1.3523 * _YS(a)
    return mx, my

def to_logical(lon, lat):
    mx, my = fwd(lon, lat)
    return (mx - OX) / ST * .85 - 68 - .5, (2040 - (OY - my) / ST) * .85 - 109 - .5

def from_logical(x, y):
    mx = ((np.asarray(x, float) + 68.5) / .85) * ST + OX
    my = OY - (2040 - (np.asarray(y, float) + 109.5) / .85) * ST
    yy = np.abs(my) / (R * 1.3523)
    a = np.interp(yy, _yf, _fine)
    lat = np.sign(my) * a
    lon = np.degrees(mx / (R * 0.8487 * _XS(a))) - 60
    return lon, lat
