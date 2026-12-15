"""Audit descr_strat: characters stacked on settlement tiles (only one army fits a settlement)."""
import sys, re, collections
from PIL import Image
mod = sys.argv[1]
args=[a for a in sys.argv[1:] if not a.startswith('-')]
strat = args[1] if len(args) > 1 else mod + '/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
im = Image.open(mod + '/data/world/maps/base/map_regions.tga').convert('RGB')
W, H = im.size
px = im.load()
setts = {}
for r in range(H):
    for x in range(W):
        if px[x, r] == (0, 0, 0):
            setts[(x, H - 1 - r)] = True
lines = open(strat, encoding='latin1').read().split('\n')
fac = None; chars = []
cur = None
for i, ln in enumerate(lines):
    s = ln.strip()
    m = re.match(r'faction\s+(\w+)', s)
    if m and not s.startswith('faction_'):
        fac = m.group(1)
    m = re.match(r'character\s+(.*)', s)
    if m and 'x ' in s:
        mm = re.search(r'x\s+(\d+),\s*y\s+(\d+)', s)
        ff = [t.strip() for t in m.group(1).split(',') if not t.strip().startswith('sub_faction')]
        typ = ff[1] if len(ff) > 1 else ''
        cur = dict(line=i + 1, fac=fac, name=ff[0], typ=typ,
                   x=int(mm.group(1)), y=int(mm.group(2)), units=0, text=s)
        chars.append(cur)
    elif s.startswith('unit') and cur is not None:
        cur['units'] += 1
    elif not s or s.startswith('character_record') or s.startswith('relative') or s.startswith('faction'):
        cur = None
print('map', W, H, 'settlements', len(setts), 'characters', len(chars))
on = collections.defaultdict(list)
for c in chars:
    if (c['x'], c['y']) in setts:
        on[(c['x'], c['y'])].append(c)
armies = lambda L: [c for c in L if c['units'] > 0 and c['typ'] in ('named character','general')]
multi = {k: v for k, v in on.items() if len(armies(v)) > 1}
print('settlement tiles with >1 army:', len(multi), 'extra armies:', sum(len(armies(v)) - 1 for v in multi.values()))
types = collections.Counter(c['typ'] for v in multi.values() for c in armies(v)[1:])
print('extra-army character types:', dict(types))
near = []
for c in chars:
    if (c['x'], c['y']) in setts or c['units'] == 0: continue
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if (c['x'] + dx, c['y'] + dy) in setts:
                near.append(c); break
        else: continue
        break
print('armies adjacent to (not on) a settlement:', len(near))
if '-v' in sys.argv:
    for k, v in sorted(multi.items(), key=lambda kv: -len(kv[1]))[:40]:
        print(k, [(c['fac'], c['name'], c['typ'], c['units']) for c in v])
