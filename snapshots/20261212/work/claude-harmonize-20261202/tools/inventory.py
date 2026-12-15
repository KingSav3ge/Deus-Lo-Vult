"""Region inventory for the merge pass. usage: inventory.py DATA_DIR OUT.json
DATA_DIR = mod data folder."""
import sys, re, json, collections
import numpy as np
D, OUT = sys.argv[1], sys.argv[2]
B = D + '/world/maps/base/'; S = D + '/world/maps/campaign/imperial_campaign/descr_strat.txt'
W, H = 3400, 1540
def rd(p, w, h):
    b = open(p, 'rb').read(); a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
reg = rd(B + 'map_regions.tga', W, H)
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
# descr_regions
txt = open(B + 'descr_regions.txt', encoding='latin-1').read()
lines = [l.rstrip('\r') for l in txt.split('\n')]
entries = []
i = 0
while i < len(lines):
    l = lines[i]
    if l and not l.startswith((';', '\t', ' ')):
        j = i + 1; blk = []
        while j < len(lines) and lines[j].strip() and lines[j].startswith(('	', ' ')):
            blk.append(lines[j].strip()); j += 1
        leg = blk.pop(0) if blk[0].startswith('legion:') else None
        if len(blk) < 8: i = j; continue          # e.g. the 2-line Wasteland entry
        rgbv = tuple(int(v) for v in blk[3].split())
        entries.append(dict(region=l.strip(), legion=leg, settlement=blk[0], culture=blk[1], rebels=blk[2], rgb=rgbv,
                            resources=blk[4], triumph=blk[5], farm=blk[6], religions=blk[7], line=i, nlines=j - i))
        i = j
    else:
        i += 1
byname = {e['region']: e for e in entries}
key = {((e['rgb'][0] << 16) | (e['rgb'][1] << 8) | e['rgb'][2]): e['region'] for e in entries}
# pixel counts, markers, adjacency
cnt = collections.Counter(reg.ravel().tolist())
for e in entries:
    e['tiles'] = cnt.get((e['rgb'][0] << 16) | (e['rgb'][1] << 8) | e['rgb'][2], 0)
def owner_of(y, x):
    s = set()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        c = reg[y + dy, x + dx]
        if c in key: s.add(key[c])
    return s
for y, x in zip(*np.where(reg == CITY)):
    o = owner_of(y, x)
    if len(o) == 1: byname[o.pop()]['city'] = [int(x), int(y)]
for y, x in zip(*np.where(reg == PORT)):
    o = owner_of(y, x)
    if len(o) == 1: byname[o.pop()].setdefault('ports', []).append([int(x), int(y)])
adj = collections.Counter()
for a_, b_ in ((reg[:, :-1], reg[:, 1:]), (reg[:-1, :], reg[1:, :])):
    m = (a_ != b_)
    for p, q in zip(a_[m].tolist(), b_[m].tolist()):
        if p in key and q in key: adj[tuple(sorted((key[p], key[q])))] += 1
for (p, q), n in adj.items():
    byname[p].setdefault('adj', {})[q] = n; byname[q].setdefault('adj', {})[p] = n
# strat: owners and levels
st = open(S, encoding='latin-1').read()
fac = None
for m in re.finditer(r'^faction\s+(\w+)|^settlement\b[^{]*\{(.*?)^\}', st, re.M | re.S):
    if m.group(1): fac = m.group(1); continue
    body = m.group(2)
    rg = re.search(r'^\s*region\s+(\S+)', body, re.M); lv = re.search(r'^\s*level\s+(\S+)', body, re.M)
    if rg and rg.group(1) in byname:
        e = byname[rg.group(1)]; e['owner'] = fac; e['level'] = lv.group(1) if lv else None
        e['buildings'] = re.findall(r'type\s+(\S+)\s+(\S+)', body)
caps = re.findall(r'^faction\s+(\w+)', st, re.M)
json.dump({'entries': entries, 'factions': caps}, open(OUT, 'w'), indent=0)
lv = collections.Counter(e.get('level') for e in entries)
print('regions', len(entries), 'with city', sum('city' in e for e in entries), 'levels', lv)
print('owners', collections.Counter(e.get('owner') for e in entries).most_common(15))
