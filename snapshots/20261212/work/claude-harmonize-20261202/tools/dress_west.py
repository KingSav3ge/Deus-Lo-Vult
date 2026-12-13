"""Terrain dressing sweep for western Europe, one area per batch (ground types only).
  relief : real rugged high ground drawn as farmland becomes mountains (or hills); real uplands become hills.
  wood   : 1180 woodland from a list of named medieval forests (royal forests, Weald, Caledonian pine ...),
           drawn as noisy blobs: sparse forest, dense core for the big ones. Only farmland/wilderness changes.
Never touches water, beach, swamp, impassable, river tiles, or the ground near settlement/port markers, and never puts
dense forest or mountains on a tile that holds a strat object (engine tile rule).
usage: dress_west.py DATA STRAT AREA OUT_DIR [GROUND_IN]   (AREA = britain | iberia | france; writes OUT_DIR/map_ground_types.tga + DRESS.json)"""
import sys, os, re, json, hashlib, numpy as np
from scipy import ndimage
sys.path.insert(0, 'D:/DLVA-archive/work-2026-12-superseded/claude-map-dressing-20261201/tools-20261202')
import georef as gr
D, STRAT, AREA, OUT = sys.argv[1:5]
B = D + '/world/maps/base/'; NW, NH, W, H = 6801, 3081, 3400, 1540
rgb = lambda r, g, b: (r << 16) | (g << 8) | b
LOW, MED, HIGH, WILD = rgb(101, 124, 0), rgb(96, 160, 64), rgb(0, 128, 0), 0
DENSE, SPARSE, HILLS, MOUNT, HIGHMT = rgb(0, 64, 0), rgb(0, 128, 128), rgb(128, 128, 64), rgb(98, 65, 65), rgb(196, 128, 128)
OPEN = [LOW, MED, HIGH, WILD]
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; off = 18 + b[0]
    a = np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3)
    return b, off, (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
gb, goff, g = rd(sys.argv[5] if len(sys.argv) > 5 else B + 'map_ground_types.tga'); g0 = g.copy()
_, _, k = rd(B + 'map_regions.tga'); _, _, f = rd(B + 'map_features.tga')
ref = np.load(os.path.dirname(os.path.abspath(__file__)) + '/../reference/ref_z6.npy', mmap_mode='r')
up = lambda t: np.pad(np.repeat(np.repeat(t, 2, 0), 2, 1), ((0, NH - 2 * H), (0, NW - 2 * W)), mode='edge')
# protected nodes
mk = (k == 0) | (k == 0xffffff)
mkn = np.zeros((NH, NW), bool); mkn[1:2 * H:2, 1:2 * W:2] = mk
mark_d = ndimage.distance_transform_edt(~mkn)
river = up(ndimage.binary_dilation(f != 0))
st = open(STRAT, encoding='latin-1').read()
obj = np.zeros((H, W), bool)
for m in re.finditer(r'(?m)^\s*(?:watchtower|fort)\s+(\d+)\s+(\d+)', st): obj[int(m.group(2)), int(m.group(1))] = True
for m in re.finditer(r'(?m)^\s*resource\s+\w+,\s*(\d+),\s*(\d+)', st): obj[int(m.group(2)), int(m.group(1))] = True
for m in re.finditer(r'x\s+(\d+),\s*y\s+(\d+)', st): obj[int(m.group(2)), int(m.group(1))] = True
objn = up(ndimage.binary_dilation(obj))
J, I = np.mgrid[0:NH, 0:NW].astype(np.float32)
lon, lat = gr.from_logical(I / 2.0, J / 2.0); del J, I
BOX = dict(britain=(-10.8, 2.0, 49.8, 61.0), iberia=(-9.8, 3.5, 35.8, 43.9), france=(-5.2, 8.3, 42.3, 51.2))[AREA]
area = (lon >= BOX[0]) & (lon <= BOX[1]) & (lat >= BOX[2]) & (lat <= BOX[3])
if AREA == 'france': area &= ~((lon < -1.6) & (lat < 43.4)) & ~((lon < 1.9) & (lat > 49.8) & (lon < -1.9))
safe = area & (mark_d > 4) & ~river
rng = np.random.default_rng(1180)
def noise(s): n = ndimage.gaussian_filter(rng.standard_normal((NH, NW)).astype(np.float32), s); return n / n.std()
rep = {'area': AREA, 'changes': {}}
def put(mask, val, why):
    mask = mask & (g != val); g[mask] = val; rep['changes'][why] = rep['changes'].get(why, 0) + int(mask.sum())
# ---- relief: real local range at ~7 tiles (14 nodes)
rr = ndimage.maximum_filter(ref, 14) - ndimage.minimum_filter(ref, 14)
n1 = noise(3)
RELIEF = dict(britain=(600, 400, 280, 220), iberia=(1300, 700, 500, 350), france=(1300, 700, 450, 300))[AREA]
mt = safe & ~objn & np.isin(g, OPEN + [HILLS, SPARSE]) & (ref + 60 * n1 > RELIEF[0]) & (rr > RELIEF[1])
mt = ndimage.binary_opening(mt) & mt
put(mt, MOUNT, 'mountains_on_real_high_ground')
hl = safe & np.isin(g, OPEN) & (ref + 40 * n1 > RELIEF[2]) & (rr > RELIEF[3])
hl = ndimage.binary_opening(hl) & hl
put(hl, HILLS, 'hills_on_real_uplands')
# ---- woodland: named 1180 forests (lon, lat, radius km, dense core share, aspect lon/lat stretch)
WOODS = dict(britain=[
    ('Weald', 0.25, 51.03, 38, .5, 2.4), ('New Forest', -1.6, 50.87, 14, .45, 1), ('Forest of Dean', -2.55, 51.8, 12, .5, 1),
    ('Sherwood', -1.07, 53.18, 16, .4, .7), ('Essex/Epping', 0.25, 51.78, 16, .2, 1.3), ('Arden', -1.75, 52.35, 18, .3, 1),
    ('Wychwood', -1.5, 51.85, 9, .2, 1), ('Savernake', -1.65, 51.38, 9, .3, 1), ('Selwood', -2.35, 51.15, 11, .3, .8),
    ('Rockingham', -0.65, 52.52, 14, .3, 1.6), ('Inglewood', -2.9, 54.75, 13, .3, .8), ('Galtres', -1.12, 54.08, 11, .3, 1),
    ('Pickering', -0.8, 54.3, 12, .2, 1.5), ('Bowland', -2.5, 53.95, 11, .1, 1), ('Delamere', -2.65, 53.22, 9, .3, 1),
    ('Wyre and Kinver', -2.35, 52.42, 11, .3, 1), ('Cannock', -2.0, 52.72, 10, .3, 1), ('Chilterns', -0.85, 51.7, 16, .3, 1.8),
    ('Windsor', -0.65, 51.43, 9, .3, 1), ('Bernwood', -1.05, 51.82, 7, .2, 1), ('Kesteven', -0.45, 52.9, 9, .1, 1),
    ('Knaresborough', -1.55, 54.0, 9, .2, 1), ('Northumberland', -2.3, 55.2, 13, .1, 1), ('Wentwood (Gwent)', -2.85, 51.65, 9, .3, 1),
    ('Radnor', -3.2, 52.25, 10, .1, 1), ('Eryri oakwoods', -3.95, 52.95, 11, .2, .8), ('Ettrick Forest', -3.05, 55.47, 16, .2, 1.2),
    ('Galloway', -4.4, 55.08, 15, .2, 1.3), ('Rannoch pinewood', -4.4, 56.68, 14, .3, 1.4), ('Speyside pinewood', -3.75, 57.17, 16, .35, 1),
    ('Glen Affric pinewood', -4.95, 57.27, 12, .3, 1.3), ('Atholl', -3.85, 56.8, 11, .2, 1), ('Wicklow (Shillelagh)', -6.45, 52.8, 16, .35, .8),
    ('Ossory', -7.3, 52.75, 13, .2, 1), ('Offaly woods', -7.6, 53.2, 15, .2, 1.2), ('Glenconkeyne', -6.7, 54.8, 13, .3, 1),
    ('Fermanagh', -7.6, 54.35, 14, .2, 1.2), ('Killarney', -9.5, 52.0, 11, .3, 1), ('Aherlow', -8.2, 52.4, 10, .2, 1.3),
    ('Leitrim', -8.1, 54.05, 11, .2, 1)],
  iberia=[
    ('Irati and Navarre Pyrenees', -1.2, 42.95, 22, .45, 1.8), ('Aragon Pyrenees', 0.2, 42.6, 24, .3, 2.2), ('Catalan Pyrenees', 1.6, 42.3, 20, .3, 1.8),
    ('Montseny and Guilleries', 2.4, 41.85, 13, .3, 1), ('Basque woods', -2.4, 43.1, 18, .4, 1.6), ('Cantabrian forests', -4.3, 43.05, 26, .45, 2.4),
    ('Asturian woods', -6.0, 43.2, 22, .4, 1.8), ('Galician oakwoods', -7.7, 42.8, 28, .3, 1.2), ('Ancares', -6.9, 42.75, 13, .4, 1),
    ('Minho woods', -8.3, 41.85, 16, .3, 1), ('Bucaco and Estrela', -7.7, 40.4, 18, .3, 1.2), ('Soria pinewoods', -2.8, 41.9, 22, .45, 1.3),
    ('Serrania de Cuenca', -1.95, 40.25, 26, .4, 1), ('Albarracin and Teruel', -1.4, 40.45, 14, .3, 1), ('Guadarrama pinewoods', -4.0, 40.85, 15, .45, 1.6),
    ('Gredos', -5.1, 40.25, 15, .3, 1.8), ('Montes de Toledo', -4.4, 39.45, 22, .3, 1.6), ('Extremadura dehesa', -6.2, 39.2, 40, .0, 1.4),
    ('Sierra de Gata', -6.6, 40.25, 13, .3, 1.4), ('Alentejo montado', -7.9, 38.6, 34, .0, 1), ('Sierra Morena', -5.0, 38.25, 34, .25, 2.6),
    ('Sierra de Aracena', -6.6, 37.95, 14, .3, 1.3), ('Cazorla and Segura', -2.9, 38.0, 18, .45, 1), ('Serrania de Ronda', -5.1, 36.7, 13, .3, 1),
    ('Monchique', -8.55, 37.3, 9, .3, 1), ('Sierra de Espadan', -0.4, 39.95, 12, .2, 1), ('Ports de Beseit', 0.3, 40.8, 11, .3, 1),
    ('Montes de Leon', -6.3, 42.4, 16, .2, 1.4), ('Sanabria', -6.6, 42.05, 12, .3, 1), ('Sierra de la Demanda', -3.2, 42.15, 14, .4, 1)],
  france=[])[AREA]
KM_PER_DEG = 111.0
HILLWOOD = dict(britain=380, iberia=1100, france=900)[AREA]
n2 = 0.6 * noise(2.5) + 0.8 * noise(7)
n3 = noise(1.5)
wood_names = []
for name, lo, la, rkm, core, asp in WOODS:
    dx = (lon - lo) * KM_PER_DEG * np.cos(np.radians(la)) / asp
    dy = (lat - la) * KM_PER_DEG
    d = np.sqrt(dx * dx + dy * dy) / rkm + 0.35 * n2
    blob = safe & (d < 1.0) & (n3 > (0.15 if core == 0 else -0.7))
    sp = blob & (np.isin(g, OPEN) | ((g == HILLS) & (ref < HILLWOOD) & (d < 0.8)))
    put(sp, SPARSE, 'woodland_sparse')
    dn = blob & (d < core) & np.isin(g, OPEN + [SPARSE]) & ~objn & (mark_d > 6)
    put(dn, DENSE, 'woodland_dense_core')
    wood_names.append([name, int(sp.sum() + dn.sum())])
rep['woods'] = wood_names
land = area & ~np.isin(g0, [rgb(64, 0, 0), rgb(128, 0, 0), rgb(196, 0, 0), rgb(0, 0, 64)])
share = lambda G, vals: round(100.0 * float(np.isin(G[land], vals).sum()) / float(land.sum()), 1)
rep['share_before'] = {n: share(g0, v) for n, v in (('forest', [DENSE, SPARSE]), ('dense', [DENSE]), ('hills', [HILLS]), ('mountains', [MOUNT, HIGHMT]))}
rep['share_after'] = {n: share(g, v) for n, v in (('forest', [DENSE, SPARSE]), ('dense', [DENSE]), ('hills', [HILLS]), ('mountains', [MOUNT, HIGHMT]))}
os.makedirs(OUT, exist_ok=True)
enc = np.stack([g & 255, (g >> 8) & 255, (g >> 16) & 255], -1).astype(np.uint8)
open(OUT + '/map_ground_types.tga', 'wb').write(gb[:goff] + enc.tobytes() + gb[goff + NW * NH * 3:])
rep['out_sha256'] = hashlib.sha256(open(OUT + '/map_ground_types.tga', 'rb').read()).hexdigest()
np.save(OUT + '/changed.npy', np.argwhere(g != g0))
json.dump(rep, open(OUT + '/DRESS.json', 'w'), indent=1)
print(json.dumps({k_: v for k_, v in rep.items() if k_ != 'woods'}, indent=1))
