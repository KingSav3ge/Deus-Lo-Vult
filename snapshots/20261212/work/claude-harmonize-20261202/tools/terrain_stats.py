"""Per-region terrain stats for the merge: open fraction (desert, steppe, semi-arid, tundra/ice), lon/lat of the city.
usage: terrain_stats.py DATA INVENTORY.json OUT.json"""
import sys, json, numpy as np, collections
sys.path.insert(0, '../claude-map-dressing-20261201/tools-20261202'); import georef as gr
D, INV, OUT = sys.argv[1:4]
W, H = 3400, 1540; NW, NH = 6801, 3081
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
reg = rd(D + '/world/maps/base/map_regions.tga', W, H)
cli = rd(D + '/world/maps/base/map_climates.tga', NW, NH)[1::2, 1::2][:H, :W]
gnd = rd(D + '/world/maps/base/map_ground_types.tga', NW, NH)[1::2, 1::2][:H, :W]
def rgb(r, g, b): return (r << 16) | (g << 8) | b
OPEN_C = [rgb(102, 45, 145), rgb(146, 39, 143), rgb(237, 28, 36), rgb(0, 114, 188)]   # sandy, rocky desert, steppe, semi-arid
yy, xx = np.mgrid[0:H, 0:W]
lon, lat = gr.from_logical(xx.astype(float), yy.astype(float))
cold = (lat > 62) | ((lat > 55) & (gnd == 0))                                      # tundra / taiga wilds
openm = np.isin(cli, OPEN_C) | cold | (gnd == rgb(64, 64, 64))
inv = json.load(open(INV)); out = {}
keys = reg.ravel()
order = np.argsort(keys, kind='stable'); ks = keys[order]
cuts = np.flatnonzero(np.diff(ks)) + 1; starts = np.r_[0, cuts]; ends = np.r_[cuts, len(ks)]
idx = {int(ks[s]): (s, e) for s, e in zip(starts, ends)}
om = openm.ravel()
for e in inv['entries']:
    c = (e['rgb'][0] << 16) | (e['rgb'][1] << 8) | e['rgb'][2]
    if c not in idx: continue
    s, t = idx[c]; px = order[s:t]
    x, y = e.get('city', [int(np.median(px % W)), int(np.median(px // W))])
    lo, la = gr.from_logical(x, y)
    out[e['region']] = {'tiles': int(t - s), 'open': round(float(om[px].mean()), 3), 'lon': round(float(lo), 2), 'lat': round(float(la), 2)}
json.dump(out, open(OUT, 'w'))
