"""Bring back denser forest in France / Low Countries / Germany without the original land-cover data:
sparse forest deep inside existing woods becomes dense. Woods do not grow outward, so coasts, lake shores,
farmland and settlement clearings keep their current shapes.
usage: densify_forest.py IN_DIR OUT_DIR [--depth 2.5]
Changes only map_ground_types.tga (other files copied)."""
import sys, os, shutil, json, hashlib
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'claude-map-dressing-20261201', 'tools-20261202'))
import georef as gr
IN, OUT = sys.argv[1], sys.argv[2]
DEPTH = float(sys.argv[sys.argv.index('--depth') + 1]) if '--depth' in sys.argv else 2.5
NW, NH, W, H = 6801, 3081, 3400, 1540
def rgb(r, g, b): return (r << 16) | (g << 8) | b
DENSE, SPARSE = rgb(0, 64, 0), rgb(0, 128, 128)
WATER = [rgb(64, 0, 0), rgb(128, 0, 0), rgb(196, 0, 0), rgb(0, 0, 64)]
b = open(IN + '/map_ground_types.tga', 'rb').read(); off = 18 + b[0]
a = np.frombuffer(b, np.uint8, offset=off, count=NW * NH * 3).reshape(NH, NW, 3)
g = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]; g0 = g.copy()
rb = open(IN + '/map_regions.tga', 'rb').read()
r = np.frombuffer(rb, np.uint8, offset=18 + rb[0], count=W * H * 3).reshape(H, W, 3)
mk = (r == 0).all(-1) | (r == 255).all(-1)
mkn = np.zeros((NH, NW), bool); mkn[1:2 * H:2, 1:2 * W:2] = mk
fb = open(IN + '/map_features.tga', 'rb').read()
f = np.frombuffer(fb, np.uint8, offset=18 + fb[0], count=W * H * 3).reshape(H, W, 3).any(-1)
fn = np.zeros((NH, NW), bool); fn[:2 * H, :2 * W] = np.repeat(np.repeat(f, 2, 0), 2, 1)
# area: France, Low Countries, Germany, Alpine foreland (lon -5..16, lat 43..55)
J, I = np.mgrid[0:NH, 0:NW]
lon, lat = gr.from_logical(I / 2.0, J / 2.0)
area = (lon > -5) & (lon < 16) & (lat > 43) & (lat < 55.2)
del J, I, lon, lat
forest = np.isin(g, [DENSE, SPARSE])
depth = ndimage.distance_transform_edt(forest)              # nodes to the nearest non-forest node
water_d = ndimage.distance_transform_edt(~np.isin(g, WATER))
mark_d = ndimage.distance_transform_edt(~mkn)
rng = np.random.default_rng(11805)
nz = ndimage.uniform_filter(rng.standard_normal((NH, NW)).astype(np.float32), 11); nz /= nz.std()
grow = area & (g == SPARSE) & (depth >= DEPTH + 0.8 * nz) & (water_d > 5) & (mark_d > 6) & ~ndimage.binary_dilation(fn, iterations=1)
g[grow] = DENSE
os.makedirs(OUT, exist_ok=True)
enc = np.stack([g & 255, (g >> 8) & 255, (g >> 16) & 255], -1).astype(np.uint8)
open(OUT + '/map_ground_types.tga', 'wb').write(b[:off] + enc.tobytes() + b[off + NW * NH * 3:])
for fn_ in os.listdir(IN):
    if fn_ != 'map_ground_types.tga' and os.path.isfile(IN + '/' + fn_) and os.path.abspath(IN) != os.path.abspath(OUT):
        shutil.copy2(IN + '/' + fn_, OUT + '/' + fn_)
land = area & ~np.isin(g0, WATER)
sh = lambda G, c: round(100.0 * float((G[land] == c).sum()) / float(land.sum()), 1)
rep = {'depth': DEPTH, 'nodes_sparse_to_dense': int(grow.sum()),
       'area_dense_pct_before': sh(g0, DENSE), 'area_dense_pct_after': sh(g, DENSE),
       'area_sparse_pct_before': sh(g0, SPARSE), 'area_sparse_pct_after': sh(g, SPARSE),
       'out_sha256': hashlib.sha256(open(OUT + '/map_ground_types.tga', 'rb').read()).hexdigest()}
json.dump(rep, open(OUT + '/DENSIFY.json', 'w'), indent=1); print(rep)
