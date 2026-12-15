"""Audit faction placement on live install: owner, region, settlement, rebels type, creator, lon/lat.
usage: audit.py MODDATA OUTCSV"""
import sys, re, os, csv, collections
import numpy as np
sys.path.insert(0, r'C:/Users/ian_c/Documents/DLVA/work/claude-map-dressing-20261201/tools-20261202')
import georef as gr
D, OUT = sys.argv[1:3]
B, C = D + '/world/maps/base/', D + '/world/maps/campaign/imperial_campaign/'
W, H = 3400, 1540
b = open(B + 'map_regions.tga', 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=W * H * 3).reshape(H, W, 3)
reg = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
flip = not (b[17] & 0x20)  # bottom-up if origin bit clear
txt = open(B + 'descr_regions.txt', encoding='latin-1').read().split('\n')
R = {}; i = 0
while i < len(txt):
    l = txt[i]
    if l and not l[0].isspace() and not l.startswith(';') and i + 5 < len(txt):
        j = i + 1 + ('legion' in txt[i + 1])
        m = re.fullmatch(r'\s*(\d+)\s+(\d+)\s+(\d+)\s*', txt[j + 3]) if j + 3 < len(txt) else None
        if m and all(txt[k][:1].isspace() for k in range(i + 1, j + 4)):
            name = l.strip(); s = txt[j].strip(); cr = txt[j + 1].strip(); rb = txt[j + 2].strip()
            rgb = [int(v) for v in m.groups()]
            rel = re.search(r'religions\s*\{([^}]*)\}', ' '.join(txt[i:i + 12]))
            rl = dict((k, int(v)) for k, v in re.findall(r'(\w+)\s+(\d+)', rel.group(1))) if rel else {}
            R[name] = dict(settlement=s, creator=cr, rebels=rb, col=(rgb[0] << 16) | (rgb[1] << 8) | rgb[2], rel=max(rl, key=rl.get) if rl else '')
            i = j + 4; continue
    i += 1
# settlement pixel = black pixel 4-adjacent to region colour
cities = np.argwhere(reg == 0); col2xy = {}
for y, x in cities:
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        yy, xx = y + dy, x + dx
        if 0 <= yy < H and 0 <= xx < W:
            col2xy.setdefault(int(reg[yy, xx]), (x, (y if flip else H - 1 - y)))
st = open(C + 'descr_strat.txt', encoding='latin-1').read()
cut = st.find('start of regions section'); body = st[:cut] if cut > 0 else st
rows = []; fac = None; chars = collections.Counter(); leaders = {}
for l in body.split('\n'):
    m = re.match(r'^faction\s+(\w+)', l)
    if m: fac = m.group(1); continue
    m = re.match(r'^\s*region\s+(\S+)', l)
    if m and fac:
        r = m.group(1); d = R.get(r, {}); xy = col2xy.get(d.get('col'), (None, None))
        lon = lat = ''
        if xy[0] is not None:
            lo, la = gr.from_logical(xy[0], xy[1]); lon, lat = round(float(lo), 2), round(float(la), 2)
        rows.append(dict(owner=fac, region=r, settlement=d.get('settlement', '?'), creator=d.get('creator', ''), rebels=d.get('rebels', ''), religion=d.get('rel', ''), x=xy[0], y=xy[1], lon=lon, lat=lat))
    if re.match(r'^character\s', l) and fac: chars[fac] += 1
    m = re.match(r'^character\s+([^,]+),.*\bleader\b', l)
    if m and fac: leaders[fac] = m.group(1).strip()
w = csv.DictWriter(open(OUT, 'w', newline='', encoding='utf-8'), fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
cnt = collections.Counter(r['owner'] for r in rows)
facs = re.findall(r'^faction\s+(\w+)', body, re.M)
dead = set(re.findall(r'^faction\s+(\w+)[^\n]*\n(?:[^\n]*\n){0,2}dead_until_resurrected', body, re.M))
print('settlements', len(rows), 'rebel', cnt['slave'])
for f in facs: print(f"{f:40s} sets={cnt[f]:4d} chars={chars[f]:3d} leader={leaders.get(f,'-')} {'DEAD' if f in dead else ''}")
