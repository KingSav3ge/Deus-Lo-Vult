"""Restore (un-merge) regions that the 2026-12-03 merge folded into a keeper, on top of the live files.
usage: restore_regions.py LIVE_DATA PREMERGE_BACKUP_DATA PLAN.json LIST.txt OUT_DATA
For each region X in LIST (absorbed into keeper K per PLAN):
  map_regions: tiles that were X before the merge and are K now go back to X; X's old settlement marker and
    port come back; pieces of K cut off from K's settlement join the restored region they touch most.
  map_ground_types: the pre-merge clearing around X's settlement is copied back (radius 6.5 nodes).
  descr_regions: X's pre-merge entry is inserted after K, with K's current religions line.
  lookup: rebuilt from descr_regions order.
  descr_strat: X's pre-merge settlement block is inserted after K's (under K's current owner); towers now
    standing in X are refiled under X.
Writes OUT_DATA/RESTORE.json."""
import sys, os, re, json, collections
import numpy as np
from scipy import ndimage
LV, OLD, PLAN, LIST, OUT = sys.argv[1:6]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
W, H, NW, NH = 3400, 1540, 6801, 3081
SEA, PORT, CITY = 0x298ce9, 0xffffff, 0
def rdraw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; off = 18 + b[0]
    a = np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3)
    return b, off, (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def wr(p, b, off, k):
    h, w = k.shape; a = np.zeros((h, w, 3), np.uint8)
    a[..., 0] = k & 255; a[..., 1] = (k >> 8) & 255; a[..., 2] = (k >> 16) & 255
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(b[:off] + a.tobytes() + b[off + w * h * 3:])
def rtext(p): return open(p, encoding='latin-1', newline='').read()
def blocks(txt):
    """descr_regions entries: list of (name, start, end) char spans; an entry ends at the next non-indented line."""
    out = []; lines = txt.split('\n'); pos = 0; starts = []
    for i, l in enumerate(lines):
        if l.strip() and not l.startswith((' ', '\t', ';')): starts.append((i, pos))
        pos += len(l) + 1
    for n, (i, p) in enumerate(starts):
        e = starts[n + 1][1] if n + 1 < len(starts) else len(txt)
        out.append((lines[i].strip(), p, e))
    return out
def colour(entry):
    m = re.search(r'(?m)^\s*(\d+)\s+(\d+)\s+(\d+)\s*\r?$', entry)
    return (int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3)) if m else None
want = open(LIST).read().split()
keeper = {m['absorbed']: m['keeper'] for m in json.load(open(PLAN))['merges']}
# follow chains (X absorbed into K which was absorbed into K2)
def final_keeper(x):
    k = keeper[x]
    while k in keeper: k = keeper[k]
    return k
dr_old = rtext(OLD + B + 'descr_regions.txt'); dr = rtext(LV + B + 'descr_regions.txt')
ob = {n: dr_old[s:e] for n, s, e in blocks(dr_old)}
lb = {n: (s, e) for n, s, e in blocks(dr)}
nl = '\r\n' if '\r\n' in dr else '\n'
rb, roff, k = rdraw(LV + B + 'map_regions.tga'); _, _, k0 = rdraw(OLD + B + 'map_regions.tga')
gb, goff, g = rdraw(LV + B + 'map_ground_types.tga'); _, _, g0 = rdraw(OLD + B + 'map_ground_types.tga')
_, _, feat = rdraw(LV + B + 'map_features.tga')
st = rtext(LV + C + 'descr_strat.txt'); st0 = rtext(OLD + C + 'descr_strat.txt')
snl = '\r\n' if '\r\n' in st else '\n'
used = {colour(dr[s:e]) for n, (s, e) in lb.items()}
rep = {'restored': [], 'skipped': []}
plan = []
for x in want:
    if x in lb: rep['skipped'].append([x, 'already a live region']); continue
    if x not in keeper or x not in ob: rep['skipped'].append([x, 'not in merge plan / old entries']); continue
    K = final_keeper(x)
    if K not in lb: rep['skipped'].append([x, 'keeper %s not live' % K]); continue
    cx, cK = colour(ob[x]), colour(dr[lb[K][0]:lb[K][1]])
    if cx in used: rep['skipped'].append([x, 'colour reused']); continue
    plan.append((x, K, cx, cK))
# 1. map tiles
D4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
for x, K, cx, cK in plan:
    m = (k0 == cx) & (k == cK); k[m] = cx
    # settlement marker: old black tile 4-adjacent to old X land
    oc = np.argwhere((k0 == CITY) & ndimage.binary_dilation(k0 == cx, D4))
    for y, xx in oc:
        if k[y, xx] in (cK, cx): k[y, xx] = CITY
    op = np.argwhere((k0 == PORT) & ndimage.binary_dilation(k0 == cx, D4))
    for y, xx in op:
        if k[y, xx] in (SEA, cK, cx): k[y, xx] = PORT
# 2. detached pieces: each keeper and restored region keeps only the piece holding its settlement
def city_of(c):
    reg = k == c; near = ndimage.binary_dilation(reg, D4) & (k == CITY)
    return np.argwhere(near)
