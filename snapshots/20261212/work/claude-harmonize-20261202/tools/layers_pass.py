"""Six-layer map pass: heightmap, climate, terrain (ground), region size/shape, resources, ownership.
Compares the live map against real elevation (Terrarium z6, ref_z6.npy), EU5 locations (topography, climate,
vegetation, raw goods), Imperator provinces (terrain, trade goods) and CK3 1178 realms.
usage: layers_pass.py DATA OUTDIR      writes OUTDIR/{tiles_expect.npz, regions_layers.csv, summary.json}"""
import sys, os, re, csv, json, collections, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
D, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
R = 'C:/Users/ian_c/Documents/DLVA/work/'
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H = 3400, 1540
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def rgb(r, g, b): return (r << 16) | (g << 8) | b
k = rd(D + B + 'map_regions.tga')
ctr = lambda a: a[1::2, 1::2][:H, :W]
gd = ctr(rd(D + B + 'map_ground_types.tga')); cl = ctr(rd(D + B + 'map_climates.tga'))
hm = ctr(np.fromfile(D + B + 'map_heights.hgt', '<f4', offset=8).reshape(3081, 6801))
re_ = ctr(np.load('C:/Users/ian_c/Documents/DLVA/work/claude-harmonize-20261202/reference/ref_z6.npy', mmap_mode='r'))
SEA, PORT = rgb(41, 140, 233), 0xffffff
G = dict(low=rgb(101, 124, 0), medium=rgb(96, 160, 64), high=rgb(0, 128, 0), wild=0, dense=rgb(0, 64, 0), sparse=rgb(0, 128, 128),
         hills=rgb(128, 128, 64), mount=rgb(98, 65, 65), highmount=rgb(196, 128, 128), swamp=rgb(0, 255, 128), beach=rgb(255, 255, 255),
         impass=rgb(64, 64, 64))
GN = {v: n for n, v in G.items()}
GGROUP = dict(low='open', medium='open', high='open', wild='open', beach='open', dense='forest', sparse='forest', hills='hills',
              mount='mount', highmount='mount', swamp='swamp', impass='impass')
CL = {rgb(236, 0, 140): 'mediterranean', rgb(102, 45, 145): 'sandy_desert', rgb(146, 39, 143): 'rocky_desert', rgb(237, 20, 91): 'unused1',
      rgb(237, 28, 36): 'steppe', rgb(242, 101, 34): 'temperate_deciduous_forest', rgb(247, 148, 29): 'temperate_coniferous_forest',
      rgb(255, 242, 0): 'unused2', rgb(141, 198, 63): 'highland', rgb(57, 181, 74): 'alpine', rgb(0, 166, 81): 'tropical', rgb(0, 114, 188): 'semi_arid'}
CLN = {v: k_ for k_, v in CL.items()}
# regions
dr = open(D + B + 'descr_regions.txt', encoding='latin-1').read().split('\n'); col = {}
for i, l in enumerate(dr):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?', l)
    if m:
        j = i - 1
        while dr[j].startswith(('\t', ' ')): j -= 1
        col[dr[j].strip()] = rgb(int(m.group(1)), int(m.group(2)), int(m.group(3)))
inv = {c: n for n, c in col.items()}
names = sorted(col); rid = {n: i + 1 for i, n in enumerate(names)}
lab = np.zeros((H, W), np.int32)
for n, c in col.items(): lab[k == c] = rid[n]
land = lab > 0
st = open(D + C + 'descr_strat.txt', encoding='latin-1').read()
owner = {}
for fm in re.finditer(r'(?ms)^faction\s+(\w+).*?(?=^faction\s|start of regions section|\Z)', st):
    for r in re.findall(r'(?m)^\s*region\s+(\S+)\s*$', fm.group(0)): owner[r] = fm.group(1)
marker = {}
for y, x in np.argwhere(k == 0):
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        c = int(k[y + dy, x + dx])
        if c in inv: marker[inv[c]] = (int(x), int(y))
