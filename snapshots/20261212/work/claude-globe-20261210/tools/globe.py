"""Globe layout (approved 12-10, preview globe-v8/v9): two Lambert azimuthal equal-area views at one scale.
Coordinates: tile centre (x, y) integer, y from the bottom (descr_strat). Vertex node (row, col) = (2y+1, 2x+1) at a centre.
Block 1 = Americas (+Greenland), block 2 = Old World (+Iceland). georef.to_logical gives live-map tile-centre coords."""
import sys, math, numpy as np
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202'); import georef as gr
W, H = 3400, 1750; SH = 1540      # target grid; SH = live map height
_S = 3400 / 2994.0                 # scale-up so Ian's east line lands on the grid edge
R = 1219.0 * _S; LATC = 12.0; TOPLAT = 72.3
BL = {1: dict(x0=454.0 * _S + 110, yc=453.0 * _S + 10, lon0=-80.0, rot=math.radians(-13)), 2: dict(x0=2110.0 * _S, yc=340.0 * _S, lon0=22.0, rot=math.radians(7))}
P0 = math.radians(LATC)
import os as _os
_bm = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'blockmap.npy'); BLK = np.load(_bm) if _os.path.exists(_bm) else None
def is_am(lon, lat): return (lon < -32) | ((lat > 66.8) & (lon < -10))
def _fwd(lon, lat, b):
    p = np.radians(lat); l = np.radians(lon - b['lon0'])
    k = np.sqrt(2 / (1 + math.sin(P0) * np.sin(p) + math.cos(P0) * np.cos(p) * np.cos(l)))
    x = k * np.cos(p) * np.sin(l); y = k * (math.cos(P0) * np.sin(p) - math.sin(P0) * np.cos(p) * np.cos(l))
    c, s = math.cos(b['rot']), math.sin(b['rot'])
    return b['x0'] + R * (x * c - y * s), b['yc'] + R * (x * s + y * c)
def fwd(lon, lat):
    """lon/lat -> new map coords (continuous, tile-centre convention: +0.5 already applied, so round() gives the tile)."""
    lon = np.asarray(lon, float); lat = np.asarray(lat, float); a = is_am(lon, lat)
    xa, ya = _fwd(lon, lat, BL[1]); xo, yo = _fwd(lon, lat, BL[2])
    return np.where(a, xa, xo) - .5, np.where(a, ya, yo) - .5
def _inv(X, Y, b):
    u = (X + .5 - b['x0']) / R; v = (Y + .5 - b['yc']) / R; c, s = math.cos(b['rot']), math.sin(b['rot'])
    u, v = u * c + v * s, -u * s + v * c
    rho = np.hypot(u, v); rho = np.where(rho == 0, 1e-12, rho); ok = rho < 1.9; cc = 2 * np.arcsin(np.clip(rho / 2, 0, 1))
    lat = np.arcsin(np.clip(np.cos(cc) * math.sin(P0) + v * np.sin(cc) * math.cos(P0) / rho, -1, 1))
    lon = math.radians(b['lon0']) + np.arctan2(u * np.sin(cc), rho * math.cos(P0) * np.cos(cc) - v * math.sin(P0) * np.sin(cc))
    return np.degrees(lon), np.degrees(lat), ok
def inv(X, Y):
    """new map coords -> (block, lon, lat). block 0 = outside both views (open sea)."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    lo1, la1, ok1 = _inv(X, Y, BL[1]); lo2, la2, ok2 = _inv(X, Y, BL[2])
    a = ok1 & is_am(lo1, la1) & (la1 < TOPLAT); o = ok2 & ~is_am(lo2, la2) & (la2 < TOPLAT)
    if BLK is not None:
        bm = BLK[np.clip(np.rint(Y).astype(int), 0, H - 1), np.clip(np.rint(X).astype(int), 0, W - 1)]; a &= bm == 1; o &= bm == 2
    o &= ~a
    blk = np.where(a, 1, np.where(o, 2, 0)); return blk, np.where(a, lo1, lo2), np.where(a, la1, la2)
def old_to_new(x, y):
    """live tile (x, y) -> new continuous coords and whether it is in view."""
    lon, lat = gr.from_logical(np.asarray(x, float), np.asarray(y, float)); X, Y = fwd(lon, lat)
    ok = (lat < TOPLAT) & (X > -0.5) & (X < W - 0.5) & (Y > -0.5) & (Y < H - 0.5); return X, Y, ok
def new_to_old(X, Y):
    """new coords -> live continuous coords (sx, sy), block, lon, lat, and has_live (inside the live map)."""
    blk, lon, lat = inv(X, Y); sx, sy = gr.to_logical(lon, lat)
    live = (blk > 0) & (sx > -0.5) & (sx < W - 0.5) & (sy > -0.5) & (sy < SH - 0.5); return sx, sy, blk, lon, lat, live
if __name__ == '__main__':
    for nm, lo, la in (('Lisbon', -9.14, 38.72), ('Constantinople', 28.98, 41.01), ('Jerusalem', 35.2, 31.8), ('Mexico', -99.1, 19.4), ('Cuzco', -72, -13.5), ('Delhi', 77.2, 28.6), ('Kaifeng', 114.3, 34.8), ('Angkor', 103.9, 13.4), ('Reykjavik', -21.9, 64.1), ('Santa Fe', -105.9, 35.7)):
        X, Y = fwd(lo, la); b, lo2, la2 = inv(X, Y); print(f'{nm:15s} x {float(X):7.1f} y {float(Y):7.1f} block {int(b)} roundtrip {float(lo2):.2f} {float(la2):.2f}')
    # live-map round trip
    x, y = np.array([2347.0, 2958.0, 1277.0]), np.array([1123.0, 775.0, 47.0]); X, Y, ok = old_to_new(x, y); sx, sy, *_ = new_to_old(X, Y); print(X.round(1), Y.round(1), ok, sx.round(2), sy.round(2))

def waste(lon, lat):
    """North America beyond European reach by 1700: kept on the map as impassable wasteland."""
    return ((lon < -105) & (lat > 37.5)) | ((lon < -114.6) & (lat > 32.8)) | ((lon < -95) & (lat > 60)) | ((lat > 68) & (lon < -60))
