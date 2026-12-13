"""Rebalance starting watchtowers on a stage: drop towers in rebel land, drop the closer of any pair under 5 tiles
apart, then fill sight gaps on realm land (towers at least 9 apart, 5 from settlements, 2 from other objects).
usage: towers_balance.py STAGE_DATA LIVE_DATA"""
import sys, re, json, collections
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
O, L = sys.argv[1:3]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H, NW, NH = 3400, 1540, 6801, 3081
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
k = rd(O + B + 'map_regions.tga', W, H); feat = rd(L + B + 'map_features.tga', W, H)
gnd = rd(O + B + 'map_ground_types.tga', NW, NH)[1::2, 1::2][:H, :W]
st = open(O + C + 'descr_strat.txt', encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in st else '\n'
inv = {}
txt = open(O + B + 'descr_regions.txt', encoding='latin-1').read().split('\n')
for i, l in enumerate(txt):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*', l)
    if m:
        j = i - 1
        while txt[j].startswith(('\t', ' ')): j -= 1
        inv[(int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))] = txt[j].strip()
own = {}; fac = None
for m in re.finditer(r'^faction\s+(\w+)|^settlement\b[^{]*\{(.*?)^\}', st, re.M | re.S):
    if m.group(1): fac = m.group(1); continue
    rg = re.search(r'^\s*region\s+(\S+)', m.group(2), re.M); own[rg.group(1)] = fac
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import towers_scope
lvmap = {}
for m in re.finditer(r'^settlement\b[^{]*\{(.*?)^\}', st, re.M | re.S):
    rg = re.search(r'^\s*region\s+(\S+)', m.group(1), re.M); lv = re.search(r'^\s*level\s+(\S+)', m.group(1), re.M)
    lvmap[rg.group(1)] = lv.group(1) if lv else 'village'
realm = towers_scope.realm_mask(k, inv, own, lvmap, os.environ.get('TOWER_SCOPE', 'realm'))
if os.environ.get('RESTORE'):
    st, nback = towers_scope.restore(st, nl, open(os.environ['RESTORE'], encoding='latin-1').read(), realm, k, inv)
    print('restored', nback)
tw = [(m, int(m.group(1)), int(m.group(2))) for m in re.finditer(r'(?m)^watchtower\s+(\d+)[ ,]+(\d+)[^\r\n]*\r?\n', st)]
drop = set()
for m, x, y in tw:
    if not realm[y, x]: drop.add((x, y))
keep = [(x, y) for _, x, y in tw if (x, y) not in drop]
t = cKDTree(np.array(keep)); pairs = sorted(t.query_pairs(5.0))
for i, j in pairs:
    if keep[i] not in drop and keep[j] not in drop: drop.add(keep[j])
rebel_drop = sum(1 for _, x, y in tw if not realm[y, x]); close_drop = len(drop) - rebel_drop
for m, x, y in sorted(tw, key=lambda v: -v[0].start()):
    if (x, y) in drop: st = st[:m.start()] + st[m.end():]
# fill gaps
T = np.array([p for p in keep if p not in drop])
cities = np.argwhere(k == 0)
occ = set()
for pat in (r'^\s*resource\s+\w+\s*,\s*(\d+)\s*,\s*(\d+)', r'x\s+(\d+)\s*,\s*y\s+(\d+)', r'^\s*fort\s+(\d+)[ ,]+(\d+)'):
    occ |= {(int(a), int(b)) for a, b in re.findall(pat, st, re.M)}
om = np.zeros((H, W), bool)
for x, y in occ:
    if 0 <= y < H and 0 <= x < W: om[y, x] = True
cm = np.zeros((H, W), bool); cm[cities[:, 0], cities[:, 1]] = True
tm = np.zeros((H, W), bool); tm[T[:, 1], T[:, 0]] = True
valid = realm & (feat == 0) & ~np.isin(gnd, [0x404040, 0x000040, 0x004000, 0x624141, 0xc48080, 0xc40000, 0x800000, 0x400000]) & (ndimage.distance_transform_edt(k != 0xffffff) >= 3) & (ndimage.distance_transform_edt(~cm) >= 5) & \
        (ndimage.distance_transform_edt(~om) >= 2) & ~np.isin(k, [0, 0xffffff, 0x298ce9])
seen = (ndimage.distance_transform_edt(~tm) <= 9) | (ndimage.distance_transform_edt(~cm) <= 8)
dt = ndimage.distance_transform_edt(~tm)
added = collections.defaultdict(list)
for gy in range(4, H, 9):
    for gx in range(4, W, 9):
        blk = (slice(max(gy - 4, 0), gy + 5), slice(max(gx - 4, 0), gx + 5))
        if not (realm[blk] & ~seen[blk]).sum() >= 60: continue
        ys, xs = np.where(valid[blk] & (dt[blk] >= 12))
        if not len(ys): continue
        j = np.argmin((ys - 4) ** 2 + (xs - 4) ** 2); y, x = ys[j] + blk[0].start, xs[j] + blk[1].start
        tm[y, x] = True; added[inv[int(k[y, x])]].append((x, y))
        d_ = np.hypot(*np.mgrid[-9:10, -9:10]) <= 9
        y0, x0 = max(y - 9, 0), max(x - 9, 0); sub = seen[y0:y + 10, x0:x + 10]
        sub |= d_[y0 - (y - 9):, x0 - (x - 9):][:sub.shape[0], :sub.shape[1]]
        dsub = dt[max(y - 9, 0):y + 10, max(x - 9, 0):x + 10]
        dsub[:] = np.minimum(dsub, np.hypot(*np.mgrid[max(y - 9, 0) - y:min(y + 10, H) - y, max(x - 9, 0) - x:min(x + 10, W) - x]))
for r, lst in added.items():
    lines = ''.join('watchtower \t%d %d%s' % (x, y, nl) for x, y in lst)
    m = re.search(r'(?m)^region\s+%s\r?\n(?:(?!^region\s|^script\b).*\r?\n)*' % re.escape(r), st)
    if m: st = st[:m.start()] + m.group(0).rstrip('\r\n') + nl + lines + nl + st[m.end():].lstrip('\r\n')
    else:
        sm = list(re.finditer(r'(?m)^script\b', st))[-1]
        st = st[:sm.start()] + 'region %s%sfarming_level 0%sfamine_threat 0%s%s%s' % (r, nl, nl, nl, lines, nl) + st[sm.start():]
# drop region headers left with no watchtower/fort lines
st = re.sub(r'(?m)^region\s+\S+\r?\nfarming_level 0\r?\nfamine_threat 0\r?\n(?:\r?\n)+(?=region\s|script\b)', '', st)
open(O + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(st)
TT = np.array([(int(y), int(x)) for x, y in re.findall(r'(?m)^watchtower\s+(\d+)[ ,]+(\d+)', st)])
fm = np.zeros((H, W), bool); fm[TT[:, 0], TT[:, 1]] = True
cov = ((ndimage.distance_transform_edt(~fm) <= 9) | (ndimage.distance_transform_edt(~cm) <= 8)) & realm
rep = {'removed_in_rebel_land': rebel_drop, 'removed_too_close': close_drop, 'added_gap_fill': sum(len(v) for v in added.values()),
       'towers_now': len(TT), 'realm_sight_cover_pct': round(100 * cov.sum() / realm.sum(), 1)}
json.dump(rep, open(O + '/TOWERS.json', 'w'), indent=1); print(rep)