def rows(p): return list(csv.DictReader(open(R + p, encoding='utf-8')))
# ---------- reference rasters (nearest reference point within 10 tiles, land tiles only)
SEA_T = {'inland_sea', 'coastal_ocean', 'ocean', 'narrows', 'lakes', 'deep_ocean', 'high_lakes', 'atoll', 'ocean_wasteland'}
eraw = {r['location']: r for r in rows('eu5-reference/eu5_locations.csv')}
E = [r for r in rows('eu5-reference/eu5_locations_on_dlva_map.csv') if r['in_dlva_frame'] == 'yes' and r['topography'] not in SEA_T]
ep = np.array([[float(r['dlva_x']), float(r['dlva_y'])] for r in E])
ly, lx = np.nonzero(land)
d_e, i_e = cKDTree(ep).query(np.c_[lx, ly], distance_upper_bound=10)
ok = np.isfinite(d_e)
def eattr(a):
    out = np.full((H, W), '', object); vals = np.array([eraw.get(r['location'], {}).get(a, '') if a != 'topography' else r['topography'] for r in E] + [''], object)
    out[ly, lx] = vals[np.where(ok, i_e, len(E))]; return out
etopo, eclim, eveg = eattr('topography'), eattr('climate'), eattr('vegetation')
# ---------- 1. heightmap: map height vs real elevation
m = land & np.isfinite(re_) & (re_ > -50)
hv, rv = hm[m].astype(float), np.clip(re_[m], 0, None).astype(float)
fit = np.polyfit(np.sqrt(rv), hv, 1)          # map heights compress relief: fit on sqrt(real)
pred = np.polyval(fit, np.sqrt(np.clip(re_, 0, None)))
resid = np.where(m, hm - pred, 0); sig = float(np.std(resid[m]))
corr = float(np.corrcoef(hv, rv)[0, 1])
# local noise: map minus 9x9 mean vs same for real (scaled)
def hp(a): a = a.astype(float); return a - ndimage.uniform_filter(a, 9)
hp_m = hp(np.where(land, hm, 0)); hp_r = hp(np.where(land, pred, 0))
# ---------- 2. terrain: expected group from EU5 topography / vegetation + real elevation
exp_g = np.full((H, W), '', object)
t, v = etopo, eveg
exp_g[np.isin(t, ['mountains', 'mountain_wasteland'])] = 'mount'
exp_g[np.isin(t, ['hills', 'hills_wasteland', 'mesa_wasteland'])] = 'hills'
exp_g[np.isin(t, ['wetlands', 'wetlands_wasteland'])] = 'swamp'
flat = np.isin(t, ['flatland', 'plateau', 'flatland_wasteland', 'plateau_wasteland', 'dune_wasteland', 'salt_pans'])
exp_g[flat & np.isin(v, ['forest', 'jungle'])] = 'forest'
exp_g[flat & ~np.isin(v, ['forest', 'jungle'])] = 'open'
exp_g[flat & (v == 'woods')] = 'open|forest'
gg = np.vectorize(lambda c: GGROUP.get(GN.get(c, ''), '?'))(gd)
def agree(e, g):
    return (e == g) | ((e == 'open|forest') & np.isin(g, ['open', 'forest'])) | ((e == 'hills') & (g == 'mount')) | ((e == 'mount') & (g == 'hills'))
