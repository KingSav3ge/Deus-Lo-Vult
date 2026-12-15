"""Move every coordinate in descr_strat through the warp. Characters standing west of the 110W cut follow their region to
its placeholder cell (land units) or the sea beside the placeholder band (fleets); resources, forts and watchtowers there
are dropped; duplicate towers after the squeeze are dropped. usage: convert_strat.py DATA STAGE_DATA MARKERS.json STRAT_OUT"""
import sys, os, re, json, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import warp as WP
D, O, MJ, OUT = sys.argv[1:5]; B = '/world/maps/base/'; W, H = 3400, 1750; SEAK = 0x298ce9
def rk(p):
    b = open(p, 'rb').read(); hh_ = b[14] | b[15] << 8; a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * hh_ * 3).reshape(hh_, W, 3)
    return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K0 = rk(D + B + 'map_regions.tga'); K1 = rk(O + B + 'map_regions.tga')
gone = WP.west_mask().copy(); gone[:, :WP.CROP] = True
mj = json.load(open(MJ))
dr = [l.split(';')[0].rstrip() for l in open(D + B + 'descr_regions.txt', encoding='latin-1').read().splitlines()]; dr = [l for l in dr if l.strip()]
col2reg = {}
for j in range(len(dr) - 6):
    if dr[j].startswith((' ', '\t')): continue
    o = 1 if dr[j + 1].strip().startswith('legion') else 0
    if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$', dr[j + 4 + o]):
        r, g, b_ = map(int, dr[j + 4 + o].split()); col2reg[(r << 16) | (g << 8) | b_] = dr[j].strip()
from scipy import ndimage
idx = ndimage.distance_transform_edt(np.isin(K0, [0, 0xffffff, SEAK]), return_distances=False, return_indices=True)
def region_at(x, y): return col2reg.get(int(K0[idx[0][y, x], idx[1][y, x]]))
K4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def citymap(K):
    d = {}
    for y, x in np.argwhere(K == 0):
        c = [K[y + dy, x + dx] for dy, dx in K4 if 0 <= y + dy < K.shape[0] and 0 <= x + dx < W]
        c = [v for v in c if v not in (0, 0xffffff, SEAK)]
        if c: d[max(set(c), key=c.count)] = (int(x), int(y))
    return d
c0, c1 = citymap(K0), citymap(K1)
oldcity = {v: c1[c] for c, v in c0.items() if c in c1}
slot = {}; reg2col = {v: k for k, v in col2reg.items()}; seaidx = ndimage.distance_transform_edt(K1 != SEAK, return_distances=False, return_indices=True)
def parked(x, y, naval):
    """a character whose old tile is off the new map goes to its region's new seat (regions that fell off the map now sit on the new land)"""
    r = region_at(x, y); c = reg2col.get(r); n = slot.get((r, naval), 0); slot[(r, naval)] = n + 1
    cx, cy = mj['city_pos'].get(str(c), list(mj['city_pos'].values())[0])
    if naval:
        px, py = mj['port_pos'].get(str(c), (cx, cy)); px = min(W - 1, px + 2 + n % 5); py = min(H - 1, py + n // 5)
        return int(seaidx[1][py, px]), int(seaidx[0][py, px])
    k = n + 1; return min(W - 2, max(1, cx + (k % 5 - 2) * 3)), min(H - 2, max(1, cy + (k // 5 + 1) * 3))
st = open(D + '/world/maps/campaign/imperial_campaign/descr_strat.txt', encoding='latin-1').read()
lines = st.split('\n'); out = []; stats = dict(chars=0, parked=0, res=0, res_drop=0, tow=0, tow_drop=0, dup=0, forts=0, fort_drop=0)
seen = set(); skip_char = False
for ln in lines:
    m = re.match(r'^(character\s.*?x\s+)(\d+)(,\s*y\s+)(\d+)(.*)$', ln)
    if m:
        x, y = int(m.group(2)), int(m.group(4)); stats['chars'] += 1
        naval = 'admiral' in ln
        if (x, y) in oldcity: nx, ny = oldcity[(x, y)]; stats['on_city'] = stats.get('on_city', 0) + 1
        elif gone[y, x]: nx, ny = parked(x, y, naval); stats['parked'] += 1
        else: nx, ny = WP.tile(x, y)
        out.append(f'{m.group(1)}{nx}{m.group(3)}{ny}{m.group(5)}'); continue
    m = re.match(r'^(resource\s+\w+,\s*)(\d+)(,\s*)(\d+)(.*)$', ln)
    if m:
        x, y = int(m.group(2)), int(m.group(4)); stats['res'] += 1
        if gone[y, x]: stats['res_drop'] += 1; continue
        nx, ny = WP.tile(x, y); out.append(f'{m.group(1)}{nx}{m.group(3)}{ny}{m.group(5)}'); continue
    m = re.match(r'^(watchtower\s+)(\d+)(\s+)(\d+)(.*)$', ln)
    if m:
        x, y = int(m.group(2)), int(m.group(4)); stats['tow'] += 1
        if gone[y, x]: stats['tow_drop'] += 1; continue
        nx, ny = WP.tile(x, y)
        if (nx, ny) in seen: stats['dup'] += 1; continue
        seen.add((nx, ny)); out.append(f'{m.group(1)}{nx}{m.group(3)}{ny}{m.group(5)}'); continue
    m = re.match(r'^(fort\s+)(\d+)(\s+)(\d+)(.*)$', ln)
    if m:
        x, y = int(m.group(2)), int(m.group(4)); stats['forts'] += 1
        if gone[y, x]: stats['fort_drop'] += 1; continue
        nx, ny = WP.tile(x, y)
        if (nx, ny) in seen: stats['dup'] += 1; continue
        seen.add((nx, ny)); out.append(f'{m.group(1)}{nx}{m.group(3)}{ny}{m.group(5)}'); continue
    out.append(ln)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='latin-1', newline='').write('\n'.join(out))
print(stats)
