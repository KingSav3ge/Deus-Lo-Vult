"""Map pass: score every live region against CK3 (1178 counties), EU5 (locations), Vic3 (provinces, towns) and Imperator
(territories), re-sampled on the live map. Writes mappass/regions.csv, settlements.csv, resources.csv, summary.json.
usage: map_pass.py DATA_DIR"""
import sys, re, csv, json, collections, numpy as np
from scipy import ndimage
D = sys.argv[1]; R = '../'
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H = 3400, 1540
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
k = rd(D + B + 'map_regions.tga'); g = rd(D + B + 'map_ground_types.tga')[1::2, 1::2][:H, :W]
feat = rd(D + B + 'map_features.tga')
dr = open(D + B + 'descr_regions.txt', encoding='latin-1').read().split('\n'); col = {}; sname = {}
for i, l in enumerate(dr):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?', l)
    if m:
        j = i - 1
        while dr[j].startswith(('\t', ' ')): j -= 1
        n = dr[j].strip(); col[n] = (int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))
        ls = [x.strip() for x in dr[j + 1:i]]; sname[n] = ls[1] if ls and ls[0].startswith('legion') else (ls[0] if ls else '')
inv = {c: n for n, c in col.items()}
st = open(D + C + 'descr_strat.txt', encoding='latin-1').read()
owner = {}
for fm in re.finditer(r'(?ms)^faction\s+(\w+).*?(?=^faction\s|start of regions section|\Z)', st):
    for r in re.findall(r'(?m)^\s*region\s+(\S+)\s*$', fm.group(0)): owner[r] = fm.group(1)
level = {m.group(2): m.group(1) for m in re.finditer(r'(?ms)^settlement\b[^{]*\{\s*level\s+(\w+)\s*\r?\n\s*region\s+(\S+)', st)}
D4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
marker = {}
for y, x in np.argwhere(k == 0):
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        c = int(k[y + dy, x + dx])
        if c in inv: marker[inv[c]] = (int(x), int(y))
tiles = collections.Counter(k.ravel().tolist())
res = collections.defaultdict(list); objs = set()
for m in re.finditer(r'(?m)^resource\s+(\w+),\s*(\d+),\s*(\d+)', st):
    x, y = int(m.group(2)), int(m.group(3)); objs.add((x, y))
    if int(k[y, x]) in inv: res[inv[int(k[y, x])]].append(m.group(1))
for m in re.finditer(r'(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)', st): objs.add((int(m.group(1)), int(m.group(2))))
for m in re.finditer(r'(?m)^character\b[^\n]*?x\s+(\d+),\s*y\s+(\d+)', st): objs.add((int(m.group(1)), int(m.group(2))))
def region_at(x, y):
    x, y = int(round(float(x))), int(round(float(y)))
    if not (0 <= x < W and 0 <= y < H): return None
    c = int(k[y, x])
    if c in inv: return inv[c]
    w = k[max(0, y - 3):y + 4, max(0, x - 3):x + 4].ravel()
    w = [int(v) for v in w if int(v) in inv]
    return collections.Counter(w).most_common(1)[0][0] and inv[collections.Counter(w).most_common(1)[0][0]] if w else None
def rows(p): return list(csv.DictReader(open(R + p, encoding='utf-8')))
cnt = {s: collections.Counter() for s in ('ck3', 'eu5', 'vic3', 'ir')}
eu5_by = collections.defaultdict(list); ir_by = collections.defaultdict(list); pts = collections.defaultdict(list)
for r in rows('ck3-reference/ck3_counties_on_dlva_map.csv'):
    if r['in_dlva_frame'] != 'yes': continue
    g_ = region_at(r['dlva_x'], r['dlva_y'])
    if g_: cnt['ck3'][g_] += 1
SEA_T = {'inland_sea', 'coastal_ocean', 'ocean', 'narrows', 'lakes', 'deep_ocean'}
for r in rows('eu5-reference/eu5_locations_on_dlva_map.csv'):
    if r['in_scope'] != 'yes' or r['topography'] in SEA_T: continue
    g_ = region_at(r['dlva_x'], r['dlva_y'])
    if not g_: continue
    cnt['eu5'][g_] += 1; eu5_by[g_].append(r); pts[r['name'].lower()].append(('eu5', float(r['dlva_x']), float(r['dlva_y'])))
