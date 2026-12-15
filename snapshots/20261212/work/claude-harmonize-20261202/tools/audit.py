"""Whole-map consistency audit across regions, heights, ground, climates, features and strat objects.
usage: audit.py BASEDIR STRAT OUT.json
All arrays are kept bottom-up (row index = strat y)."""
import sys, json, re, collections
import numpy as np

BASE, STRAT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 3400, 1540; NW, NH = 6801, 3081

def tga(path, w, h):
    b = open(path, 'rb').read()
    assert b[2] == 2 and tuple(np.frombuffer(b[12:16], '<u2')) == (w, h) and b[16] == 24 and not (b[17] & 0x20), path
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]

def rgb(r, g, b): return (r << 16) | (g << 8) | b
SEA, PORT, CITY = rgb(41, 140, 233), rgb(255, 255, 255), 0
G = dict(low=rgb(101, 124, 0), medium=rgb(96, 160, 64), high=rgb(0, 128, 0), wild=0, dense=rgb(0, 64, 0), sparse=rgb(0, 128, 128),
         hills=rgb(128, 128, 64), mount=rgb(98, 65, 65), highmount=rgb(196, 128, 128), swamp=rgb(0, 255, 128), beach=rgb(255, 255, 255),
         ocean=rgb(64, 0, 0), deep=rgb(128, 0, 0), shallow=rgb(196, 0, 0), impass=rgb(64, 64, 64), impsea=rgb(0, 0, 64))
GN = {v: k for k, v in G.items()}
WATER_G = [G[k] for k in ('ocean', 'deep', 'shallow', 'impsea')]
ROUGH_G = [G[k] for k in ('hills', 'mount', 'highmount', 'dense', 'sparse', 'swamp')]

reg = tga(BASE + '/map_regions.tga', W, H)
feat = tga(BASE + '/map_features.tga', W, H)
gnd = tga(BASE + '/map_ground_types.tga', NW, NH)
cli = tga(BASE + '/map_climates.tga', NW, NH)
htga = tga(BASE + '/map_heights.tga', NW, NH)
hg = np.fromfile(BASE + '/map_heights.hgt', '<f4', offset=8).reshape(NH, NW)

def ctr(a): return a[1::2, 1::2][:H, :W]   # tile centre nodes
rsea = reg == SEA
hsea_c = ctr(hg) < 0
gnd_c, cli_c = ctr(gnd), ctr(cli)
gwater_c = np.isin(gnd_c, WATER_G)
river = feat != 0
RIVK = [rgb(0, 0, 255), rgb(0, 255, 255), rgb(255, 255, 255)]
riv_only = np.isin(feat, RIVK)
ports = list(zip(*np.where(reg == PORT)))     # (y, x)
cities = list(zip(*np.where(reg == CITY)))

# sectors (image rows top-down were used for stage bboxes; convert: row = H-1-y)
yy, xx = np.mgrid[0:H, 0:W]; row = H - 1 - yy
sector = np.full((H, W), '', object)
def setsec(mask, name):
    m = mask & (sector == ''); sector[m] = name
setsec((xx >= 2180) & (xx <= 2658) & (row >= 256) & (row <= 684), 'centre')
setsec(xx < 2180, 'west')
setsec((row < 256) & (xx < 2868), 'north')
setsec((row <= 684), 'east')
setsec((xx >= 2774) & (xx < 2943) & (row <= 1055), 'east')       # Egypt / Levant
setsec((xx >= 2943) & (row < 754), 'east')                        # Iraq / Persia
setsec((xx >= 3040) & (row <= 877) & ~((xx < 3359) & (row >= 754)), 'east')
setsec((xx >= 2943) & (xx <= 3359) & (row >= 754) & (row <= 1096), 'south')  # Arabia
setsec((xx > 3359) | ((xx > 3040) & (row > 1096) & (xx > 3303)), 'east')
setsec(np.ones((H, W), bool), 'south')
SECS = ['centre', 'east', 'west', 'north', 'south']