has_e = land & (exp_g != '')
terr_ok = has_e & agree(exp_g, gg)
# ---------- 3. climate: expected from EU5 climate/vegetation/topography + real elevation
exp_c = np.full((H, W), '', object)
c_, v_ = eclim, eveg
exp_c[c_ == 'mediterranean'] = 'mediterranean'
exp_c[(c_ == 'arid') & (v_ == 'desert')] = 'sandy_desert'
exp_c[(c_ == 'arid') & (v_ != 'desert')] = 'rocky_desert'
exp_c[c_ == 'cold_arid'] = 'rocky_desert|steppe'
exp_c[c_ == 'hot_semi_arid'] = 'semi_arid'
exp_c[c_ == 'cold_semi_arid'] = 'steppe'
exp_c[c_ == 'oceanic'] = 'temperate_deciduous_forest'
exp_c[c_ == 'continental'] = 'temperate_deciduous_forest|temperate_coniferous_forest|steppe'
exp_c[(c_ == 'continental') & (v_ == 'grasslands')] = 'steppe|temperate_deciduous_forest'
exp_c[c_ == 'subpolar'] = 'temperate_coniferous_forest'
exp_c[c_ == 'arctic'] = 'alpine|temperate_coniferous_forest'
exp_c[c_ == 'tropical'] = 'tropical'
exp_c[(c_ == 'tropical') & np.isin(v_, ['sparse', 'grasslands', 'desert'])] = 'tropical|semi_arid'
exp_c[c_ == 'subtropical'] = 'tropical|temperate_deciduous_forest|mediterranean'
hi = land & (re_ > 2500); exp_c[hi & (exp_c != '')] = exp_c[hi & (exp_c != '')] + '|alpine|highland'
mid = land & (re_ > 1500) & (re_ <= 2500); exp_c[mid & (exp_c != '')] = exp_c[mid & (exp_c != '')] + '|highland'
cn = np.vectorize(lambda c: CL.get(int(c), '?'))(cl)
has_c = land & (exp_c != '')
clim_ok = np.zeros((H, W), bool)
for y, x in zip(*np.nonzero(has_c)): clim_ok[y, x] = cn[y, x] in exp_c[y, x].split('|')
# ---------- 4. region shape
objs = ndimage.find_objects(lab)
shape = {}
for n in names:
    i = rid[n]; sl = objs[i - 1]
    if sl is None: continue
    mm = lab[sl] == i; L, npc = ndimage.label(mm); sizes = np.bincount(L.ravel())[1:]
    area = int(mm.sum()); per = int((mm ^ ndimage.binary_erosion(mm)).sum())
    bh, bw = mm.shape
    shape[n] = dict(tiles=area, pieces=int(npc), main_share=round(float(sizes.max() / area), 3),
                    compact=round(4 * np.pi * area / max(per, 1) ** 2, 3), elong=round(max(bh, bw) / max(1, min(bh, bw)), 2))
# ---------- 5. resources: live vs reference goods
EU2M = dict(wheat='grain', millet='grain', maize='grain', rice='grain', legumes='grain', lumber='timber', fur='furs', fish='fish', wine='wine',
            wool='wool', cotton='cotton', fiber_crops='textiles', iron='iron', copper='tin', tin='tin', lead='tin', silver='silver',
            goods_gold='gold', marble='marble', ivory='ivory', silk='silk', sugar='sugar', dyes='dyes', saffron='dyes', alum='dyes',
            medicaments='spices', pepper='spices', cloves='spices', incense='spices', camels='camels', coal='coal', amber='amber',
            cocoa='chocolate', tobacco='tobacco', sulfur='sulfur')
IR2M = dict(wood='timber', grain='grain', fish='fish', fur='furs', wine='wine', cloth='textiles', base_metals='tin', iron='iron',
            precious_metals='silver', marble='marble', silk='silk', spices='spices', incense='spices', dye='dyes', woad='dyes', camel='camels',
            amber='amber', elephants='elephants', gems='gold')
live_res = collections.defaultdict(list)
for mt in re.finditer(r'(?m)^resource\s+(\w+),\s*(\d+),\s*(\d+)', st):
    c = int(k[int(mt.group(3)), int(mt.group(2))])
    if c in inv: live_res[inv[c]].append(mt.group(1))
ref_goods = collections.defaultdict(collections.Counter)
for r in E:
    x, y = int(round(float(r['dlva_x']))), int(round(float(r['dlva_y'])))
    if 0 <= x < W and 0 <= y < H and lab[y, x]:
        g_ = EU2M.get(eraw.get(r['location'], {}).get('raw_good', ''))
        if g_: ref_goods[names[lab[y, x] - 1]][g_] += 1
for r in rows('imperator-reference/ir_provinces_on_dlva_map.csv'):
    try: x, y = int(round(float(r['dlva_x']))), int(round(float(r['dlva_y'])))
    except ValueError: continue
    if 0 <= x < W and 0 <= y < H and lab[y, x]:
        g_ = IR2M.get(r['trade_good'])
        if g_: ref_goods[names[lab[y, x] - 1]][g_] += 1
# ---------- 6. ownership vs CK3 1178 (map CK3 top realm -> DLVA faction via its matched owners)
rv_ = rows('ck3-reference/ck3_realms_vs_dlva_factions.csv')
realm2f = {}
for r in rv_:
    f = (r['dlva_name_match'] or '').strip()
    if not f and r['dlva_owners_by_position']:
        top = r['dlva_owners_by_position'].split(';')[0].split(':')[0].strip()
        if top and top != 'slave': f = top
    if f: realm2f[r['ck3_title']] = f
