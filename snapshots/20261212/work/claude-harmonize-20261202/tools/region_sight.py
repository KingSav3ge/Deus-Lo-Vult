"""Per-region sight check and fill: every settled region should see most of its own land and its land borders
with its own towers + settlement. usage: region_sight.py STAGE_DATA LIVE_DATA [--fill] [--own 0.75] [--border 0.85]"""
import sys, re, os, json, collections
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import towers_scope
O, L = sys.argv[1:3]; FILL = '--fill' in sys.argv
def opt(n, d): return float(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
TOWN, TBORD = opt('--own', 0.75), opt('--border', 0.85)
ONLY = set(open(sys.argv[sys.argv.index('--only') + 1]).read().split()) if '--only' in sys.argv else None
SPACE = opt('--space', 8)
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
rcol = {v: c for c, v in inv.items()}
settled = set(re.findall(r'^\s*region\s+(\S+)', st[:st.find('start of regions section')], re.M))
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
occ = set()
for pat in (r'^\s*resource\s+\w+\s*,\s*(\d+)\s*,\s*(\d+)', r'x\s+(\d+)\s*,\s*y\s+(\d+)', r'^\s*fort\s+(\d+)[ ,]+(\d+)'):
    occ |= {(int(a), int(b)) for a, b in re.findall(pat, st, re.M)}
om = np.zeros((H, W), bool)
for x, y in occ:
    if 0 <= y < H and 0 <= x < W: om[y, x] = True
cities = np.argwhere(k == CITY); cm = np.zeros((H, W), bool); cm[cities[:, 0], cities[:, 1]] = True
valid_all = (feat == 0) & ~np.isin(gnd, [0x404040, 0x000040, 0x004000, 0x624141, 0xc48080, 0xc40000, 0x800000, 0x400000]) & (ndimage.distance_transform_edt(k != 0xffffff) >= 3) & (ndimage.distance_transform_edt(~cm) >= 5) & \
            (ndimage.distance_transform_edt(~om) >= 2) & ~np.isin(k, [CITY, PORT, SEA])
# land borders: land tiles 4-adjacent to another land region
land = ~np.isin(k, [SEA, PORT, CITY])
own_of = {}; fac = None
for m in re.finditer(r'^faction\s+(\w+)|^settlement\b[^{]*\{(.*?)^\}', st, re.M | re.S):
    if m.group(1): fac = m.group(1); continue
    rg = re.search(r'^\s*region\s+(\S+)', m.group(2), re.M); own_of[rg.group(1)] = fac
okey = np.zeros((H, W), np.int32)
fid = {f: i + 1 for i, f in enumerate(sorted(set(own_of.values())))}
for c, r in inv.items():
    if r in own_of: okey[k == c] = fid[own_of[r]]
bord = np.zeros((H, W), bool)
for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    sh = np.roll(np.roll(okey, dy, 0), dx, 1)
    bord |= (okey > 0) & (sh > 0) & (sh != okey)          # frontier with another owner
DISC = np.hypot(*np.mgrid[-9:10, -9:10]) <= 9
def towers(s): return [(int(a), int(b)) for a, b in re.findall(r'(?m)^watchtower\s+(\d+)[ ,]+(\d+)', s)]
T = towers(st); tm = np.zeros((H, W), bool)
for x, y in T: tm[y, x] = True
# per-region own sight: own towers (in region) + own settlement
regmask_cache = {}
objs = ndimage.find_objects(np.searchsorted(np.unique(k), k) + 1)
uk = np.unique(k)
rep = []; added = collections.defaultdict(list)
for idx, c in enumerate(uk):
    r = inv.get(int(c))
    if r not in settled: continue
    if ONLY and r not in ONLY: continue
    sl = objs[idx]
    if sl is None: continue
    y0, y1 = max(sl[0].start - 10, 0), min(sl[0].stop + 10, H); x0, x1 = max(sl[1].start - 10, 0), min(sl[1].stop + 10, W)
    rm = k[y0:y1, x0:x1] == c
    own_pts = (tm[y0:y1, x0:x1] & rm) | (cm[y0:y1, x0:x1] & ndimage.binary_dilation(rm))
    def cover(pts):
        if not pts.any(): return np.zeros_like(rm)
        return ndimage.distance_transform_edt(~pts) <= 9
    cv = cover(own_pts)
    rb = bord[y0:y1, x0:x1] & rm
    area, nb = rm.sum(), rb.sum()
    f_own = (cv & rm).sum() / max(area, 1); f_b = (cv & rb).sum() / max(nb, 1)
    before = (f_own, f_b)
    if FILL:
        val = valid_all[y0:y1, x0:x1] & rm
        tloc = tm[y0:y1, x0:x1]
        dt = ndimage.distance_transform_edt(~tloc) if tloc.any() else np.full(rm.shape, 99.0)
        cap = int(np.ceil(area / float(opt('--per', 300))))
        for _ in range(cap):
            if f_own >= TOWN and (nb == 0 or f_b >= TBORD): break
            need = (rb & ~cv) if (nb and f_b < TBORD) else (rm & ~cv)
            if f_b >= TBORD or not nb: pass
            elif not (val & (dt >= SPACE) & (ndimage.distance_transform_edt(~need) <= 9)).any(): need = rm & ~cv  # frontier out of reach: fill own land
            if not need.any(): break
            # candidate maximising newly seen needed tiles, 8+ tiles from any tower
            cand = val & (dt >= SPACE)
            if not cand.any(): break
            gain = ndimage.convolve(need.astype(np.float32), DISC.astype(np.float32), mode='constant')
            gain[~cand] = -1
            if gain.max() <= 0 and f_own < TOWN:          # frontier seen as far as it can be: fill own land
                need = rm & ~cv; gain = ndimage.convolve(need.astype(np.float32), DISC.astype(np.float32), mode='constant'); gain[~cand] = -1
            j = np.unravel_index(np.argmax(gain), gain.shape)
            if gain[j] <= (0 if need.sum() <= 6 else 3): break   # short frontiers: any gain counts
            yy, xx = j; own_pts[yy, xx] = True; tloc[yy, xx] = True
            dt = np.minimum(dt, np.hypot(*np.mgrid[-yy:rm.shape[0] - yy, -xx:rm.shape[1] - xx]))
            cv = cover(own_pts); f_own = (cv & rm).sum() / area; f_b = (cv & rb).sum() / max(nb, 1)
            added[r].append((xx + x0, yy + y0)); tm[yy + y0, xx + x0] = True
    rep.append((r, int(area), round(before[0], 2), round(before[1], 2) if nb else 1.0, round(f_own, 2), round(f_b, 2) if nb else 1.0))
for r, pts in added.items(): st = towers_scope.add_lines(st, nl, r, pts)
if FILL: open(O + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(st)
a = np.array([[x[2], x[3], x[4], x[5]] for x in rep])
print('regions', len(rep), '| before: own<%.2f %d, border<%.2f %d | after: own %d, border %d | added %d, towers now %d' % (
    TOWN, (a[:, 0] < TOWN).sum(), TBORD, (a[:, 1] < TBORD).sum(), (a[:, 2] < TOWN).sum(), (a[:, 3] < TBORD).sum(),
    sum(len(v) for v in added.values()), len(towers(st))))
print('median own %.2f -> %.2f, border %.2f -> %.2f' % tuple(np.median(a, 0)[[0, 2, 1, 3]]))
json.dump(rep, open(O + '/REGION-SIGHT.json', 'w'))
