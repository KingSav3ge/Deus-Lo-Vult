"""Un-stack armies on settlement tiles in descr_strat.

The engine fits ONE army in a settlement. Every further army whose character stands on the settlement tile logs
"trying to place an army ... into an already garrisoned settlement" and is left standing on top of the town.
The region merge (1710 -> 954 settlements) moved each absorbed settlement's garrison captain onto the survivor,
and the families batches put several relatives in their capitals, so ~700 armies stack.

Rule per settlement tile holding more than one army:
  keeper   = owner's leader > heir > other named character > captain ('general'); ties: most units, then file order.
  captains ('general', same faction as the owner, no script label) fold their units into the keeper up to the
           20-unit cap and are removed (they are unnamed garrison captains with no family record).
  everyone else (named relatives, foreign or rebel armies, captains that would overflow the cap) moves to the
           nearest free valid land tile of the same region within 6 tiles (no river, no forest/mountain/
           impassable centre node, not on a settlement/port marker, not on another character/resource/tower/fort).
Agents (spies, priests, merchants...) are untouched: they may share a settlement.

usage: fix_stacks.py LIVE_MOD_DATA OUT_DATA     (reads LIVE base maps + descr_strat; writes OUT descr_strat + report)
"""
import sys, re, json, os, collections
import numpy as np
from scipy import ndimage

L, O = sys.argv[1:3]
STRAT_IN = sys.argv[3] if len(sys.argv) > 3 else None   # optional staged strat dir to read instead of live
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H = 3400, 1750
MAXU = 20


def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    a = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
    if not (b[17] & 0x20):  # bottom-up tga: row 0 = south = strat y 0
        return a
    return a[::-1]


k = rd(L + B + 'map_regions.tga'); feat = rd(L + B + 'map_features.tga'); gn = rd(L + B + 'map_ground_types.tga')
assert k.shape == (H, W), k.shape
gc = gn[1::2, 1::2][:H, :W]
hg = np.fromfile(L + B + 'map_heights.hgt', '<f4', offset=8, count=6801 * 3501).reshape(3501, 6801)[1::2, 1::2][:H, :W]
BADG = [0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000]
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
mk = (k == CITY) | (k == PORT)
good = ~np.isin(gc, BADG) & ~mk & (k != SEA) & (feat == 0) & (hg > 0)

# region colour per settlement tile = colour of the land around the marker
setts = {(int(x), int(y)) for y, x in zip(*np.nonzero(k == CITY))}
def region_colour_at(x, y):
    c = collections.Counter()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            v = int(k[y + dy, x + dx])
            if v not in (SEA, PORT, CITY): c[v] += 1
    return c.most_common(1)[0][0] if c else None

# descr_regions: colour -> region name
reg = open(L + B + 'descr_regions.txt', encoding='latin-1').read().split('\n')
col2reg = {}
toks = [ln.split(';')[0].strip() for ln in reg]
toks = [t for t in toks if t]
for i, t in enumerate(toks):
    m = re.fullmatch(r'(\d+)\s+(\d+)\s+(\d+)', t)
    if m and i >= 4:
        # entry = name, [legion: X], settlement, culture, rebels, colour
        name = toks[i - 5] if toks[i - 4].startswith('legion') else toks[i - 4]
        r, g, b_ = map(int, m.groups())
        col2reg[(r << 16) | (g << 8) | b_] = name