for r in rows('vic3-reference/vic3_provinces_on_dlva_map.csv'):
    g_ = region_at(r['dlva_x'], r['dlva_y'])
    if g_: cnt['vic3'][g_] += 1
for r in rows('vic3-reference/vic3_place_names.csv'): pts[r['name'].lower()].append(('vic3', float(r['dlva_x']), float(r['dlva_y'])))
for r in rows('imperator-reference/ir_provinces_on_dlva_map.csv'):
    g_ = region_at(r['dlva_x'], r['dlva_y'])
    if not g_: continue
    cnt['ir'][g_] += 1; ir_by[g_].append(r)
    for n in [r['name']] + [v.split('=')[-1] for v in r['variants'].split(';') if v.strip()]:
        if r['rank'] in ('city', 'metropolis', 'settlement'): pts[n.strip().lower()].append(('ir', float(r['dlva_x']), float(r['dlva_y'])))
eu5raw = {r['location']: r for r in rows('eu5-reference/eu5_locations.csv')}
# zones for medians
sys.path.insert(0, '../claude-map-dressing-20261201/tools-20261202'); import georef as gr
def zone(x, y):
    lo, la = gr.from_logical(float(x), float(y))
    if lo < -30 or lo > 170: return 'americas'
    if la >= 60: return 'north'
    if la < 18 or (la < 30 and lo < 32 and lo > -20 and la < 27): return 'africa'
    if lo >= 32 or (la < 37 and lo >= 25): return 'mideast_asia' if lo < 75 else 'asia'
    if la < 37 and lo < 25: return 'n_africa'
    return 'europe'
regs = [r for r in col if r in marker]
out = []
for r in regs:
    x, y = marker[r]; z = zone(x, y)
    out.append(dict(region=r, settlement=sname.get(r, ''), owner=owner.get(r, ''), level=level.get(r, ''), zone=z, x=x, y=y,
                    tiles=tiles.get(col[r], 0), ck3=cnt['ck3'][r], eu5=cnt['eu5'][r], vic3=cnt['vic3'][r], ir=cnt['ir'][r],
                    resources=' '.join(sorted(res[r]))))
for s in ('ck3', 'eu5', 'vic3', 'ir', 'tiles'):
    for z in {o['zone'] for o in out}:
        v = [o[s] for o in out if o['zone'] == z and o[s] > 0]
        med = float(np.median(v)) if len(v) >= 15 else 0
        for o in out:
            if o['zone'] == z: o[s + '_ratio'] = round(o[s] / med, 2) if med else ''
for o in out:
    rs = [o[s + '_ratio'] for s in ('ck3', 'eu5', 'vic3', 'ir') if o[s + '_ratio'] != '' and o[s] > 0]
    o['density'] = round(float(np.exp(np.mean(np.log(rs)))), 2) if rs else ''
    o['n_refs'] = len(rs)
    o['flag'] = ('split?' if o['density'] != '' and o['density'] >= 2.5 and o['n_refs'] >= 2 else
                 'small?' if o['density'] != '' and o['density'] <= 0.35 and o['n_refs'] >= 2 else '')
# settlements: reference town of the same name, two sources agreeing
setl = []
def norm(s): return re.sub(r'[^a-z]', '', s.lower())
pn = collections.defaultdict(list)
for n, v in pts.items(): pn[norm(n)] += v
for o in out:
    v = pn.get(norm(o['settlement']), [])
    v = [p for p in v if np.hypot(p[1] - o['x'], p[2] - o['y']) < 60]
    if not v: continue
    srcs = sorted({p[0] for p in v}); mx = float(np.median([p[1] for p in v])); my = float(np.median([p[2] for p in v]))
    spread = float(max(np.hypot(p[1] - mx, p[2] - my) for p in v))
    d = float(np.hypot(mx - o['x'], my - o['y']))
    setl.append(dict(region=o['region'], settlement=o['settlement'], owner=o['owner'], x=o['x'], y=o['y'], ref_x=round(mx, 1), ref_y=round(my, 1),
                     dist=round(d, 1), sources=' '.join(srcs), n=len(v), spread=round(spread, 1), ref_region=region_at(mx, my) or '',
                     flag='move?' if d >= 8 and len(srcs) >= 2 and spread <= 5 else ''))
