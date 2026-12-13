"""Adapt ground, resources, descr_regions and watchtowers to a merged stage.
usage: adapt_merge.py LIVE_DATA STAGE_DATA INVENTORY.json PLAN.json OUT_DATA
 1 ground: clearings around removed settlements/ports go back to the surrounding ground (mode of a 4-8 node ring),
   except within 2 nodes of a remaining marker
 2 resources: at most 2 of the same type per merged region (extras farthest from the city are removed)
 3 descr_regions: keeper farm level and religion shares become area-weighted averages of the merged regions
 4 watchtowers: a tower on each former settlement site in faction land with no tower or settlement within 5 tiles
Copies every stage file to OUT, then overwrites the changed ones; writes ADAPT.json."""
import sys, os, re, json, shutil, collections, hashlib
import numpy as np
from scipy import ndimage
L, S, INV, PLAN, O = sys.argv[1:6]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H, NW, NH = 3400, 1540, 6801, 3081
for root_, _, files in os.walk(S):
    for f in files:
        src = os.path.join(root_, f); dst = os.path.join(O, os.path.relpath(src, S))
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
inv = {e['region']: e for e in json.load(open(INV))['entries']}
par = {m['absorbed']: m['keeper'] for m in json.load(open(PLAN))['merges']}
def root(r):
    while r in par: r = par[r]
    return r
