"""Carve new regions (with a new settlement) out of existing ones, on a data dir in place.
SPEC.json: [{"region","settlement","x","y","parent","level","region_display","settlement_display","max_share"}]
The new region = parent tiles nearer the new town than the parent's settlement (one connected piece, capped at
max_share of the parent), the marker moved to the nearest legal tile (land, no river, all 8 neighbours inside the new
region, passable ground). Writes map_regions, map_ground_types (clearing), descr_regions, lookup, descr_strat
(settlement block under the parent's owner + refiled towers), text names (text/ and text/english), CARVE.json.
usage: carve_region.py DATA SPEC.json"""
import sys, os, re, json, collections, numpy as np
from scipy import ndimage
D, SPEC = sys.argv[1:3]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import towers_scope
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
SEA, PORT = 0x298ce9, 0xffffff
BADG = {0x004000, 0x624141, 0xc48080, 0x404040, 0x000040, 0xc40000, 0x800000, 0x400000}
def rdraw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; off = 18 + b[0]
    return b, off, np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3).copy()
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def setc(a, m, c): a[m] = [c & 255, (c >> 8) & 255, c >> 16]
def rt(p): return open(p, encoding='latin-1', newline='').read()
def wt(p, s): open(p, 'w', encoding='latin-1', newline='').write(s)
def blocks(txt):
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
spec = json.load(open(SPEC))
rb, ro, ra = rdraw(D + B + 'map_regions.tga'); gb, go, ga = rdraw(D + B + 'map_ground_types.tga')
feat = key(rdraw(D + B + 'map_features.tga')[2])
k = key(ra); g = key(ga)
dr = rt(D + B + 'descr_regions.txt'); nl = '\r\n' if '\r\n' in dr else '\n'
st = rt(D + C + 'descr_strat.txt'); snl = '\r\n' if '\r\n' in st else '\n'
used = {colour(dr[s:e]) for n, s, e in blocks(dr)}
D4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool); D8 = np.ones((3, 3), bool)
rep = []; rng = np.random.default_rng(1180)
for sp in spec:
    P = sp['parent']; bl = {n: (s, e) for n, s, e in blocks(dr)}
    assert P in bl and sp['region'] not in bl, sp
    cp = colour(dr[slice(*bl[P])]); pm = np.argwhere((k == 0) & ndimage.binary_dilation(k == cp, D4))[0]
    reg = k == cp; yy, xx = np.nonzero(reg); tx, ty = sp['x'], sp['y']
    dn = np.hypot(xx - tx, yy - ty); dp = np.hypot(xx - pm[1], yy - pm[0])
    near = dn < dp
    cap = int(sp.get('max_share', 0.5) * reg.sum())
    if near.sum() > cap:
        order = np.argsort(dn[near]); keep = np.zeros(near.sum(), bool); keep[order[:cap]] = True
        idx = np.flatnonzero(near); near[:] = False; near[idx[keep]] = True
    new = np.zeros(k.shape, bool); new[yy[near], xx[near]] = True
    lab, n = ndimage.label(new, D4)
    if lab[ty, tx] == 0:      # town tile itself not in the piece: take the piece nearest it
        d = ndimage.distance_transform_edt(lab == 0, return_indices=True)[1]; l0 = lab[d[0][ty, tx], d[1][ty, tx]]
    else: l0 = lab[ty, tx]
    new = lab == l0
    rest = reg & ~new; lab2, n2 = ndimage.label(rest, D4); keepl = {lab2[pm[0] + dy, pm[1] + dx] for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))} - {0}
    for i in range(1, n2 + 1):
        if i not in keepl: new |= lab2 == i           # bits cut off from the parent join the new region
    # marker: nearest legal tile to the town
    inner = ndimage.binary_erosion(new, D8, border_value=0)
    ok = inner & (feat == 0) & ~np.isin(g[1::2, 1::2][:k.shape[0], :k.shape[1]], list(BADG) + [0x298ce9])
    cand = np.argwhere(ok)
    if not len(cand): cand = np.argwhere(inner & (feat == 0))
    my, mx = cand[np.argmin(np.hypot(cand[:, 1] - tx, cand[:, 0] - ty))]
    while True:
        c = int(rng.integers(0x101010, 0xefefef))
        if c not in used and c not in (SEA, PORT, 0): break
    used.add(c)
    setc(ra, new, c); ra[my, mx] = 0; k = key(ra)
    # clearing: bad ground nodes within 2 tiles of the marker -> low-fertility farmland
    sl = (slice(2 * my - 3, 2 * my + 6), slice(2 * mx - 3, 2 * mx + 6)); box = key(ga[sl]); bad = np.isin(box, list(BADG - {0xc40000, 0x800000, 0x400000}))
    sub = ga[sl]; sub[bad] = [0x40, 0xa0, 0x60]; ga[sl] = sub; g = key(ga)
    # descr_regions: copy the parent entry
    ent = dr[slice(*bl[P])]
    ls = ent.split('\n'); ls[0] = sp['region'] + ('\r' if ls[0].endswith('\r') else '')
    i0 = 1
    if ls[1].strip().startswith('legion'): ls[1] = re.sub(r'legion:\s*\S+', 'legion: L' + sp['settlement'], ls[1]); i0 = 2
    eol = lambda s: '\r' if s.endswith('\r') else ''
    ls[i0] = '\t' + sp['settlement'] + eol(ls[i0])
    ci = [j for j, l in enumerate(ls) if re.fullmatch(r'\s*\d+\s+\d+\s+\d+\s*\r?', l)][0]
    ls[ci] = '\t%d %d %d' % (c >> 16, (c >> 8) & 255, c & 255) + eol(ls[ci])
    toks = [t.strip() for t in ls[ci + 1].strip().split(',') if t.strip() and not t.strip().startswith('lm_')]
    ls[ci + 1] = '\t' + (', '.join(toks) if toks else 'none') + eol(ls[ci + 1])
    ent2 = '\n'.join(ls)
    if not ent2.endswith('\n'): ent2 += '\n'
    s, e = bl[P]; body = dr[s:e]
    dr = dr[:e] + ent2 + dr[e:] if body.endswith(nl + nl) or body.endswith('\n\n') else dr[:e] + nl + ent2 + dr[e:]
    # strat: settlement block after the parent's
    SB = r'(?ms)^settlement\b[^{]*\{(?:(?!^\}).)*?^\s*region\s+%s\s*$.*?^\}[^\n]*\n'
    pbm = re.search(SB % re.escape(P), st)
    fc = re.search(r'(?m)^\s*faction_creator\s+(\S+)', pbm.group(0)).group(1)
    L = snl
    blk = (L + 'settlement' + L + '{' + L + '\tlevel %s' % sp.get('level', 'town') + L + '\tregion %s' % sp['region'] + L + L +
           '\tyear_founded 0' + L + '\tpopulation %d' % sp.get('population', 1500) + L + '\tplan_set default_set' + L +
           '\tfaction_creator %s' % fc + L + L + '\tbuilding' + L + '\t{' + L + '\t\ttype core_building wooden_pallisade' + L + '\t}' + L + '}' + L)
    st = st[:pbm.end()] + blk + st[pbm.end():]
    # towers standing in the new region move to its regions-section block
    sec = st.find('start of regions section'); pts = []; spans = []
    for m in re.finditer(r'(?m)^watchtower\s+(\d+)[ ,]+(\d+)[^\r\n]*\r?\n', st[sec:]):
        x_, y_ = int(m.group(1)), int(m.group(2))
        if new[y_, x_]: pts.append((x_, y_)); spans.append((sec + m.start(), sec + m.end()))
    for a_, b_ in reversed(spans): st = st[:a_] + st[b_:]
    if pts: st = towers_scope.add_lines(st, snl, sp['region'], pts)
    rep.append({'region': sp['region'], 'settlement': sp['settlement'], 'parent': P, 'owner_creator': fc, 'marker': [int(mx), int(my)],
                'asked': [tx, ty], 'tiles': int(new.sum()), 'parent_tiles_now': int((k == cp).sum()), 'towers_moved': len(pts),
                'colour': '%06x' % c, 'restored': True, 'keeper': P})
