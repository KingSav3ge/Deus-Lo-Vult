"""One sector of the harmonizing pass, chained on the previous sector's output.
usage: harmonize.py IN_DIR OUT_DIR SECTOR SECTOR_NPY
IN_DIR/OUT_DIR hold map_regions.tga, map_heights.hgt, map_heights.tga, map_features.tga, map_ground_types.tga,
map_climates.tga, descr_strat.txt. Only tiles/nodes inside SECTOR are changed.
Fixes:
 H1 sea tiles (regions sea) whose heights are land, or inland-sea tiles above -1: their 3x3 nodes go to min(h,-20)
    (heights tga node set to the sea pixel), ground under them to shallow water, as the lakes stage did.
 H2 forest on inland-water shores: dense within 2 nodes of inland water -> sparse; any forest within 1 node -> low.
 H3 resources standing on a river tile move to the nearest free land tile of the same region.
 H4 marker rule re-applied (no rough ground within 2 nodes of a settlement or port).
Writes OUT_DIR/CHANGES.json."""
import sys, os, re, json, shutil, hashlib
import numpy as np
from scipy import ndimage

IN, OUT, SEC, SNPY = sys.argv[1:5]
W, H = 3400, 1540; NW, NH = 6801, 3081
SECS = sorted(['centre', 'east', 'west', 'north', 'south'])
secmask = np.load(SNPY) == SECS.index(SEC)
os.makedirs(OUT, exist_ok=True)

def rd(path, w, h):
    b = open(path, 'rb').read(); off = 18 + b[0]
    a = np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3).copy()
    return b[:off], a, b[off + w * h * 3:]
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def enc(K): return np.stack([K & 255, (K >> 8) & 255, (K >> 16) & 255], -1).astype(np.uint8)
def rgb(r, g, b): return (r << 16) | (g << 8) | b
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

SEA, PORT, CITY = rgb(41, 140, 233), rgb(255, 255, 255), 0
G = dict(low=rgb(101, 124, 0), medium=rgb(96, 160, 64), dense=rgb(0, 64, 0), sparse=rgb(0, 128, 128), hills=rgb(128, 128, 64),
         mount=rgb(98, 65, 65), highmount=rgb(196, 128, 128), swamp=rgb(0, 255, 128), shallow=rgb(196, 0, 0),
         ocean=rgb(64, 0, 0), deep=rgb(128, 0, 0), impsea=rgb(0, 0, 64))
WATER = [G['ocean'], G['deep'], G['shallow'], G['impsea']]
ROUGH = [G[n] for n in ('hills', 'mount', 'highmount', 'dense', 'sparse', 'swamp')]

hr, ra, fr = rd(IN + '/map_regions.tga', W, H); reg = key(ra)
_, fa, _ = rd(IN + '/map_features.tga', W, H); feat = key(fa)
hgh, ga, gft = rd(IN + '/map_ground_types.tga', NW, NH); gnd = key(ga); gnd0 = gnd.copy()
hth, ta, tft = rd(IN + '/map_heights.tga', NW, NH)
hb = open(IN + '/map_heights.hgt', 'rb').read()
hg = np.frombuffer(hb, '<f4', offset=8, count=NW * NH).reshape(NH, NW).copy(); hg0 = hg.copy()
river = np.isin(feat, [rgb(0, 0, 255), rgb(0, 255, 255), rgb(255, 255, 255)])
rsea = reg == SEA
lab, n = ndimage.label(rsea)
sizes = np.bincount(lab.ravel()); sizes[0] = 0
main = np.argmax(sizes)
inland = rsea & (lab != main)
nodesec = np.zeros((NH, NW), bool); nodesec[:2 * H, :2 * W] = np.repeat(np.repeat(secmask, 2, 0), 2, 1)
nodesec[-1] = nodesec[-2]; nodesec[:, -1] = nodesec[:, -2]
ch = {}

# H1
hc = hg[1::2, 1::2][:H, :W]
fix = rsea & secmask & ((hc >= 0) | (inland & (hc > -1)))
ys, xs = np.where(fix)
gm = np.zeros((NH, NW), bool)
for y, x in zip(ys, xs):
    blk = hg[2 * y:2 * y + 3, 2 * x:2 * x + 3]
    np.minimum(blk, -20.0, out=blk)
    ta[2 * y:2 * y + 3, 2 * x:2 * x + 3] = (254, 0, 0)
    gm[2 * y:2 * y + 2, 2 * x:2 * x + 2] = True
gnd[gm & ~np.isin(gnd, WATER)] = G['shallow']
ch['H1_sea_tiles_lowered'] = len(ys)
ch['H1_height_nodes_changed'] = int((hg != hg0).sum())