issues = collections.defaultdict(list)
def add(kind, ys, xs):
    for y, x in zip(np.atleast_1d(ys), np.atleast_1d(xs)): issues[kind].append((int(x), int(y)))

# A. sea agreement
add('regions_sea_but_heights_land', *np.where(rsea & ~hsea_c))
add('regions_land_but_heights_sea', *np.where(~rsea & hsea_c))
tsea_c = ctr(htga) == rgb(0, 0, 254)
# B. ground vs sea
add('land_tile_water_ground', *np.where(~rsea & gwater_c))
add('sea_tile_land_ground', *np.where(rsea & ~gwater_c))
# C. climate vs sea: learn the sea climate colour from open sea
seacl = collections.Counter(cli_c[rsea].tolist()).most_common(3)
landcl = collections.Counter(cli_c[~rsea].tolist())
SEA_CLI = seacl[0][0]
# (sea tiles carry ordinary land climates in this map; the game ignores climate under water)
# D. rivers
add('river_on_sea', *np.where(riv_only & rsea))
pr = np.pad(riv_only, 1)
riv_n4 = pr[2:, 1:-1] | pr[:-2, 1:-1] | pr[1:-1, 2:] | pr[1:-1, :-2]
for y, x in cities + ports:
    if riv_only[y, x]: add('river_on_marker', y, x)
for y, x in cities:
    if riv_n4[y, x]: add('river_next_to_settlement', y, x)
# E. marker rule (2 nodes) and F. dock rule, G. settlement border rule
rough = np.isin(gnd, ROUGH_G)
for y, x in cities + ports:
    ny, nx = 2 * y + 1, 2 * x + 1
    if rough[max(ny - 2, 0):ny + 3, max(nx - 2, 0):nx + 3].any(): add('rough_ground_near_marker', y, x)
def regat(y, x): return reg[y, x] if 0 <= y < H and 0 <= x < W else SEA
for y, x in ports:
    if hsea_c[y, x]: add('port_on_heights_sea', y, x)
    ok = False; touch = set()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c = regat(y + dy, x + dx)
        if c == SEA and hsea_c[y + dy, x + dx] and gnd_c[y + dy, x + dx] == G['shallow']: ok = True
        if c not in (SEA, PORT, CITY): touch.add(c)
    if not ok: add('port_no_shallow_dock', y, x)
    if len(touch) != 1: add('port_touches_%s_regions' % ('0' if not touch else 'many'), y, x)
for y, x in cities:
    own = set(regat(y + a, x + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))) - {SEA, PORT, CITY}
    if len(own) != 1: add('settlement_not_inside_one_region', y, x); continue
    o = own.pop()
    blk = reg[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3]
    if np.any(~np.isin(blk, [o, SEA, PORT, CITY])): add('settlement_within_2_of_other_region', y, x)
    if hsea_c[y, x]: add('settlement_on_heights_sea', y, x)
# H. strat objects: watchtowers, resources, characters
txt = open(STRAT, encoding='latin-1').read()
towers = [(int(a), int(b)) for a, b in re.findall(r'^\s*watchtower\s+(\d+)[ ,]+(\d+)', txt, re.M)]
for x, y in towers:
    c = regat(y, x)
    if c == SEA: add('tower_on_sea', y, x)
    elif c in (PORT, CITY): add('tower_on_marker', y, x)
    if 0 <= y < H and 0 <= x < W:
        if riv_only[y, x]: add('tower_on_river', y, x)
        if gnd_c[y, x] in (G['impass'], G['impsea']): add('tower_on_impassable', y, x)
res = [(int(a), int(b)) for a, b in re.findall(r'^\s*resource\s+\w+\s*,\s*(\d+)\s*,\s*(\d+)', txt, re.M)]
for x, y in res:
    if regat(y, x) == SEA: add('resource_on_sea', y, x)
    elif riv_only[y, x]: add('resource_on_river', y, x)