open(D + B + 'map_regions.tga', 'wb').write(rb[:ro] + ra.tobytes() + rb[ro + ra.size:])
open(D + B + 'map_ground_types.tga', 'wb').write(gb[:go] + ga.tobytes() + gb[go + ga.size:])
wt(D + B + 'descr_regions.txt', dr); wt(D + C + 'descr_strat.txt', st)
names = []
for n, s, e in blocks(dr):
    ls = [l.strip() for l in dr[s:e].split('\n') if l.strip()]
    if len(ls) > 3: names += [ls[0], ls[2] if ls[1].startswith('legion') else ls[1]]
lk = rt(D + C + 'descr_regions_and_settlement_name_lookup.txt'); lnl = '\r\n' if '\r\n' in lk else '\n'
wt(D + C + 'descr_regions_and_settlement_name_lookup.txt', lnl.join(names) + lnl)
for tp in ('/text/imperial_campaign_regions_and_settlement_names.txt', '/text/english/imperial_campaign_regions_and_settlement_names.txt'):
    p = D + tp
    if not os.path.exists(p): continue
    raw = open(p, 'rb').read(); t = raw.decode('utf-16'); tnl = '\r\n' if '\r\n' in t else '\n'
    for sp in spec:
        for kk, v in ((sp['region'], sp['region_display']), (sp['settlement'], sp['settlement_display'])):
            if not re.search(r'(?m)^\{%s\}' % re.escape(kk), t): t = t.rstrip('\r\n') + tnl + '{%s}%s' % (kk, v) + tnl
    open(p, 'wb').write(t.encode('utf-16'))
json.dump({'restored': rep}, open(D + '/CARVE.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
