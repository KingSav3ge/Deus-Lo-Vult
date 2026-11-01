"""Explicit source-grid readers; no native files are written."""
from pathlib import Path
import hashlib
import json
import struct
import numpy as np
from PIL import Image
from pyproj import Transformer

SOURCE = 'cd25dcbf4a99e652f0adf759a3afed986041047a'
PROTOCOL_SHA = '46f1647b564b92b1c7d3238a5a4937c4375b73b7cbb3887f48e675bca3c926cf'
RES = 5146.083829366276
EDGE = (-9669491.515379231, 8491941.965677958)
CRS = '+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over'
FWD = Transformer.from_crs('EPSG:4326', CRS, always_xy=True, force_over=True)
INV = Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True, force_over=True)
BBOX = (42., 32.5, 45.5, 37.5)


def identity(path):
    with Path(path).open('rb') as f:
        return dict(bytes=Path(path).stat().st_size,
                    sha256=hashlib.file_digest(f, 'sha256').hexdigest())


def ll_for_nodes(xx, yy):
    return INV.transform(EDGE[0]+np.asarray(xx)*RES/2,
                         EDGE[1]-np.asarray(yy)*RES/2)


def in_bbox(lon, lat):
    return ((lon >= BBOX[0]) & (lon <= BBOX[2]) &
            (lat >= BBOX[1]) & (lat <= BBOX[3]))


def region_xy(lon, lat):
    x, y = FWD.transform(lon, lat)
    return np.column_stack(((np.asarray(x)-EDGE[0])/RES-.5,
                            (EDGE[1]-np.asarray(y))/RES-.5))


def tga(path):
    with Path(path).open('rb') as f:
        h = f.read(18)
    w, height = struct.unpack_from('<HH', h, 12)
    if h[1] != 0 or h[2] != 2 or h[16] != 24 or h[17] & 16:
        raise ValueError('Only uncoded 24-bit, left-origin TGA is accepted')
    if Path(path).stat().st_size < 18+h[0]+w*height*3:
        raise ValueError('Truncated TGA')
    a = np.memmap(path, mode='r', dtype='u1', offset=18+h[0], shape=(height,w,3))
    return (a if h[17] & 32 else a[::-1])[..., ::-1]


def hgt(path):
    with Path(path).open('rb') as f:
        w, h = struct.unpack('<II', f.read(8))
    if (w,h) != (8161,4081) or Path(path).stat().st_size != 8+4*w*h:
        raise ValueError('HGT dimensions/length')
    return np.memmap(path, mode='r', dtype='<f4', offset=8, shape=(h,w))[::-1]


def point_keys(lon, lat):
    """Global *point* grid; adjacent tile owns shared east/south boundary."""
    col = np.floor(np.asarray(lon)*1200).astype('int64')
    row = np.floor((90-np.asarray(lat))*1200).astype('int64')
    return col, row, np.asarray(lon)*1200-col, (90-np.asarray(lat))*1200-row


def validate_tags(tags, size, mode, south, west):
    keys = tags.get(34735, ())
    geo = {int(keys[i]): int(keys[i+3]) for i in range(4,len(keys),4)
           if int(keys[i+1]) == 0 and int(keys[i+2]) == 1}
    if (size != (1200,1200) or mode != 'F' or geo.get(1025) != 2 or
        geo.get(2048) != 4326 or tags.get(339) != (3,) or
        not np.allclose(tags.get(33550, ()), (1/1200,1/1200,0), rtol=0, atol=1e-14) or
        not np.allclose(tags.get(33922, ()), (0,0,0,west,south+1,0), rtol=0, atol=1e-12) or
        tags.get(42113) is not None):
        raise ValueError('Unexpected COG point-grid/CRS/float/nodata metadata')


class Copernicus:
    def __init__(self, folder):
        self.folder, self.cache = Path(folder), {}

    def tile(self, south, west):
        key = (int(south),int(west))
        if key not in self.cache:
            name = f'N{key[0]:02d}-E{key[1]:03d}'
            p = self.folder/(name+'.tif')
            receipt = json.loads((self.folder/(name+'.receipt.json')).read_text(encoding='utf-8'))
            expected = receipt.get('sha256')
            if identity(p)['sha256'] != expected:
                raise ValueError('COG receipt hash mismatch: '+name)
            with Image.open(p) as im:
                im.seek(0)  # full-resolution image, never an average overview
                validate_tags(im.tag_v2, im.size, im.mode, *key)
                a = np.asarray(im).copy()
            if a.shape != (1200,1200) or not np.isfinite(a).all():
                raise ValueError('Invalid full-resolution COG values')
            self.cache[key] = a
        return self.cache[key]

    def integer_points(self, col, row):
        col,row = np.asarray(col),np.asarray(row)
        west = col//1200
        south = 89-row//1200
        out = np.empty(col.shape, dtype='float64')
        pairs = np.column_stack((south.ravel(),west.ravel()))
        for s,w in np.unique(pairs,axis=0):
            mask = (south==s)&(west==w)
            out[mask] = self.tile(s,w)[row[mask]%1200,col[mask]%1200]
        return out

    def sample(self, lon, lat):
        col,row,fx,fy = point_keys(lon,lat)
        a = self.integer_points(col,row)
        b = self.integer_points(col+1,row)
        c = self.integer_points(col,row+1)
        d = self.integer_points(col+1,row+1)
        return a*(1-fx)*(1-fy)+b*fx*(1-fy)+c*(1-fx)*fy+d*fx*fy