chars = [(int(a), int(b)) for a, b in re.findall(r'^\s*character\s+[^\n]*?x\s+(\d+)\s*,\s*y\s+(\d+)', txt, re.M)]
for x, y in chars:
    c = regat(y, x)
    if c == SEA: add('character_on_sea', y, x)   # admirals legitimately at sea; reported for review
    elif c not in (CITY,) and riv_only[y, x]: add('character_on_river', y, x)
# I. lakes: inland sea components not touching the map edge or the main ocean
from scipy import ndimage
lab, n = ndimage.label(rsea)
sizes = np.bincount(lab.ravel())
main = np.argsort(sizes[1:])[::-1][:1] + 1
lake = rsea & ~np.isin(lab, main)
lake_bad_h = lake & (ctr(hg) > -1)
add('lake_tile_not_lowered', *np.where(lake_bad_h))
add('lake_tile_not_shallow', *np.where(lake & (gnd_c != G['shallow']) & (gnd_c != G['impsea'])))
# forest touching lake shores (open item 5)
pl = np.pad(lake, 1)
lake_n8 = np.zeros_like(lake)
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        lake_n8 |= pl[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx]
add('forest_on_lake_shore', *np.where(lake_n8 & ~rsea & np.isin(gnd_c, [G['dense']])))
# J. heights vs ground: relief ground on flat lowland, or open ground on high peaks
hc = ctr(hg)
add('mountain_ground_below_150m', *np.where(~rsea & np.isin(gnd_c, [G['mount'], G['highmount']]) & (hc < 150)))
add('lowland_fertile_above_2500m', *np.where(~rsea & np.isin(gnd_c, [G['high'], G['medium']]) & (hc > 2500)))
# K. climate vs ground: forest in sandy desert, alpine on lowland
CL = dict(sandy_desert=rgb(102, 45, 145), rocky_desert=rgb(146, 39, 143), alpine=rgb(57, 181, 74), highland=rgb(141, 198, 63),
          tropical=rgb(0, 166, 81), coniferous=rgb(247, 148, 29), steppe=rgb(237, 28, 36))
add('dense_forest_in_sandy_desert', *np.where(~rsea & (gnd_c == G['dense']) & (cli_c == CL['sandy_desert'])))
add('alpine_climate_below_300m', *np.where(~rsea & (cli_c == CL['alpine']) & (hc < 300)))
add('swamp_above_1000m', *np.where(~rsea & (gnd_c == G['swamp']) & (hc > 1000)))
# L. coast heights: land next to sea that is far above (cliff-like) or deep sea hugging the shore
prs = np.pad(rsea, 1)
coast_land = ~rsea & (prs[2:, 1:-1] | prs[:-2, 1:-1] | prs[1:-1, 2:] | prs[1:-1, :-2])
add('coast_land_height_negative', *np.where(coast_land & (hc < 0)))

summary = {}
for kname, lst in sorted(issues.items()):
    per = collections.Counter(sector[y, x] for x, y in lst)
    summary[kname] = {'total': len(lst), **{s: per.get(s, 0) for s in SECS}}
json.dump({'base': BASE, 'strat': STRAT, 'sea_climate': '%06x' % SEA_CLI, 'sea_climate_top': [('%06x' % a, b) for a, b in seacl],
           'towers': len(towers), 'resources': len(res), 'characters': len(chars), 'ports': len(ports), 'settlements': len(cities),
           'lake_tiles': int(lake.sum()), 'summary': summary,
           'issues': {kname: lst[:4000] for kname, lst in issues.items()}}, open(OUT, 'w'), indent=1)
print('sea climate', seacl, '| towers', len(towers), 'res', len(res), 'chars', len(chars), 'ports', len(ports), 'cities', len(cities), 'lake tiles', int(lake.sum()))
print('%-36s %7s ' % ('check', 'total') + ' '.join('%7s' % s for s in SECS))
for kname, v in summary.items():
    print('%-36s %7d ' % (kname, v['total']) + ' '.join('%7d' % v[s] for s in SECS))
np.save(OUT.replace('.json', '-sector.npy'), np.searchsorted(np.array(sorted(SECS)), sector.astype(str)).astype(np.uint8))
