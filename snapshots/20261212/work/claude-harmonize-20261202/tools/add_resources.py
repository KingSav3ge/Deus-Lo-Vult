"""Add reference-backed strat resources (EU5 raw goods + Imperator trade goods) to regions that lack them.
Regions with no resource get their best-voted good (and a second when votes >= 3 and the region is >= 300 tiles);
regions that have resources get one missing good when it has >= 3 votes. 1180-implausible goods are filtered by area.
Spot = nearest legal tile to the reference points: own region, passable ground, no river, >= 2 tiles from a settlement,
>= 2 tiles from any other object; fish must be within 2 tiles of sea.
usage: add_resources.py DATA STRAT_IN STRAT_OUT    (DATA has world/maps/base; writes DATA/RESOURCES_ADDED.json)"""
import sys, re, csv, json, collections, numpy as np
from scipy import ndimage
D, SIN, SOUT = sys.argv[1:4]
R = 'C:/Users/ian_c/Documents/DLVA/work/'
sys.path.insert(0, R + 'claude-map-dressing-20261201/tools-20261202'); import georef as gr
B = D + '/world/maps/base/'; W, H = 3400, 1540
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
k = rd(B + 'map_regions.tga'); g = rd(B + 'map_ground_types.tga')[1::2, 1::2][:H, :W]; feat = rd(B + 'map_features.tga')
dr = open(B + 'descr_regions.txt', encoding='latin-1').read().split('\n'); col = {}
for i, l in enumerate(dr):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?', l)
    if m:
        j = i - 1
        while dr[j].startswith(('\t', ' ')): j -= 1
        col[dr[j].strip()] = (int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))
