"""Place supplement resources (one per type per region) and historic forts on a stage, by lon/lat.
usage: place_extras.py STAGE_DATA LIVE_DATA RESOURCES.txt FORTS.txt
Writes the stage descr_strat in place and STAGE_DATA/EXTRAS.json."""
import sys, re, json, collections, os
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'claude-map-dressing-20261201', 'tools-20261202'))
import georef as gr
O, L, RES, FORTS = sys.argv[1:5]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H, NW, NH = 3400, 1540, 6801, 3081
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
reg = rd(O + B + 'map_regions.tga', W, H); feat = rd(L + B + 'map_features.tga', W, H)
gnd = rd(O + B + 'map_ground_types.tga', NW, NH)[1::2, 1::2][:H, :W]
hgt = np.fromfile(L + B + 'map_heights.hgt', '<f4', offset=8, count=NW * NH).reshape(NH, NW)[1::2, 1::2][:H, :W]
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
st = open(O + C + 'descr_strat.txt', encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in st else '\n'
occ = set()
for pat in (r'^\s*watchtower\s+(\d+)[ ,]+(\d+)', r'^\s*resource\s+\w+\s*,\s*(\d+)\s*,\s*(\d+)', r'x\s+(\d+)\s*,\s*y\s+(\d+)', r'^\s*fort\s+(\d+)[ ,]+(\d+)'):
    occ |= {(int(a), int(b)) for a, b in re.findall(pat, st, re.M)}
cities = np.argwhere(reg == CITY)
dcity = np.full((H, W), 99, np.int32)
for y, x in cities: dcity[max(y - 6, 0):y + 7, max(x - 6, 0):x + 7] = np.minimum(dcity[max(y - 6, 0):y + 7, max(x - 6, 0):x + 7], 6)
from scipy import ndimage
cm = np.zeros((H, W), bool); cm[cities[:, 0], cities[:, 1]] = True
dcity = ndimage.distance_transform_edt(~cm)
mk = (reg == CITY) | (reg == PORT)
bad = (reg == SEA) | mk | (feat != 0) | np.isin(gnd, [0x404040, 0x000040]) | (hgt < 0)
inv = {}
txt = open(O + B + 'descr_regions.txt', encoding='latin-1').read().split('\n')
for i, l in enumerate(txt):
    m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*', l)
    if m:
        j = i - 1
        while txt[j].startswith(('\t', ' ')): j -= 1
        inv[(int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))] = txt[j].strip()
settled = set(re.findall(r'^\s*region\s+(\S+)', st[:st.find('start of regions section')], re.M))
def spot(lon, lat, mind, stay_region=True):
    x, y = gr.to_logical(lon, lat); x, y = int(round(float(x))), int(round(float(y)))
    if not (0 <= x < W and 0 <= y < H): return None, 'off map'
    r0 = reg[y, x]
    if r0 in (SEA, PORT, CITY):
        for rad in range(1, 7):
            ys, xs = np.mgrid[max(y - rad, 0):y + rad + 1, max(x - rad, 0):x + rad + 1]
            ok = ~np.isin(reg[ys, xs], [SEA, PORT, CITY])
            if ok.any():
                d = (ys - y) ** 2 + (xs - x) ** 2; d[~ok] = 10 ** 6; j = np.unravel_index(np.argmin(d), d.shape)
                r0 = reg[ys[j], xs[j]]; break
        else: return None, 'no land near'
    if inv.get(int(r0)) not in settled: return None, 'region has no settlement'
    best = None
    for rad in range(0, 9):
        for dy in range(-rad, rad + 1):
            for dx in range(-rad, rad + 1):
                if max(abs(dx), abs(dy)) != rad: continue
                X, Y = x + dx, y + dy
                if not (0 <= X < W and 0 <= Y < H) or bad[Y, X] or reg[Y, X] != r0 or (X, Y) in occ: continue
                if dcity[Y, X] < mind: continue
                if any((X + a) * 0 + ((X + a, Y + b) in occ) for a in (-1, 0, 1) for b in (-1, 0, 1)): continue
                d = dx * dx + dy * dy
                if best is None or d < best[0]: best = (d, X, Y)
        if best: break
    if not best: return None, 'no free tile'
    return (best[1], best[2], inv.get(int(r0))), None
# existing types per region
have = collections.defaultdict(set)
for t, x, y in re.findall(r'^\s*resource\s+(\w+)\s*,\s*(\d+)\s*,\s*(\d+)', st, re.M):
    have[inv.get(int(reg[int(y), int(x)]))].add(t)
added, skipped = [], []
lines = []
for l in open(RES, encoding='utf-8'):
    if not l.strip() or l.startswith('#'): continue
    t, lo, la, site = l.strip().split('|')
    p, why = spot(float(lo), float(la), 2)
    if not p: skipped.append([t, site, why]); continue
    x, y, r = p
    if t in have[r]: skipped.append([t, site, 'region already has ' + t]); continue
    have[r].add(t); occ.add((x, y)); added.append([t, site, r, x, y]); lines.append('resource %s, %d, %d' % (t, x, y))
last = list(re.finditer(r'(?m)^resource\s[^\r\n]*\r?\n', st))[-1]
st = st[:last.end()] + ''.join(l_ + nl for l_ in lines) + st[last.end():]
forts, fskip = [], []
for l in open(FORTS, encoding='utf-8'):
    if not l.strip() or l.startswith('#'): continue
    t, lo, la, name = l.strip().split('|')
    p, why = spot(float(lo), float(la), 3)
    if not p: fskip.append([name, why]); continue
    x, y, r = p; occ.add((x, y))
    cul = 'middle_eastern' if t.startswith('me_') else 'northern_european'
    forts.append([name, t, r, x, y])
    fl = 'fort %d %d %s culture %s' % (x, y, t, cul)
    m = re.search(r'(?m)^region\s+%s\r?\n(?:(?!^region\s|^script\b).*\r?\n)*' % re.escape(r), st)
    if m:
        st = st[:m.start()] + m.group(0).rstrip('\r\n') + nl + fl + nl + nl + st[m.end():].lstrip('\r\n')
    else:
        sm = list(re.finditer(r'(?m)^script\b', st))[-1]
        st = st[:sm.start()] + 'region %s%sfarming_level 0%sfamine_threat 0%s%s%s%s' % (r, nl, nl, nl, fl, nl, nl) + st[sm.start():]
open(O + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(st)
json.dump({'resources_added': added, 'resources_skipped': skipped, 'forts': forts, 'forts_skipped': fskip}, open(O + '/EXTRAS.json', 'w'), indent=1)
print('resources added', len(added), 'skipped', len(skipped), '| forts', len(forts), 'skipped', len(fskip))
for s in skipped: print(' skip', s)
for s in fskip: print(' fort skip', s)