ck3_at = collections.defaultdict(collections.Counter)
for r in rows('ck3-reference/ck3_counties_on_dlva_map.csv'):
    if r['in_dlva_frame'] != 'yes': continue
    x, y = int(round(float(r['dlva_x']))), int(round(float(r['dlva_y'])))
    if 0 <= x < W and 0 <= y < H and lab[y, x]: ck3_at[names[lab[y, x] - 1]][r['realm_top']] += 1
# ---------- per-region table
out = []
for n in names:
    i = rid[n]; mm = lab == i
    if n not in shape: continue
    s = shape[n]; mt_ = mm & m; he = mm & has_e; hc = mm & has_c
    rec = dict(region=n, owner=owner.get(n, ''), x=marker.get(n, ('', ''))[0], y=marker.get(n, ('', ''))[1], **s)
    rec.update(h_map=round(float(hm[mt_].mean()), 1) if mt_.any() else '', h_real=round(float(re_[mt_].mean()), 0) if mt_.any() else '',
               h_resid_z=round(float(resid[mt_].mean() / sig), 2) if mt_.any() else '',
               h_noise=round(float(np.std(hp_m[mm]) / max(1e-6, np.std(hp_r[mm]) + 5)), 2) if mm.sum() > 20 else '')
    rec.update(terr_cov=round(he.sum() / s['tiles'], 2), terr_ok=round(float(terr_ok[he].mean()), 2) if he.sum() >= 5 else '',
               terr_exp=collections.Counter(exp_g[he].tolist()).most_common(1)[0][0] if he.any() else '',
               terr_map=collections.Counter(gg[mm].tolist()).most_common(1)[0][0])
    rec.update(clim_ok=round(float(clim_ok[hc].mean()), 2) if hc.sum() >= 5 else '',
               clim_exp=collections.Counter(exp_c[hc].tolist()).most_common(1)[0][0] if hc.any() else '',
               clim_map=collections.Counter(cn[mm].tolist()).most_common(1)[0][0])
    rg = ref_goods.get(n, collections.Counter())
    rec.update(res_live=' '.join(sorted(live_res.get(n, []))), res_ref=' '.join('%s:%d' % kv for kv in rg.most_common(4)),
               res_missing=' '.join(g_ for g_, c in rg.most_common() if c >= 2 and g_ not in live_res.get(n, [])))
    ck = ck3_at.get(n)
    if ck:
        top, cnt = ck.most_common(1)[0]
        rec.update(ck3_realm=top, ck3_faction=realm2f.get(top, ''), ck3_share=round(cnt / sum(ck.values()), 2))
    out.append(rec)
keys = list(dict.fromkeys(k_ for r in out for k_ in r))
with open(OUT + '/regions_layers.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(out)
np.savez_compressed(OUT + '/tiles_expect.npz', exp_g=exp_g.astype('U12'), exp_c=exp_c.astype('U80'), terr_ok=terr_ok, clim_ok=clim_ok,
                    has_e=has_e, has_c=has_c, resid=resid.astype(np.float32))
summ = dict(height=dict(corr_map_vs_real=round(corr, 3), fit=[round(float(fit[0]), 2), round(float(fit[1]), 2)], resid_sigma=round(sig, 1),
                        land_tiles_at_or_below_0=int((land & (hm <= 0)).sum())),
            terrain=dict(coverage=round(float(has_e.sum() / land.sum()), 3), agree=round(float(terr_ok[has_e].mean()), 3),
                         confusion={f'{a}->{b}': int(c) for (a, b), c in collections.Counter(zip(exp_g[has_e].tolist(), gg[has_e].tolist())).most_common(25)}),
            climate=dict(coverage=round(float(has_c.sum() / land.sum()), 3), agree=round(float(clim_ok[has_c].mean()), 3),
                         confusion={f'{a}->{b}': int(c) for (a, b), c in collections.Counter(zip(eclim[has_c].tolist(), cn[has_c].tolist())).most_common(40)}),
            ground_mix={GN.get(c, hex(c)): int(n_) for c, n_ in collections.Counter(gd[land].tolist()).most_common()},
            climate_mix={CL.get(c, hex(c)): int(n_) for c, n_ in collections.Counter(cl[land].tolist()).most_common()})
json.dump(summ, open(OUT + '/summary.json', 'w'), indent=1); print(json.dumps(summ, indent=1)[:6000])