# H2 inland-water shores (node level): water nodes of inland seas
inl_nodes = np.zeros((NH, NW), bool); inl_nodes[:2 * H, :2 * W] = np.repeat(np.repeat(inland, 2, 0), 2, 1)
inl_nodes &= np.isin(gnd, WATER)
dist = ndimage.distance_transform_edt(~inl_nodes)
rng = np.random.default_rng(11804)
nz = ndimage.uniform_filter(rng.standard_normal((NH, NW)).astype(np.float32), 9); nz /= nz.std()
t_open = 1.5 + 0.7 * nz                      # organic shore band, about 1 to 2.5 nodes wide
# big lakes (>= 40 tiles) get an open shore like the sea coast; small lakes only thin dense forest to sparse,
# so the many small shield lakes do not all get pale halos
big_t = inland & (sizes[lab] >= 40)
big_n = np.zeros((NH, NW), bool); big_n[:2 * H, :2 * W] = np.repeat(np.repeat(big_t, 2, 0), 2, 1)
dist_big = ndimage.distance_transform_edt(~(inl_nodes & big_n))
m1 = nodesec & ~inl_nodes & (dist_big <= t_open) & np.isin(gnd, [G['dense'], G['sparse']]); gnd[m1] = G['low']
m = nodesec & ~inl_nodes & (dist <= t_open + 1.0) & (gnd == G['dense']); gnd[m] = G['sparse']
ch['H2_dense_to_sparse'] = int(m.sum()); ch['H2_forest_to_open'] = int(m1.sum())

# H3 resources on rivers
txt = open(IN + '/descr_strat.txt', encoding='latin-1', newline='').read()
occupied = set()
for pat in (r'^\s*watchtower\s+(\d+)[ ,]+(\d+)', r'^\s*resource\s+\w+\s*,\s*(\d+)\s*,\s*(\d+)', r'x\s+(\d+)\s*,\s*y\s+(\d+)'):
    occupied |= {(int(a), int(b)) for a, b in re.findall(pat, txt, re.M)}
moves = []
def repl(mo):
    x, y = int(mo.group(2)), int(mo.group(3))
    if not (secmask[y, x] and river[y, x]): return mo.group(0)
    own = reg[y, x]
    for r in range(1, 6):
        cands = [(abs(dx) + abs(dy), dx, dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1)]
        for _, dx, dy in sorted(cands):
            X, Y = x + dx, y + dy
            if 0 <= X < W and 0 <= Y < H and reg[Y, X] == own and not river[Y, X] and (X, Y) not in occupied \
               and hg[2 * Y + 1, 2 * X + 1] >= 0:
                occupied.add((X, Y)); moves.append([mo.group(1).strip(), x, y, X, Y])
                return '%s, %d, %d' % (mo.group(1), X, Y)
    moves.append([mo.group(1).strip(), x, y, None, None]); return mo.group(0)
txt2 = re.sub(r'^(\s*resource\s+\w+)\s*,\s*(\d+)\s*,\s*(\d+)', repl, txt, flags=re.M)
ch['H3_resource_moves'] = moves

# H4 marker rule
mk = (reg == CITY) | (reg == PORT)
mkn = np.zeros((NH, NW), bool); mkn[1:2 * H:2, 1:2 * W:2] = mk
keep = ndimage.binary_dilation(mkn, np.ones((5, 5), bool))
bad = keep & np.isin(gnd, ROUGH) & nodesec
gnd[bad] = G['medium']; ch['H4_marker_nodes_cleared'] = int(bad.sum())

ext = ndimage.binary_dilation(nodesec, np.ones((3, 3), bool))
assert not ((gnd != gnd0) & ~ext).any() and not ((hg != hg0) & ~ext).any()
ch['ground_nodes_changed'] = int((gnd != gnd0).sum())
open(OUT + '/map_ground_types.tga', 'wb').write(hgh + enc(gnd).tobytes() + gft)
open(OUT + '/map_heights.hgt', 'wb').write(hb[:8] + hg.astype('<f4').tobytes() + hb[8 + NW * NH * 4:])
open(OUT + '/map_heights.tga', 'wb').write(hth + ta.tobytes() + tft)
open(OUT + '/descr_strat.txt', 'w', encoding='latin-1', newline='').write(txt2)
for f in ('map_regions.tga', 'map_features.tga', 'map_climates.tga', 'descr_regions.txt'):
    if os.path.abspath(IN) != os.path.abspath(OUT): shutil.copy2(IN + '/' + f, OUT + '/' + f)
ch['in'] = {f: sha(IN + '/' + f)[:8] for f in sorted(os.listdir(IN)) if f.endswith(('.tga', '.hgt', '.txt'))}
ch['out'] = {f: sha(OUT + '/' + f)[:8] for f in sorted(os.listdir(OUT)) if f.endswith(('.tga', '.hgt', '.txt'))}
json.dump(ch, open(OUT + '/CHANGES.json', 'w'), indent=1)
print(json.dumps({k: (v if k != 'H3_resource_moves' else len(v)) for k, v in ch.items()}, indent=1))
