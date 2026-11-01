"""Read-only, non-plotting grid and geometry helpers for this bounded area."""
from pathlib import Path
import hashlib
import struct

import numpy as np
from pyproj import Transformer

SOURCE = 'cd25dcbf4a99e652f0adf759a3afed986041047a'
RES = 5146.083829366276
EDGE = (-9669491.515379231, 8491941.965677958)
CRS = '+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over'
FWD = Transformer.from_crs('EPSG:4326', CRS, always_xy=True, force_over=True)
INV = Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True, force_over=True)


def identity(path):
    with Path(path).open('rb') as f:
        return dict(bytes=Path(path).stat().st_size,
                    sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def tga(path):
    with Path(path).open('rb') as f:
        h = f.read(18)
    w, height = struct.unpack_from('<HH', h, 12)
    if h[1] != 0 or h[2] != 2 or h[16] != 24 or h[17] & 16:
        raise ValueError('Expected uncoded left-origin 24-bit TGA, not pointer text')
    if Path(path).stat().st_size < 18+h[0]+w*height*3:
        raise ValueError('Truncated TGA')
    a = np.memmap(path, mode='r', dtype='u1', offset=18+h[0], shape=(height,w,3))
    return (a if h[17] & 32 else a[::-1])[..., ::-1]


def hgt(path):
    with Path(path).open('rb') as f:
        w, h = struct.unpack('<II', f.read(8))
    if (w,h) != (8161,4081) or Path(path).stat().st_size != 8+4*w*h:
        raise ValueError('Unexpected HGT frame/length')
    return np.memmap(path, mode='r', dtype='<f4', offset=8, shape=(h,w))[::-1]


def ll_for_nodes(xx, yy):
    return INV.transform(EDGE[0]+np.asarray(xx)*RES/2,
                         EDGE[1]-np.asarray(yy)*RES/2)


def region_xy(lon, lat):
    x, y = FWD.transform(lon, lat)
    return np.column_stack(((np.asarray(x)-EDGE[0])/RES-.5,
                            (EDGE[1]-np.asarray(y))/RES-.5))


def stats(a):
    a = np.asarray(a,dtype=float)
    if not len(a):
        return {'count':0}
    return dict(count=len(a),minimum=float(a.min()),p05=float(np.percentile(a,5)),
                median=float(np.median(a)),p95=float(np.percentile(a,95)),
                maximum=float(a.max()),mean=float(a.mean()),
                rms=float(np.sqrt(np.mean(a*a))))


def segment_intersection(a,b,c,d):
    """Return the closed non-collinear segment intersection, or None.

    Overlap/parallel segments are intentionally not assigned a unique crossing.
    Caller de-duplicates shared vertices. Coordinates are continuous image space.
    """
    a,b,c,d = [np.asarray(p,dtype=float) for p in (a,b,c,d)]
    u,v = b-a,d-c
    cross = lambda x,y: x[0]*y[1]-x[1]*y[0]
    denominator = cross(u,v)
    if abs(denominator) <= 1e-12:
        return None
    t,s = cross(c-a,v)/denominator,cross(c-a,u)/denominator
    return a+t*u if 0 <= t <= 1 and 0 <= s <= 1 else None


def clip_segment(a,b,box):
    """Liang-Barsky clipping with all pieces retained; no reference selector change."""
    a,b = np.asarray(a,dtype=float),np.asarray(b,dtype=float)
    lo,hi = 0.,1.
    for i in (0,1):
        delta = b[i]-a[i]
        if delta == 0:
            if not box[i] <= a[i] <= box[i+2]:
                return None
        else:
            ends = sorted(((box[i]-a[i])/delta,(box[i+2]-a[i])/delta))
            lo,hi = max(lo,ends[0]),min(hi,ends[1])
            if lo > hi:
                return None
    return np.array([a+lo*(b-a),a+hi*(b-a)])