# resources: durable goods the references agree on and the region lacks
MAP5 = {'iron': 'iron', 'silver': 'silver', 'goods_gold': 'gold', 'tin': 'tin', 'marble': 'marble', 'amber': 'amber', 'saltpeter': 'sulfur',
        'silk': 'silk', 'dyes': 'dyes', 'saffron': 'spices', 'incense': 'spices', 'wine': 'wine', 'ivory': 'ivory', 'sugar': 'sugar', 'cotton': 'cotton', 'coal': 'coal'}
MINES = {'iron', 'silver', 'gold', 'tin', 'marble', 'sulfur', 'amber', 'coal'}
IRMAP = {'iron': 'iron', 'precious_metals': 'silver', 'marble': 'marble', 'amber': 'amber', 'silk': 'silk', 'dye': 'dyes', 'incense': 'spices', 'spices': 'spices', 'wine': 'wine'}
BADG = {0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000}
dist_city = ndimage.distance_transform_edt(k != 0)
resout = []
for o in out:
    r = o['region']; have = set(res[r]); votes = collections.defaultdict(list)
    for e in eu5_by[r]:
        gd = eu5raw.get(e['location'], {}).get('raw_good', '')
        if gd in MAP5: votes[MAP5[gd]].append(('eu5', float(e['dlva_x']), float(e['dlva_y'])))
    for e in ir_by[r]:
        if e['trade_good'] in IRMAP: votes[IRMAP[e['trade_good']]].append(('ir', float(e['dlva_x']), float(e['dlva_y'])))
    for good, v in votes.items():
        srcs = {p[0] for p in v}
        strong = len(srcs) == 2 or len(v) >= 3
        if good in have or not strong: continue
        mx = float(np.median([p[1] for p in v])); my = float(np.median([p[2] for p in v]))
        best = None
        for rr in range(0, 12):
            for yy in range(int(my) - rr, int(my) + rr + 1):
                for xx in range(int(mx) - rr, int(mx) + rr + 1):
                    if not (0 <= xx < W and 0 <= yy < H) or k[yy, xx] != col[r] or int(g[yy, xx]) in BADG or feat[yy, xx] or dist_city[yy, xx] < 2 or (xx, yy) in objs: continue
                    dd = (xx - mx) ** 2 + (yy - my) ** 2
                    if best is None or dd < best[0]: best = (dd, xx, yy)
            if best: break
        resout.append(dict(region=r, owner=o['owner'], good=good, mine=good in MINES, votes=len(v), sources=' '.join(sorted(srcs)),
                           x=best[1] if best else '', y=best[2] if best else '', have=' '.join(sorted(have))))
def wcsv(p, L):
    if not L: return
    with open(p, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(L[0].keys())); w.writeheader(); w.writerows(L)
wcsv('mappass/regions.csv', out); wcsv('mappass/settlements.csv', setl); wcsv('mappass/resources.csv', resout)
summ = {'regions': len(out), 'split?': [o['region'] for o in sorted(out, key=lambda o: -(o['density'] or 0)) if o['flag'] == 'split?'],
        'small?': [o['region'] for o in out if o['flag'] == 'small?'], 'settlement_checks': len(setl),
        'move?': [s['settlement'] for s in setl if s['flag'] == 'move?'],
        'resource_suggestions': collections.Counter(r['good'] for r in resout), 'mine_suggestions': sum(r['mine'] for r in resout)}
json.dump(summ, open('mappass/summary.json', 'w'), indent=1, default=str)
print(json.dumps({k_: (len(v) if isinstance(v, list) else v) for k_, v in summ.items()}, default=str))