def _ring_mask(vertices, points):
    """Even-odd membership after the legacy +1e-12 directed contour margin.

    The half-width is 5e-13 in source coordinate units. Right-hand offsets
    expand CCW rings and contract CW rings, preserving the former Path call's
    winding-sensitive margin. Straight joins use the intersection of offset
    edges. An exact offset-boundary tie uses the half-open ray-crossing rule;
    the former plotting library documented such ties as undefined.
    """
    ring = np.asarray(vertices, dtype='float64')
    if ring.ndim != 2 or ring.shape[1] != 2 or not np.isfinite(ring).all():
        raise ValueError('Expected a finite two-dimensional polygon ring')
    # GeoJSON closure is usual; implicit closure and repeated vertices also
    # work without creating a zero-length offset edge.
    ring = ring[np.any(ring != np.roll(ring, 1, axis=0), axis=1)]
    if len(ring) < 3:
        raise ValueError('Polygon ring needs three distinct consecutive vertices')
    edge = np.roll(ring, -1, axis=0)-ring
    length = np.linalg.norm(edge, axis=1)
    normal = np.column_stack((edge[:, 1], -edge[:, 0]))/length[:, None]
    previous = np.roll(normal, 1, axis=0)
    denominator = 1+np.sum(previous*normal, axis=1)
    if np.any(denominator <= 1e-14):
        raise ValueError('Reversing/degenerate polygon join has no stable contour')
    ring = ring + (previous+normal)*(5e-13/denominator)[:, None]
    out = np.zeros(len(points), bool)
    # A bounding box only prunes work; the actual membership test remains the
    # full ring, including concavities. All points retain their original order.
    selected = np.all((points >= ring.min(axis=0)) & (points <= ring.max(axis=0)), axis=1)
    px, py = points[selected].T
    inside = np.zeros(len(px), bool)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        if a[1] == b[1]:
            continue
        crossing = (a[1] > py) != (b[1] > py)
        intersection_x = a[0] + (py-a[1])*(b[0]-a[0])/(b[1]-a[1])
        inside ^= crossing & (px < intersection_x)
    out[selected] = inside
    return out


def polygon_mask(geometry, points):
    """Exterior minus holes; MultiPolygon union; legacy directed tiny margin."""
    points = np.asarray(points, dtype='float64')
    if (geometry['type'] not in ('Polygon', 'MultiPolygon') or
        points.ndim != 2 or points.shape[1] != 2 or not np.isfinite(points).all()):
        raise ValueError('Expected Polygon/MultiPolygon and finite N-by-2 points')
    polygons = geometry['coordinates'] if geometry['type']=='MultiPolygon' else [geometry['coordinates']]
    out = np.zeros(len(points),bool)
    for rings in polygons:
        m = _ring_mask(rings[0], points)
        for hole in rings[1:]:
            m &= ~_ring_mask(hole, points)
        out |= m
    return out


def clip_segment(a,b,box=BBOX):
    a,b = np.asarray(a,dtype=float),np.asarray(b,dtype=float)
    lo,hi = 0.,1.
    for i in (0,1):
        d = b[i]-a[i]
        if d == 0:
            if not box[i] <= a[i] <= box[i+2]: return None
        else:
            v = sorted(((box[i]-a[i])/d,(box[i+2]-a[i])/d))
            lo,hi = max(lo,v[0]),min(hi,v[1])
            if lo > hi: return None
    return np.array([a+lo*(b-a),a+hi*(b-a)])


def clipped_segments(feature):
    g = feature['geometry']
    lines = g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]
    return [c for line in lines for a,b in zip(line,line[1:])
            if (c:=clip_segment(a[:2],b[:2])) is not None and np.linalg.norm(c[1]-c[0])>1e-12]


def projected_segments(segments):
    return np.array([np.column_stack(FWD.transform(s[:,0],s[:,1])) for s in segments])


def distances(points, segments):
    out = np.full(len(points),np.inf)
    for a,b in segments:
        v = b-a
        t = np.clip(((points-a)@v)/(v@v),0,1)
        out = np.minimum(out,np.linalg.norm(points-a-t[:,None]*v,axis=1))
    return out


def dense_points(segments, step=1000):
    return np.concatenate([a+(b-a)*np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)/step)))+1)[:,None]
                           for a,b in segments])


def stats(a):
    a = np.asarray(a,dtype=float)
    if not len(a): return {'count':0}
    return dict(count=len(a),minimum=float(a.min()),p05=float(np.percentile(a,5)),
                median=float(np.median(a)),p95=float(np.percentile(a,95)),maximum=float(a.max()),
                mean=float(a.mean()),rms=float(np.sqrt(np.mean(a*a))))
