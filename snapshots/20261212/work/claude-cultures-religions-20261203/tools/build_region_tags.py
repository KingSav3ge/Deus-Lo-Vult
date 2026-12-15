"""One stage for the dead EDB region tags: metropolis (56 cities), nine wonder r* tags, america, desert.
Replaces stage-metropolis. Only appends tags to the resource line of LIVE descr_regions. City list comes from build_metropolis.CITIES text.
america = painted regions with the American culture groups (rcg_8/9) whose centre lies west of the Atlantic (x < 1450), so the
96 parked Central Asian regions with American names are left out; Norse Greenland is left out. desert = outside America, >= 50% of the
region's land painted sandy_desert or rocky_desert climate. usage: python tools/build_region_tags.py"""
import sys, os, re, json, hashlib, glob, numpy as np
from PIL import Image
sys.path.insert(0, 'tools'); import metropolis_survey as m
CITIES = eval(re.search(r'CITIES = (\{.*?\})\n', open('tools/build_metropolis.py', encoding='utf-8').read(), re.S)[1])
WONDER = {'London': 'rlondon1', 'Jerusalem': 'rjerusalem2', 'Constantinople': 'rconstantinople3', 'Baghdad': 'rbaghdad4', 'Mecca': 'rmekka5',
          'Venice': 'rvenecia6', 'Paris': 'rparis7', 'Cordoba': 'rcordoba8', 'Moscow': 'rmoscow10'}
REL = '/world/maps/base/descr_regions.txt'; OUT = 'stage-region-tags'; B = m.M + r'\world\maps\base'
p = m.M + REL; raw = open(p, 'rb').read(); nm = m.names(); rs = m.regions(p); st = m.strat(glob.glob(m.M + r'\world\maps\campaign\imperial_campaign\descr_strat.txt')[0])
name = {r: nm.get(c) or c for r, c, t in rs}; tags = {r: t.replace(',', ' ').split() for r, c, t in rs}
def one(n):
    h = [r for r in name if name[r] == n and r in st]; assert len(h) == 1, (n, h); return h[0]
add = {r: [] for r in name}
for g, s in CITIES.items():
    for n in s.split(): add[one(n)].append('metropolis')
for n, t in WONDER.items(): add[one(n)].append(t)
col = {}; cur = None
for l in raw.decode('latin-1').splitlines():
    l = l.split(';')[0].rstrip()
    if l and not l[0].isspace(): cur = l.strip()
    x = re.fullmatch(r'\s+(\d+)\s+(\d+)\s+(\d+)', l)
    if x and cur not in col: a = [int(v) for v in x.groups()]; col[cur] = a[0] << 16 | a[1] << 8 | a[2]
k = lambda a: a[..., 0].astype(int) << 16 | a[..., 1].astype(int) << 8 | a[..., 2]
key = k(np.array(Image.open(B + r'\map_regions.tga').convert('RGB'))); cl = np.array(Image.open(B + r'\map_climates.tga').convert('RGB'))
yy, xx = np.mgrid[0:key.shape[0], 0:key.shape[1]]; ck = k(cl[yy * 2 + 1, xx * 2 + 1]); des = (ck == (102 << 16 | 45 << 8 | 145)) | (ck == (146 << 16 | 39 << 8 | 143))
u, inv = np.unique(key, return_inverse=True); inv = inv.ravel(); n = np.bincount(inv); cx = np.bincount(inv, xx.ravel()) / n; ds = np.bincount(inv, des.ravel()) / n
ix = {int(c): i for i, c in enumerate(u)}; am = []; de = []; left = []; near = []
for r in name:
    i = ix.get(col[r])
    if i is None or r not in st: continue
    native = {'rcg_8', 'rcg_9'} & set(tags[r])
    if native and cx[i] < 1450: am.append(r); add[r].append('america')
    else:
        if native: left.append((r, name[r], int(cx[i])))
        if ds[i] >= .5: de.append(r); add[r].append('desert')
        elif ds[i] > .3: near.append((name[r], round(float(ds[i]), 2)))
L = raw.decode('latin-1').splitlines(keepends=True); cur = None; j = 0; done = 0
for q, l in enumerate(L):
    b = l.split(';')[0].rstrip()
    if not b: continue
    if not b[0].isspace(): cur, j = b.strip(), 0; continue
    if b.strip().startswith('legion'): continue
    j += 1
    if j == 5 and add[cur]:
        assert ';' not in l and not set(add[cur]) & set(tags[cur]), (cur, l)
        L[q] = l.rstrip() + ', ' + ', '.join(add[cur]) + l[len(l.rstrip()):]; done += 1
new = ''.join(L).encode('latin-1')
assert done == sum(1 for v in add.values() if v) and re.sub(rb', (metropolis|america|desert|r(london1|jerusalem2|constantinople3|baghdad4|mekka5|venecia6|paris7|cordoba8|moscow10))\b', b'', new) == raw
decl = open(m.M + r'\export_descr_buildings.txt', encoding='latin-1').read().split('hidden_resources', 1)[1].split('\n', 1)[0].split()
assert all(t in decl for v in add.values() for t in v)
os.makedirs(OUT + '/data' + os.path.dirname(REL), exist_ok=True); open(OUT + '/data' + REL, 'wb').write(new)
h = lambda b: hashlib.sha256(b).hexdigest(); json.dump({'base': {REL: h(raw)}}, open(OUT + '/BASE.json', 'w'), indent=1)
with open(OUT + '/TAGS.md', 'w', encoding='utf-8') as f:
    f.write('# Region tags\n\n## metropolis\n' + ''.join('- **%s:** %s\n' % (g, ', '.join(s.split())) for g, s in CITIES.items()))
    f.write('\n## Wonders\n' + ''.join('- %s: %s\n' % x for x in WONDER.items()))
    f.write('\n## america (%d)\n%s\n\n## desert (%d)\n%s\n' % (len(am), ', '.join(sorted(name[r] for r in am)), len(de), ', '.join(sorted(name[r] for r in de))))
print('descr_regions', h(raw)[:8], '->', h(new)[:8], 'lines', done, 'america', len(am), 'desert', len(de))
print('max tags', max(len(tags[r]) + len(add[r]) for r in name)); print('LEFT', left); print('DESERT', [name[r] for r in de]); print('NEAR', near)
import collections; print('america owners', collections.Counter(st[r]['fac'] for r in am).most_common(60))