inv = {c: n for n, c in col.items()}
st = open(SIN, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in st else '\n'
have = collections.defaultdict(set); objs = []
for m in re.finditer(r'(?m)^resource\s+(\w+),\s*(\d+),\s*(\d+)', st):
    x, y = int(m.group(2)), int(m.group(3)); objs.append((x, y))
    if int(k[y, x]) in inv: have[inv[int(k[y, x])]].add(m.group(1))
for m in re.finditer(r'(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)', st): objs.append((int(m.group(1)), int(m.group(2))))
for m in re.finditer(r'(?m)^character\b[^\n]*?x\s+(\d+),\s*y\s+(\d+)', st): objs.append((int(m.group(1)), int(m.group(2))))
occ = np.zeros((H, W), bool)
for x, y in objs: occ[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = True
EU2M = dict(wheat='grain', millet='grain', maize='grain', rice='grain', legumes='grain', lumber='timber', fur='furs', fish='fish', wine='wine',
            wool='wool', cotton='cotton', fiber_crops='textiles', iron='iron', copper='tin', tin='tin', lead='tin', silver='silver',
            goods_gold='gold', marble='marble', ivory='ivory', silk='silk', sugar='sugar', dyes='dyes', saffron='dyes', alum='dyes',
            medicaments='spices', pepper='spices', cloves='spices', incense='spices', camels='camels', coal='coal', amber='amber',
            cocoa='chocolate', tobacco='tobacco', saltpeter='sulfur')
IR2M = dict(wood='timber', grain='grain', fish='fish', fur='furs', wine='wine', cloth='textiles', base_metals='tin', iron='iron',
            precious_metals='silver', marble='marble', silk='silk', spices='spices', incense='spices', dye='dyes', woad='dyes', camel='camels',
            amber='amber', elephants='elephants')
PRI = dict(gold=9, silver=8, silk=8, spices=8, ivory=7, chocolate=7, amber=7, dyes=6, wine=6, iron=6, tin=5, sugar=5, cotton=5, marble=5,
           furs=5, elephants=5, camels=4, tobacco=4, textiles=4, wool=4, coal=3, sulfur=3, fish=3, timber=2, grain=2)
def allowed(good, lon, lat):
    am = lon < -30 or lon > 170
    if am and good in ('wine', 'wool', 'sugar', 'silk', 'camels', 'elephants', 'coal', 'textiles'): return False
    if not am and good in ('chocolate', 'tobacco'): return False
    if good == 'coal': return False                       # 1180: no coal economy
    return True
def rows(p): return list(csv.DictReader(open(R + p, encoding='utf-8')))
eraw = {r['location']: r for r in rows('eu5-reference/eu5_locations.csv')}
votes = collections.defaultdict(lambda: collections.defaultdict(list))
def add_vote(x, y, good):
    xi, yi = int(round(x)), int(round(y))
    if 0 <= xi < W and 0 <= yi < H and int(k[yi, xi]) in inv: votes[inv[int(k[yi, xi])]][good].append((x, y))
for r in rows('eu5-reference/eu5_locations_on_dlva_map.csv'):
    if r['in_dlva_frame'] != 'yes': continue
    gd = EU2M.get(eraw.get(r['location'], {}).get('raw_good', ''))
    if gd: add_vote(float(r['dlva_x']), float(r['dlva_y']), gd)
for r in rows('imperator-reference/ir_provinces_on_dlva_map.csv'):
    gd = IR2M.get(r['trade_good'])
    try: x, y = float(r['dlva_x']), float(r['dlva_y'])
    except ValueError: continue
    if gd: add_vote(x, y, gd)
BADG = {0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000}
sea = k == 0x298ce9
near_sea = ndimage.binary_dilation(sea, np.ones((5, 5), bool))
dist_city = ndimage.distance_transform_edt(k != 0)
tiles = collections.Counter(k.ravel().tolist())
def spot(r, pts, good):
    mx = float(np.median([p[0] for p in pts])); my = float(np.median([p[1] for p in pts]))
    for rr in range(0, 25):
        best = None
        for yy in range(int(my) - rr, int(my) + rr + 1):
            for xx in range(int(mx) - rr, int(mx) + rr + 1):
                if not (0 <= xx < W and 0 <= yy < H) or k[yy, xx] != col[r] or int(g[yy, xx]) in BADG or feat[yy, xx] or dist_city[yy, xx] < 2 or occ[yy, xx]: continue
                if good == 'fish' and not near_sea[yy, xx]: continue
                dd = (xx - mx) ** 2 + (yy - my) ** 2
                if best is None or dd < best[0]: best = (dd, xx, yy)
        if best: return best[1], best[2]
added = []
for r in sorted(votes):
    lon, lat = gr.from_logical(*np.median(np.array([p for v in votes[r].values() for p in v]), axis=0))
    cand = sorted(((len(v), PRI.get(gd, 1), gd) for gd, v in votes[r].items() if gd not in have[r] and allowed(gd, float(lon), float(lat))), reverse=True)
    if not cand: continue
    if not have[r]:
        pick = [cand[0]] + ([c for c in cand[1:] if c[0] >= 3][:1] if tiles[col[r]] >= 300 else [])
    else:
        pick = [c for c in cand if c[0] >= 3][:1]
    for n_, _, gd in pick:
        s = spot(r, votes[r][gd], gd)
        if not s: continue
        x, y = s; occ[max(0, y - 2):y + 3, max(0, x - 2):x + 3] = True
        added.append([r, gd, x, y, n_])
last = list(re.finditer(r'(?m)^resource\s+\w+,\s*\d+,\s*\d+[^\n]*\n', st))[-1]
st = st[:last.end()] + ''.join('resource %s, %d, %d%s' % (gd, x, y, nl) for r, gd, x, y, _ in added) + st[last.end():]
open(SOUT, 'w', encoding='latin-1', newline='').write(st)
json.dump(added, open(D + '/RESOURCES_ADDED.json', 'w'), indent=0)
left = sum(1 for n in col if not have[n] and not any(a[0] == n for a in added))
print('added', len(added), dict(collections.Counter(a[1] for a in added).most_common()), 'regions still without resources', left)