fixes = []
for _ in range(3):
    changed = False
    for x, K, cx, cK in plan:
        for c in (cK, cx):
            reg = k == c
            lab, n = ndimage.label(reg, D4)
            if n <= 1: continue
            cs = city_of(c)
            keep = set()
            for y, xx in cs:
                for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    if lab[y + dy, xx + dx]: keep.add(lab[y + dy, xx + dx])
            for i in range(1, n + 1):
                if i in keep: continue
                piece = lab == i
                ring = ndimage.binary_dilation(piece, D4) & ~piece
                cand = collections.Counter(int(v) for v in k[ring] if v in {p[2] for p in plan} | {p[3] for p in plan} and v != c)
                if not cand: continue
                to = cand.most_common(1)[0][0]; k[piece] = to; changed = True
                fixes.append([c, int(piece.sum()), to])
    if not changed: break
# 3. ground clearing around restored markers, and check marker rules
yy, xx = np.mgrid[-7:8, -7:8]; disc = np.hypot(yy, xx) <= 6.5
for x, K, cx, cK in plan:
    cs = city_of(cx)
    info = {'region': x, 'keeper': K, 'tiles': int((k == cx).sum()), 'keeper_tiles_now': int((k == cK).sum())}
    if len(cs) != 1: info['problem'] = 'markers adjacent: %d' % len(cs)
    for y, x_ in cs:
        cy, cxn = 2 * y + 1, 2 * x_ + 1
        sl = (slice(cy - 7, cy + 8), slice(cxn - 7, cxn + 8))
        g[sl][disc] = g0[sl][disc]
        nb = [int(k[y + dy, x_ + dx]) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx)]
        info['marker'] = [int(x_), int(y)]
        info['river_on_marker'] = bool(feat[y, x_] != 0)
        info['touches_other_region'] = sorted({'%06x' % v for v in nb} - {'%06x' % cx, '%06x' % SEA, '%06x' % PORT, '%06x' % CITY})
    info['ports'] = int((ndimage.binary_dilation(k == cx, D4) & (k == PORT)).sum())
    rep['restored'].append(info)
rep['detached_fixes'] = fixes
# 4. descr_regions: insert after keeper with keeper's religions line
for x, K, cx, cK in sorted(plan, key=lambda p: -lb[p[1]][1]):
    s, e = blocks(dr) and [(s_, e_) for n_, s_, e_ in blocks(dr) if n_ == K][0]
    krel = re.search(r'(?m)^\s*religions\s*\{[^}]*\}', dr[s:e]).group(0)
    ent = re.sub(r'(?m)^\s*religions\s*\{[^}]*\}', lambda _m: krel, ob[x]).replace('\r\n', '\n').replace('\n', nl)
    if not ent.endswith(nl): ent += nl
    body = dr[s:e]
    if not body.endswith(nl + nl) and not body.endswith(nl): body += nl
    dr = dr[:s] + body + ent + dr[e:]
os.makedirs(OUT + B, exist_ok=True); open(OUT + B + 'descr_regions.txt', 'w', encoding='latin-1', newline='').write(dr)
# lookup in descr_regions order
names = []
for n, s, e in blocks(dr):
    ls = [l.strip() for l in dr[s:e].split('\n') if l.strip()]
    if len(ls) > 3: names += [ls[0], ls[2] if ls[1].startswith('legion') else ls[1]]
lk = rtext(LV + C + 'descr_regions_and_settlement_name_lookup.txt'); lnl = '\r\n' if '\r\n' in lk else '\n'
os.makedirs(OUT + C, exist_ok=True)
open(OUT + C + 'descr_regions_and_settlement_name_lookup.txt', 'w', encoding='latin-1', newline='').write(lnl.join(names) + lnl)
# 5. strat: settlement blocks + tower refile
SB = r'(?ms)^settlement\b[^{]*\{(?:(?!^\}).)*?^\s*region\s+%s\s*$.*?^\}[^\n]*\n'
for x, K, cx, cK in plan:
    ob_ = re.search(SB % re.escape(x), st0)
    kb = re.search(SB % re.escape(K), st)
    if not ob_ or not kb: rep['skipped'].append([x, 'settlement block missing']); continue
    blk = ob_.group(0).replace('\r\n', '\n').replace('\n', snl)
    st = st[:kb.end()] + blk + st[kb.end():]
inv = {colour(dr[s:e]): n for n, s, e in blocks(dr)}
sec = st.find('start of regions section')
pat = re.compile(r'(?m)^watchtower\s+(\d+)[ ,]+(\d+)[^\r\n]*\r?\n')
moves = collections.defaultdict(list); spans = []
restored_c = {p[2] for p in plan}
for m in pat.finditer(st, sec):
    x_, y_ = int(m.group(1)), int(m.group(2))
    if k[y_, x_] in restored_c:
        spans.append((m.start(), m.end())); moves[inv[int(k[y_, x_])]].append((x_, y_))
for s, e in reversed(spans): st = st[:s] + st[e:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import towers_scope
for r, pts in moves.items(): st = towers_scope.add_lines(st, snl, r, pts)
st = re.sub(r'(?m)^region\s+\S+\r?\nfarming_level 0\r?\nfamine_threat 0\r?\n(?:\r?\n)+(?=region\s|script\b)', '', st)
open(OUT + C + 'descr_strat.txt', 'w', encoding='latin-1', newline='').write(st)
wr(OUT + B + 'map_regions.tga', rb, roff, k); wr(OUT + B + 'map_ground_types.tga', gb, goff, g)
rep['towers_refiled'] = {r: len(v) for r, v in moves.items()}
json.dump(rep, open(OUT + '/RESTORE.json', 'w'), indent=1)
print(json.dumps(rep, indent=1)[:4000])
