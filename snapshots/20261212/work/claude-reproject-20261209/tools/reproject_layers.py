"""Re-project the campaign map rasters of a DATA dir into OUT (same relative paths).
Categorical layers nearest, heights bilinear. Regions: markers removed, re-placed later by place_markers.py.
Rivers are not handled here (features keeps only cliffs; see rivers.py). usage: reproject_layers.py DATA OUT"""
import sys, os, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(__file__)); import warp as WP
D, O = sys.argv[1:3]
B = '/world/maps/base/'; C = '/world/maps/campaign/imperial_campaign/'
W, H, NW, NH = 3400, 1540, 6801, 3081
SEA = np.array([233, 140, 41], np.uint8)          # BGR of 0x298ce9
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; bpp = b[16] // 8; o = 18 + b[0]
    assert b[2] == 2 and not (b[17] & 0x20), p
    return b[:o], np.frombuffer(b, np.uint8, offset=o, count=w * h * bpp).reshape(h, w, bpp).copy(), b[o + w * h * bpp:]
def wr(p, hdr, a, tail=b''):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(hdr + np.ascontiguousarray(a).tobytes() + tail)
def maps(w, h, step):
    """for a grid with node n at tile coord (n - off)/step: return old index arrays (rows, cols) and a free-east mask"""
    off = (step - 1) / 2 if step > 1 else 0
    if (w, h) == (NW, NH): t = lambda n: (n - 1) / 2.0; u = lambda t_: 2 * t_ + 1
    elif (w, h) == (NW - 1, NH - 1): t = lambda n: (n - 0.5) / 2.0; u = lambda t_: 2 * t_ + 0.5
    elif (w, h) == (W, H): t = lambda n: n * 1.0; u = lambda t_: t_
    else:                                          # whole-map thumbnail (radar): scale to tiles
        sx, sy = W / w, H / h; t = None
    if t is None:
        X = (np.arange(w) + .5) * sx - .5; Y = (np.arange(h) + .5) * sy - .5
        ox = WP.ix(X); oy = WP.iy(Y); return (oy + .5) / sy - .5, (ox + .5) / sx - .5
    X = t(np.arange(w, dtype=float)); Y = t(np.arange(h, dtype=float))
    return u(WP.iy(Y)), u(WP.ix(X))
def nearest(a, w, h, fill):
    oy, ox = maps(w, h, 0); free = np.isnan(ox)
    yi = np.clip(np.round(oy).astype(int), 0, a.shape[0] - 1); xi = np.clip(np.round(np.nan_to_num(ox)).astype(int), 0, a.shape[1] - 1)
    out = a[yi[:, None], xi[None, :]]
    if fill is not None: out[:, free] = fill
    return out
def bilinear(a, w, h, fill):
    oy, ox = maps(w, h, 0); free = np.isnan(ox)
    Y, X = np.meshgrid(oy, np.nan_to_num(ox), indexing='ij')
    out = ndimage.map_coordinates(a, [Y, X], order=1, mode='nearest')
    out[:, free] = fill; return out
west = WP.west_mask()
# ---- regions: drop markers (fill from neighbours), blank the west, resample
hdr, a, tail = rd(D + B + 'map_regions.tga'); k = a.astype(np.int32)
key = (k[..., 2] << 16) | (k[..., 1] << 8) | k[..., 0]
mk = (key == 0) | (key == 0xffffff)
idx = ndimage.distance_transform_edt(mk, return_distances=False, return_indices=True)
a2 = a[idx[0], idx[1]]; a2[west] = SEA
wr(O + B + 'map_regions.tga', hdr, nearest(a2, W, H, SEA), tail)
# ---- features: cliffs only (green); rivers and point features are rebuilt by rivers.py
hdr, f, tail = rd(D + B + 'map_features.tga'); fk = (f[..., 2].astype(int) << 16) | (f[..., 1].astype(int) << 8) | f[..., 0]
cl = np.zeros_like(f); cl[fk == 0x00ff00] = f[fk == 0x00ff00]; cl[west] = 0
wr(O + B + 'map_features.tga', hdr, nearest(cl, W, H, np.zeros(3, np.uint8)), tail)
# ---- trade routes (empty), roughness
for nm in ('map_trade_routes.tga', 'map_roughness.tga'):
    hdr, x, tail = rd(D + B + nm); h_, w_ = x.shape[:2]
    wr(O + B + nm, hdr, nearest(x, w_, h_, x[0, 0] if nm.startswith('map_trade') else np.array([50, 50, 50], np.uint8)), tail)
# ---- vertex layers: west blanked to the open-ocean value first
vw = np.zeros((NH, NW), bool); vw[1::2, 1::2][:H, :W] = west
vw = ndimage.binary_dilation(vw, np.ones((3, 3)))
# deep-ocean reference: median of the open Atlantic
hgt_b = open(D + B + 'map_heights.hgt', 'rb').read(); hh = np.frombuffer(hgt_b, '<f4', offset=8).reshape(NH, NW).copy()
ocean = float(np.median(hh[1200:1400, 3400:3900])); print('ocean depth', ocean)
for nm in ('map_ground_types.tga', 'map_climates.tga', 'map_heights.tga', 'map_fog.tga'):
    hdr, x, tail = rd(D + B + nm)
    # fill value: what an open-ocean node holds in this layer
    fillv = x[1300, 3600].copy(); x[vw] = fillv
    wr(O + B + nm, hdr, nearest(x, NW, NH, fillv), tail); print(nm, 'fill', fillv)
hh[vw] = ocean
hn = bilinear(hh.astype(np.float64), NW, NH, ocean).astype('<f4')
# keep land/sea sign identical to the resampled heights tga (water pixels in the tga are the sea nodes)
open(O + B + 'map_heights.hgt', 'wb').write(hgt_b[:8] + hn.tobytes())
# ---- radar maps (whole-map thumbnails)
for nm in ('radar_map1.tga', 'radar_map2.tga'):
    hdr, x, tail = rd(D + C + nm); h_, w_ = x.shape[:2]
    fillv = x[int(h_ * 0.75), int(w_ * 0.53)].copy(); x2 = x.copy()
    wr(O + C + nm, hdr, nearest(x2, w_, h_, fillv), tail); print(nm, 'fill', fillv)
print('done')
