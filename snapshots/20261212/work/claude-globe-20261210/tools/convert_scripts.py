"""Move the fixed map coordinates in the three scripts that hold them: breakaway spawn zones (tile boxes
[x0, x1, y0, y1]), community homeland seats ([x, y, region]) and building-reserve sites (x=, y=). Seats and sites are
settlement tiles, so they follow their settlement marker; boxes go through the warp. Seats west of the cut follow their
region to its placeholder cell. usage: convert_scripts.py LIVE_DATA STAGE_DATA GAME_SCRIPT_DIR OUT_DIR"""
import sys, os, re, numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import warp as WP
D, O, S, OUT = sys.argv[1:5]; B = '/world/maps/base/'; W, H = 3400, 1750; SEAK = 0x298ce9
def rk(p):
    b = open(p, 'rb').read(); hh_ = b[14] | b[15] << 8; a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * hh_ * 3).reshape(hh_, W, 3)
    return (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
K0, K1 = rk(D + B + 'map_regions.tga'), rk(O + B + 'map_regions.tga')
K4 = [(1, 0), (-1, 0), (0, 1), (0, -1)]
def citymap(K):
    d = {}
    for y, x in np.argwhere(K == 0):
        c = [K[y + dy, x + dx] for dy, dx in K4 if 0 <= y + dy < K.shape[0] and 0 <= x + dx < W]
        c = [v for v in c if v not in (0, 0xffffff, SEAK)]
        if c: d[max(set(c), key=c.count)] = (int(x), int(y))
    return d
c0, c1 = citymap(K0), citymap(K1); oldcity = {v: c1[c] for c, v in c0.items() if c in c1}
def seat(x, y):
    if (x, y) in oldcity: return oldcity[(x, y)]
    best = min(oldcity, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
    if (best[0] - x) ** 2 + (best[1] - y) ** 2 <= 4: return oldcity[best]
    return WP.tile(x, y)
os.makedirs(OUT, exist_ok=True); rep = []
def box(m):
    x0, x1, y0, y1 = (int(v) for v in m.groups())
    ya = max(y0, 0); P = [WP.tile(min(max(px, 0), 3399), min(max(py, 0), 1539)) for px in (x0, (x0 + x1) // 2, x1) for py in (ya, (ya + y1) // 2, y1) if not WP.GONE[min(max(py, 0), 1539), min(max(px, 0), 3399)]]
    if not P: rep.append(('box-off-map', (x0, x1, y0, y1), None)); return '[-1, -1, -1, -1]'
    n = [min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P) if y0 >= 0 else y0, max(p[1] for p in P)]
    rep.append(('box', (x0, x1, y0, y1), n)); return '[%d, %d, %d, %d]' % tuple(n)
t = open(S + '/dlva_breakaways.nut', encoding='utf-8', newline='').read()
t = re.sub(r'(?<=tiles = \[)(.*?)(?=\],\n)', lambda mm: re.sub(r'\[(-?\d+), (-?\d+), (-?\d+), (-?\d+)\]', box, mm.group(1)), t)
open(OUT + '/dlva_breakaways.nut', 'w', encoding='utf-8', newline='').write(t)
def home(m):
    x, y = int(m.group(1)), int(m.group(2)); n = seat(x, y); rep.append(('home', (x, y), n)); return 'home = [%d, %d, ' % n
t = open(S + '/dlva_community_homelands.nut', encoding='utf-8', newline='').read()
t = re.sub(r'home = \[(\d+), (\d+), ', home, t)
open(OUT + '/dlva_community_homelands.nut', 'w', encoding='utf-8', newline='').write(t)
def site(m):
    x, y = int(m.group(1)), int(m.group(2)); n = seat(x, y); rep.append(('site', (x, y), n)); return '{ x=%d, y=%d,' % n
t = open(S + '/dlva_building_reserve_pilot.nut', encoding='utf-8', newline='').read()
t = re.sub(r'\{ x=(\d+), y=(\d+),', site, t)
open(OUT + '/dlva_building_reserve_pilot.nut', 'w', encoding='utf-8', newline='').write(t)
for r in rep: print(*r)
