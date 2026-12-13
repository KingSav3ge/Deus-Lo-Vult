"""Apply the six-layer pass fixes to the map rasters of a stage DATA dir (climate, ground, heights).
Rules (tile mismatch vs EU5/real elevation, clustered with a 7x7 majority so reference edges do not speckle):
  C1 steppe:  EU5 continental/cold_semi_arid grasslands painted coniferous forest -> steppe (south of ~49.5-52.5N organic edge; Old World east of 19E)
  C2 lowland alpine: EU5 subpolar/continental, real < 600 m, painted alpine -> coniferous forest
  C3 Sahel: tropical climate in the African Sahel band (10.5-18N, organic south edge) -> semi_arid
  C4 Pacific NW: EU5 oceanic forest/woods in the Americas painted mediterranean -> coniferous forest
  T1 marsh: EU5 wetlands clusters >= 100 tiles at 10-58 deg latitude, low (<300 m) and flat, within 6 tiles of sea/lake/river, ground open/forest -> swamp (not next to a settlement or port)
  H1 spikes: land tiles whose 3x3 map relief is > 3x real relief + 200 m (south of 65N) -> nodes set to the 7x7 node median
usage: layer_fixes.py DATA    (rewrites DATA/world/maps/base/map_climates.tga, map_ground_types.tga, map_heights.hgt; writes DATA/LAYERFIX.json)"""
import sys, json, collections, numpy as np
from scipy import ndimage
sys.argv = [sys.argv[0], sys.argv[1], '-']; SRC = open(__file__.replace('layer_fixes.py', 'layers_pass.py')).read()
exec(SRC.split('# ---------- 1. heightmap')[0].replace("D, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)", "D = sys.argv[1]"))
sys.path.insert(0, R + 'claude-map-dressing-20261201/tools-20261202'); import georef as gr
yy, xx = np.mgrid[0:H, 0:W]
lon, lat = gr.from_logical(xx.astype(float), yy.astype(float))
cn = np.vectorize(lambda c: CL.get(int(c), '?'))(cl)
rng = np.random.default_rng(1180); noise = ndimage.gaussian_filter(rng.standard_normal((H, W)), 12); noise = (noise - noise.min()) / (noise.max() - noise.min())
def lr0(a): a = np.nan_to_num(a).astype(float); return ndimage.maximum_filter(a, 3) - ndimage.minimum_filter(a, 3)
relief_real = lr0(np.where(land, re_, 0))
waterish = ndimage.binary_dilation((k == 0x298ce9) | (rd(D + B + 'map_features.tga') != 0), np.ones((13, 13), bool))
gname = np.vectorize(lambda c: GN.get(int(c), '?'))(gd)
def cluster(mask, base):
    """keep mask tiles whose 7x7 window has >= 50% of its reference-covered land tiles in the mask"""
    a = ndimage.uniform_filter(mask.astype(float), 7); b = ndimage.uniform_filter(base.astype(float), 7)
    return mask & (a >= 0.5 * np.maximum(b, 1e-6))