kids = collections.defaultdict(list)
for a in par: kids[root(a)].append(a)
def rd(p, w, h):
    b = open(p, 'rb').read(); off = 18 + b[0]
    a = np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3)
    return b, off, (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
_, _, r0 = rd(L + B + 'map_regions.tga', W, H)
_, _, r1 = rd(S + B + 'map_regions.tga', W, H)
gb, goff, g = rd(L + B + 'map_ground_types.tga', NW, NH); g0 = g.copy()
hgt = np.fromfile(L + B + 'map_heights.hgt', '<f4', offset=8, count=NW * NH).reshape(NH, NW)
rep = {}
# 1 ground
def nodes(mask):
    m = np.zeros((NH, NW), bool); m[1:2 * H:2, 1:2 * W:2] = mask; return m
removed = ((r0 == 0) | (r0 == 0xffffff)) & ~((r1 == 0) | (r1 == 0xffffff))
remain = (r1 == 0) | (r1 == 0xffffff)
dr = ndimage.distance_transform_edt(~nodes(removed)); dk = ndimage.distance_transform_edt(~nodes(remain))
WATER = [0x400000, 0x800000, 0xc40000, 0x000040]
MED = 0x60a040
target = (dr <= 6.5) & (dk > 3.0) & (g == MED)
ring = (dr >= 7) & (dr <= 11) & ~np.isin(g, WATER)
lab, n = ndimage.label(ndimage.binary_dilation(nodes(removed), iterations=11))
changed = 0
for sl_i, sl in enumerate(ndimage.find_objects(lab), 1):
    if sl is None: continue
    t = target[sl] & (lab[sl] == sl_i); rr = ring[sl] & (lab[sl] == sl_i)
    if not t.any() or not rr.any(): continue
    vals, cnts = np.unique(g[sl][rr], return_counts=True)
    mode = vals[np.argmax(cnts)]
    if mode == MED: continue
    if mode in (0x624141, 0xc48080) and float(np.median(hgt[sl][t])) < 300: mode = 0x808040   # low valley: hills, not mountains
    sub = g[sl]; sub[t] = mode; changed += int(t.sum())
lowm = target & np.isin(g, [0x624141, 0xc48080]) & (hgt < 300); g[lowm] = 0x808040
rep['ground_nodes_restored'] = changed; rep['removed_markers'] = int(removed.sum())
open(O + B + 'map_ground_types.tga', 'wb').write(gb[:goff] + np.stack([g & 255, (g >> 8) & 255, (g >> 16) & 255], -1).astype(np.uint8).tobytes() + gb[goff + NW * NH * 3:])
# 2+4 strat
st = open(S + C + 'descr_strat.txt', encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in st else '\n'
col = {((e['rgb'][0] << 16) | (e['rgb'][1] << 8) | e['rgb'][2]): r for r, e in inv.items()}
res = [(m.start(), m.end(), m.group(1), int(m.group(2)), int(m.group(3))) for m in re.finditer(r'^resource\s+(\w+)\s*,\s*(\d+)\s*,\s*(\d+)[^\r\n]*(?:\r?\n)?', st, re.M)]
grp = collections.defaultdict(list)
CAP = int(os.environ.get('RES_CAP', 1)); abund = collections.Counter()
for s0, e0, t, x, y in res: grp[(col.get(int(r1[y, x])), t)].append((s0, e0, x, y))
drop = []
for (r, t), lst in grp.items():
    if r is None or len(lst) <= CAP: continue
    cx, cy = inv[r]['city']
    lst.sort(key=lambda v: (v[2] - cx) ** 2 + (v[3] - cy) ** 2)
    drop += [(v[0], v[1], r, t, v[2], v[3]) for v in lst[CAP:]]
    abund[r] += len(lst) - CAP
for s0, e0, *_ in sorted(drop, reverse=True): st = st[:s0] + st[e0:]
rep['resources_removed'] = [[r, t, x, y] for _, _, r, t, x, y in drop]
# owners after trim
own = {}; fac = None
for m in re.finditer(r'^faction\s+(\w+)|^settlement\b[^{]*\{(.*?)^\}', st, re.M | re.S):
    if m.group(1): fac = m.group(1); continue
    rg = re.search(r'^\s*region\s+(\S+)', m.group(2), re.M)
    if rg: own[rg.group(1)] = fac
towers = [(int(a), int(b)) for a, b in re.findall(r'^\s*watchtower\s+(\d+)[ ,]+(\d+)', st, re.M)]
cities = [tuple(map(int, (x, y))) for y, x in zip(*np.where(r1 == 0))]
feat = rd(L + B + 'map_features.tga', W, H)[2]
add = collections.defaultdict(list)
for a in par:
    k = root(a)
    if own.get(k, 'slave') == 'slave': continue
    x, y = inv[a]['city']
    if feat[y, x] or r1[y, x] in (0, 0xffffff, 0x298ce9): continue
    if any((x - tx) ** 2 + (y - ty) ** 2 < 25 for tx, ty in towers + cities): continue
    towers.append((x, y)); add[k].append((x, y))
for k, lst in add.items():
    lines = ''.join('watchtower \t%d %d%s' % (x, y, nl) for x, y in lst)
    m = re.search(r'(?m)^region\s+%s\r?\n(?:(?!^region\s|^script\b).*\r?\n)*' % re.escape(k), st)
    if m:
        body = m.group(0).rstrip('\r\n') + nl
        st = st[:m.start()] + body + lines + nl + st[m.end():].lstrip('\r\n')
    else:
        sm = list(re.finditer(r'(?m)^script\b', st))[-1]
        st = st[:sm.start()] + 'region %s%sfarming_level 0%sfamine_threat 0%s%s%s' % (k, nl, nl, nl, lines, nl) + st[sm.start():]
rep['towers_added'] = sum(len(v) for v in add.values())
open(O + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(st)
# 3 descr_regions
txt = open(S + B + 'descr_regions.txt', encoding='latin-1', newline='').read(); dnl = '\r\n' if '\r\n' in txt else '\n'
lines = txt.split(dnl)
nfarm = nrel = 0
i = 0
while i < len(lines):
    l = lines[i]
    if l and not l.startswith((';', '\t', ' ')) and l.strip() in kids:
        j = i + 1
        while j < len(lines) and lines[j].strip() and lines[j].startswith(('\t', ' ')): j += 1
        k = l.strip(); grp_ = [k] + kids[k]
        wts = np.array([max(inv[r]['tiles'], 1) for r in grp_], float); wts /= wts.sum()
        off = 1 if lines[i + 1].strip().startswith('legion:') else 0
        fi = i + 1 + off + 6
        try:
            fv = [int(inv[r]['farm']) for r in grp_]
            new = int(round(float(np.dot(wts, fv))))
            if str(new) != lines[fi].strip(): lines[fi] = '\t%d' % new; nfarm += 1
        except ValueError: pass
        ri = fi + 1
        if lines[ri].strip().startswith('religions'):
            tot = collections.OrderedDict()
            rw = np.r_[0.6, 0.4 * wts[1:] / wts[1:].sum()]     # the keeper city's faith stays dominant
            for w_, r in zip(rw, grp_):
                for nm, v in re.findall(r'(\w+)\s+(\d+)', inv[r]['religions'].split('{', 1)[1]):
                    tot[nm] = tot.get(nm, 0) + w_ * int(v)
            vals = {nm: int(round(v)) for nm, v in tot.items()}
            top = max(vals, key=vals.get); vals[top] += 100 - sum(vals.values())
            newl = '\treligions { ' + ' '.join('%s %d' % (nm, vals[nm]) for nm in tot) + ' }'
            k_old = dict((a_, int(b_)) for a_, b_ in re.findall(r'(\w+)\s+(\d+)', lines[ri].split('{', 1)[1]))
            if max(vals, key=vals.get) != max(k_old, key=k_old.get): newl = lines[ri]     # never flip the keeper's majority faith
            if newl.strip() != lines[ri].strip(): lines[ri] = newl; nrel += 1
        i = j
    else: i += 1
# abundance tags: regions whose duplicate resources were folded into one point
ntag = 0; i = 0
while i < len(lines):
    l = lines[i]
    if l and not l.startswith((';', '	', ' ')) and l.strip() in abund:
        off = 1 if lines[i + 1].strip().startswith('legion:') else 0
        ri = i + 1 + off + 4
        tags = [t.strip() for t in lines[ri].split(',') if t.strip() and t.strip() != 'none']
        tags.append('rich_res_%d' % min(abund[l.strip()], 3)); lines[ri] = '	' + ', '.join(tags); ntag += 1
    i += 1
rep['abundance_tags'] = {r: min(n, 3) for r, n in abund.items()}
open(O + B + 'descr_regions.txt', 'w', encoding='latin-1', newline='').write(dnl.join(lines))
rep['farm_levels_changed'] = nfarm; rep['religions_changed'] = nrel
rep['out'] = {p: hashlib.sha256(open(O + p, 'rb').read()).hexdigest()[:8] for p in (B + 'map_ground_types.tga', B + 'descr_regions.txt', C + 'descr_strat.txt')}
json.dump(rep, open(O + '/ADAPT.json', 'w'), indent=1)
print({k: (v if not isinstance(v, list) else len(v)) for k, v in rep.items()})