sp = os.path.join(STRAT_IN + C if STRAT_IN else L + C, 'descr_strat.txt')
raw = open(sp, encoding='latin-1', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'
lines = raw.split(nl)

# owners: settlement blocks inside faction sections
reg_owner = {}
fac = None
for i, ln in enumerate(lines):
    m = re.match(r'^faction\s+([A-Za-z0-9_]+)', ln)
    if m: fac = m.group(1)
    m = re.match(r'^\s*region\s+(\S+)\s*$', ln)
    if m and fac and i > 0 and any(lines[j].strip() == 'settlement' or lines[j].strip().startswith('settlement ')
                                   for j in range(max(0, i - 4), i)):
        reg_owner[m.group(1)] = fac

tile_owner = {}
for (x, y) in setts:
    c = region_colour_at(x, y)
    tile_owner[(x, y)] = reg_owner.get(col2reg.get(c))

# character blocks
CH = re.compile(r'^character\s+(.*)$')
blocks = []
fac = None
i = 0
while i < len(lines):
    ln = lines[i]
    m = re.match(r'^faction\s+([A-Za-z0-9_]+)', ln)
    if m: fac = m.group(1)
    m = CH.match(ln)
    if m and not ln.startswith('character_record'):
        f = [s.strip() for s in m.group(1).split(',') if not s.strip().startswith('sub_faction')]
        xy = re.search(r'x\s+(\d+)\s*,\s*y\s+(\d+)', ln)
        j = i + 1
        while j < len(lines) and re.match(r'^\s*(traits|ancillaries|army|unit)\b', lines[j]):
            j += 1
        units = [t for t in range(i + 1, j) if re.match(r'^\s*unit\b', lines[t])]
        rest = f[1:]
        kind = rest[0] if rest else ''
        blocks.append(dict(start=i, end=j, fac=fac, name=f[0], kind=kind, leader='leader' in rest, heir='heir' in rest,
                           label=('label' in ln), x=int(xy.group(1)) if xy else None, y=int(xy.group(2)) if xy else None,
                           units=units, line=ln))
        i = j
        continue
    i += 1

occ = set()
for pat in (r'(?m)^\s*resource\s+\w+\s*,\s*(\d+)\s*,\s*(\d+)', r'x\s+(\d+)\s*,\s*y\s+(\d+)', r'(?m)^(?:watchtower|fort)\s+(\d+)[ ,]+(\d+)'):
    occ |= {(int(a), int(b)) for a, b in re.findall(pat, raw)}

ARMY_KINDS = ('named character', 'general')
groups = collections.defaultdict(list)
for b in blocks:
    if b['kind'] in ARMY_KINDS and b['units'] and (b['x'], b['y']) in setts:
        groups[(b['x'], b['y'])].append(b)


def prio(b, owner):
    own = 0 if b['fac'] == owner else 1
    rank = 0 if b['leader'] else 1 if b['heir'] else 2 if b['kind'] == 'named character' else 3
    return (own, rank, -len(b['units']), b['start'])


def free_tile(x, y, rad=6):
    rc = region_colour_at(x, y)
    best = None
    for r in range(1, rad + 1):
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if max(abs(dx), abs(dy)) != r: continue
                nx, ny = x + dx, y + dy
                if not (0 <= nx < W and 0 <= ny < H): continue
                if not good[ny, nx] or (nx, ny) in occ: continue
                if rc is not None and int(k[ny, nx]) != rc: continue
                d = dx * dx + dy * dy
                if best is None or d < best[0]: best = (d, nx, ny)
        if best: return best[1], best[2]
    return None


fold_into = {}   # block start -> keeper block
move_to = {}     # block start -> (x, y)
dropped_units = 0
unresolved = []
report = dict(tiles=0, folded=0, moved=0, unresolved=0, foreign_moved=0, folds=[], moves=[], foreign_removed=[])
removed = set()
# Garrison empty settlements first: an owner's settlement with no army takes one surplus captain of the same
# faction from the nearest stacked settlement (within 60 tiles) instead of that captain being folded.
garrisoned = []
empty = [(x, y) for (x, y) in setts if tile_owner.get((x, y)) and not any(b['fac'] == tile_owner[(x, y)] for b in groups.get((x, y), []))]
for (x, y) in sorted(empty):
    owner = tile_owner[(x, y)]
    best = None
    for (sx, sy), g in groups.items():
        cands = [b for b in g if b['fac'] == owner]
        if len(cands) < 2: continue
        d = (sx - x) ** 2 + (sy - y) ** 2
        if d > 60 * 60: continue
        caps = sorted([b for b in cands if b['kind'] == 'general' and not b['leader'] and not b['heir'] and not b['label']],
                      key=lambda b: (-len(b['units']), b['start']))
        if caps and (best is None or d < best[0]): best = (d, (sx, sy), caps[0])
    if best:
        _, src, b = best
        groups[src].remove(b)
        groups[(x, y)].append(b)
        move_to[b['start']] = (x, y)
        garrisoned.append([x, y, owner, b['name'], src[0], src[1]])
for (x, y), g in sorted(groups.items()):
    owner = tile_owner.get((x, y))
    # a leftover garrison captain of another faction (usually rebels) on a settlement that changed hands:
    # it would sit on top of the town. Captains are removed; named characters move off the tile.
    for b in list(g):
        if b['fac'] != owner and b['kind'] == 'general' and not b['leader'] and not b['heir'] and not b['label']:
            removed.add(b['start']); g.remove(b)
            report['foreign_removed'].append([x, y, b['fac'], b['name'], owner])
    if len(g) == 1 and g[0]['fac'] != owner:
        g.insert(0, dict(fac=owner, kind='', leader=False, heir=False, units=[], start=-1, name='(empty)'))
    if len(g) < 2: continue
    report['tiles'] += 1
    owner = tile_owner.get((x, y))
    g.sort(key=lambda b: prio(b, owner))
    keeper = g[0]
    total = len(keeper['units'])
    for b in g[1:]:
        if b['fac'] == keeper['fac'] == owner and b['kind'] == 'general' and not b['leader'] and not b['heir'] \
                and not b['label'] and total + len(b['units']) <= MAXU:
            fold_into[b['start']] = keeper
            total += len(b['units'])
            report['folded'] += 1
            report['folds'].append([x, y, b['fac'], b['name'], len(b['units']), keeper['name']])
            continue
        t = free_tile(x, y)
        if t is None:
            unresolved.append([x, y, b['fac'], b['name']])
            continue
        occ.add(t)
        move_to[b['start']] = t
        report['moved'] += 1
        if b['fac'] != owner: report['foreign_moved'] += 1
        report['moves'].append([x, y, b['fac'], b['name'], b['kind'], t[0], t[1]])
report['unresolved'] = len(unresolved)
report['garrisoned_empty'] = garrisoned
report['unresolved_list'] = unresolved

# apply
by_start = {b['start']: b for b in blocks}
extra_units = collections.defaultdict(list)
for s, kp in fold_into.items():
    extra_units[kp['start']] += [lines[t] for t in by_start[s]['units']]
out = []
i = 0
while i < len(lines):
    b = by_start.get(i)
    if b is None:
        out.append(lines[i]); i += 1; continue
    if b['start'] in fold_into or b['start'] in removed:
        i = b['end']
        while i < len(lines) and lines[i].strip() == '':  # drop the folded block's blank separator
            i += 1
        out.append('')
        continue
    blk = lines[b['start']:b['end']]
    if b['start'] in move_to:
        nx, ny = move_to[b['start']]
        blk[0] = re.sub(r'x\s+\d+\s*,\s*y\s+\d+', 'x %d, y %d' % (nx, ny), blk[0])
    if b['start'] in extra_units:
        blk += extra_units[b['start']]
    out += blk
    i = b['end']
txt = nl.join(out)
txt = re.sub('(' + re.escape(nl) + r'){3,}(?=character\t)', nl * 2, txt)
os.makedirs(O + C, exist_ok=True)
open(O + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(txt)
json.dump(report, open(os.path.join(O, '..', 'FIX-STACKS.json'), 'w'), indent=1)
print({a: v for a, v in report.items() if not isinstance(v, list)}, 'foreign captains removed', len(report['foreign_removed']), 'empty settlements garrisoned', len(garrisoned), 'still empty', len(empty) - len(garrisoned))
print('owners resolved for', sum(1 for v in tile_owner.values() if v), 'of', len(tile_owner), 'settlement tiles')