cov = land & (eclim != '')
rules = {}
rules['C1'] = (cluster(cov & np.isin(eclim, ['continental', 'cold_semi_arid']) & (eveg == 'grasslands') & (cn == 'temperate_coniferous_forest') & (lat <= 49.5 + 3 * noise) & ((lon < -30) | (lon >= 19)), cov), 'steppe')
rules['C2'] = (cluster(cov & np.isin(eclim, ['subpolar', 'continental']) & (np.nan_to_num(re_) < 600) & (cn == 'alpine'), cov), 'temperate_coniferous_forest')
rules['C3'] = (land & (cn == 'tropical') & (lon > -18) & (lon < 40) & (lat > 10.5 + 1.5 * noise) & (lat < 18) & (np.nan_to_num(re_) < 1000), 'semi_arid')   # Sahel band
rules['C4'] = (cluster(cov & (eclim == 'oceanic') & np.isin(eveg, ['forest', 'woods']) & (cn == 'mediterranean') & (lon < -30), cov), 'temperate_coniferous_forest')
lowalp = land & (cn == 'alpine') & (hm < 300) & (lat < 66) & ~rules['C2'][0]
rules['C2b'] = (lowalp & (lat >= 45) & np.isin(eveg, ['forest', 'woods']), 'temperate_coniferous_forest'); rules['C2c'] = (lowalp & (lat < 45), 'highland')
# T1 marsh
wet = land & (etopo == 'wetlands') & (np.abs(lat) >= 10) & (np.abs(lat) <= 58) & (np.nan_to_num(re_) < 300) & (hm < 400) & (relief_real < 80) & waterish
L, n = ndimage.label(wet, np.ones((3, 3))); sz = np.bincount(L.ravel()); big = np.isin(L, np.nonzero(sz >= 100)[0]) & (L > 0)
near_city = ndimage.binary_dilation(np.isin(k, [0, PORT]), np.ones((5, 5), bool))
t1 = big & np.isin(gname, ['low', 'medium', 'high', 'wild', 'dense', 'sparse']) & ~near_city
# H1 spikes
def lr(a): a = np.where(land, a, 0).astype(float); return ndimage.maximum_filter(a, 3) - ndimage.minimum_filter(a, 3)
rr = lr(np.nan_to_num(re_)); rm = lr(hm)
h1 = land & np.isfinite(re_) & (rm > 3 * rr + 200) & (lat < 65)
# apply
cb, co, ca = (lambda p: (lambda b: (b, 18 + b[0], np.frombuffer(b, np.uint8, offset=18 + b[0], count=6801 * 3081 * 3).reshape(3081, 6801, 3).copy()))(open(p, 'rb').read()))(D + B + 'map_climates.tga')
gb, go, ga = (lambda p: (lambda b: (b, 18 + b[0], np.frombuffer(b, np.uint8, offset=18 + b[0], count=6801 * 3081 * 3).reshape(3081, 6801, 3).copy()))(open(p, 'rb').read()))(D + B + 'map_ground_types.tga')
hb = open(D + B + 'map_heights.hgt', 'rb').read(); hg = np.frombuffer(hb, '<f4', offset=8, count=6801 * 3081).reshape(3081, 6801).copy()
def bgr(c): return (c & 255, (c >> 8) & 255, c >> 16)
rep = {'rules': {}}
for name, (mask, target) in rules.items():
    c = bgr(CLN[target]); ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs): ca[2 * y:2 * y + 3, 2 * x:2 * x + 3] = c
    rep['rules'][name] = dict(tiles=int(mask.sum()), to=target, sample=[[int(x), int(y)] for y, x in list(zip(ys, xs))[::max(1, len(ys) // 6)]])
sw = bgr(G['swamp']); ys, xs = np.nonzero(t1)
for y, x in zip(ys, xs):
    blk = ga[2 * y:2 * y + 3, 2 * x:2 * x + 3]
    keep = np.isin((blk[..., 2].astype(int) << 16) | (blk[..., 1].astype(int) << 8) | blk[..., 0], [G['low'], G['medium'], G['high'], G['wild'], G['dense'], G['sparse']])
    blk[keep] = sw
clusters = collections.Counter()
for y, x in zip(ys, xs): clusters[(round(float(lon[y, x]) / 5) * 5, round(float(lat[y, x]) / 5) * 5)] += 1
rep['rules']['T1'] = dict(tiles=int(t1.sum()), to='swamp', clusters={'%d,%d' % kv: c for kv, c in clusters.most_common(20)})
ys, xs = np.nonzero(h1); src = hg.copy()
for y, x in zip(ys, xs):
    win = src[max(0, 2 * y - 3):2 * y + 6, max(0, 2 * x - 3):2 * x + 6]; md = float(np.median(win[win > 0])) if (win > 0).any() else 1.0
    sl = (slice(2 * y, 2 * y + 3), slice(2 * x, 2 * x + 3)); hg[sl] = np.where(hg[sl] > 0, max(md, 1.0), hg[sl])
rep['rules']['H1'] = dict(tiles=int(h1.sum()), sample=[[int(x), int(y)] for y, x in list(zip(ys, xs))[::max(1, len(ys) // 8)]])
open(D + B + 'map_climates.tga', 'wb').write(cb[:co] + ca.tobytes() + cb[co + ca.size:])
open(D + B + 'map_ground_types.tga', 'wb').write(gb[:go] + ga.tobytes() + gb[go + ga.size:])
open(D + B + 'map_heights.hgt', 'wb').write(hb[:8] + hg.astype('<f4').tobytes() + hb[8 + hg.size * 4:])
json.dump(rep, open(D + '/LAYERFIX.json', 'w'), indent=1); print(json.dumps(rep, indent=1)[:3000])
