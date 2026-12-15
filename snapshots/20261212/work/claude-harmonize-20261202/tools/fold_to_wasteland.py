"""Fold whole empty regions (e.g. high-Arctic islands) into an existing settlement-less wasteland region.
All their land takes the wasteland colour and impassable ground (404040); marker and port -> wasteland land;
descr_regions entry, lookup pair, strat settlement block, region block, and every object/character on that land
are removed; campaign_script reveal_region lines and win-condition hold tokens for them are dropped.
usage: fold_to_wasteland.py DATA WASTELAND_REGION LIST.txt   (rewrites DATA files; writes DATA/WASTEFOLD.json)"""
import sys, os, re, json, numpy as np
from scipy import ndimage
D, WR, LIST = sys.argv[1:4]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
def rdraw(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8; off = 18 + b[0]
    return b, off, np.frombuffer(b, np.uint8, offset=off, count=w * h * 3).reshape(h, w, 3).copy()
def key(a): return (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
def setc(a, m, c): a[m] = [c & 255, (c >> 8) & 255, c >> 16]
def rt(p): return open(p, encoding='latin-1', newline='').read()
def wt(p, s): open(p, 'w', encoding='latin-1', newline='').write(s)
dr = rt(D + B + 'descr_regions.txt')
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
    return (int(m.group(1)) << 16) | (int(m.group(2)) << 8) | int(m.group(3))
bl = {n: (s, e) for n, s, e in blocks(dr)}
cw = colour(dr[slice(*bl[WR])])
names = [x for x in open(LIST).read().split() if x in bl]
rb, ro, ra = rdraw(D + B + 'map_regions.tga'); gb, go, ga = rdraw(D + B + 'map_ground_types.tga')
k = key(ra); D4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], bool)
land = np.zeros(k.shape, bool); rep = {'folded': [], 'wasteland': WR}
for n in names:
    c = colour(dr[slice(*bl[n])]); m = k == c
    near = ndimage.binary_dilation(m, D4)
    mk = near & (k == 0); pt = near & (k == 0xffffff)
    setc(ra, m | mk | pt, cw)          # port tiles have land heights: they become wasteland land too
    land |= m | mk | pt
    rep['folded'].append({'region': n, 'tiles': int(m.sum()), 'markers': int(mk.sum()), 'ports': int(pt.sum())})
ys, xs = np.nonzero(land)
for y, x in zip(ys, xs): ga[2 * y:2 * y + 3, 2 * x:2 * x + 3] = 0x40
open(D + B + 'map_regions.tga', 'wb').write(rb[:ro] + ra.tobytes() + rb[ro + ra.size:])
open(D + B + 'map_ground_types.tga', 'wb').write(gb[:go] + ga.tobytes() + gb[go + ga.size:])
# descr_regions + lookup
for n in sorted(names, key=lambda n: -bl[n][0]):
    s, e = [(s_, e_) for n_, s_, e_ in blocks(dr) if n_ == n][0]; dr = dr[:s] + dr[e:]
wt(D + B + 'descr_regions.txt', dr)
lk = rt(D + C + 'descr_regions_and_settlement_name_lookup.txt'); lnl = '\r\n' if '\r\n' in lk else '\n'
ln = lk.split(lnl); out = []; i = 0
while i < len(ln):
    if ln[i].strip() in names: i += 2; continue
    out.append(ln[i]); i += 1
wt(D + C + 'descr_regions_and_settlement_name_lookup.txt', lnl.join(out))
# strat
st = rt(D + C + 'descr_strat.txt'); cnt = {}
for n in names:
    st, a = re.subn(r'(?ms)^settlement\b[^{]*\{(?:(?!^\}).)*?^\s*region\s+%s\s*$.*?^\}[^\n]*\n' % re.escape(n), '', st)
    st, b_ = re.subn(r'(?m)^region[ \t]+%s[ \t]*\r?\n(?:(?![ \t]*\r?\n)[^\n]*\n)*(?:[ \t]*\r?\n)?' % re.escape(n), '', st)
    cnt[n] = [a, b_]
def hit(x, y): return land[int(y), int(x)]
rm = {'resource': 0, 'watchtower': 0, 'fort': 0, 'character': 0}
def obj(m):
    if hit(m.group(2), m.group(3)): rm[m.group(1)] += 1; return ''
    return m.group(0)
st = re.sub(r'(?m)^(resource)\s+\w+,\s*(\d+),\s*(\d+)[^\n]*\n', obj, st)
st = re.sub(r'(?m)^(watchtower)\s+(\d+)\s+(\d+)[^\n]*\n', obj, st)
st = re.sub(r'(?m)^(fort)\s+(\d+)\s+(\d+)[^\n]*\n', obj, st)
CH = re.compile(r'(?ms)^character\b[^\r\n]*?x\s+(\d+),\s*y\s+(\d+)[^\r\n]*\r?\n.*?(?=^\s*\r?$|^character\b|^character_record\b|^relative\b|^faction\b)')
gone = []
def ch(m):
    if hit(m.group(1), m.group(2)): gone.append(m.group(0).split('\n')[0][:80]); return ''
    return m.group(0)
st = CH.sub(ch, st); rm['character'] = len(gone)
wt(D + C + 'descr_strat.txt', st)
for f in ('campaign_script.txt', 'descr_win_conditions.txt'):
    p = D + C + f
    if not os.path.exists(p): continue
    t = rt(p); t0 = t
    for n in names:
        t = re.sub(r'(?m)^[ \t]*reveal_region\s+%s[ \t]*\r?\n' % re.escape(n), '', t)
        t = re.sub(r'(?m)(^hold_regions\b[^\n]*?)[ \t]+%s(?=[ \t\r\n])' % re.escape(n), r'\1', t)
    if t != t0: wt(p, t); rep.setdefault('scripts', []).append(f)
left = [n for n in names if re.search(r'\b%s\b' % re.escape(n), rt(D + C + 'descr_strat.txt') + rt(D + C + 'campaign_script.txt') + rt(D + C + 'descr_win_conditions.txt'))]
rep.update(strat_blocks=cnt, removed=rm, characters=gone, refs_left=left)
json.dump(rep, open(D + '/WASTEFOLD.json', 'w'), indent=1); print(json.dumps(rep)[:1800])
