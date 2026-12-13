"""Census of named characters vs settlement tiles. usage: strat_census.py LIVE_DATA OUT_JSON"""
import sys, re, json, collections
sys.path.insert(0, r'C:/Users/ian_c/Documents/DLVA/work/claude-launch-fixes-20261204/tools')
import numpy as np
L, OUT = sys.argv[1:3]
B, C = '/world/maps/base/', '/world/maps/campaign/imperial_campaign/'
def rd(p):
    b = open(p, 'rb').read(); w = b[12] | b[13] << 8; h = b[14] | b[15] << 8
    a = np.frombuffer(b, np.uint8, offset=18 + b[0], count=w * h * 3).reshape(h, w, 3)
    a = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
    return a if not (b[17] & 0x20) else a[::-1]
k = rd(L + B + 'map_regions.tga'); H, W = k.shape
reg = open(L + B + 'descr_regions.txt', encoding='latin-1').read().replace('\r', '').split('\n')
ln = [l.split(';')[0].strip() for l in reg]; ln = [l for l in ln if l]
col = {}
for i, l in enumerate(ln):
    m = re.fullmatch(r'(\d+)\s+(\d+)\s+(\d+)', l)
    if m and i >= 4 and re.fullmatch(r'[\w-]+', ln[i - 3]):
        r, g, b = map(int, m.groups()); col[(r << 16) | (g << 8) | b] = (ln[i - 5] if ln[i - 4].startswith('legion:') else ln[i - 4], ln[i - 3])
# settlement tile -> region: neighbour colours
tile = {}
for y, x in zip(*np.nonzero(k == 0)):
    c = collections.Counter(int(k[yy, xx]) for yy in range(max(0, y - 1), min(H, y + 2)) for xx in range(max(0, x - 1), min(W, x + 2)) if int(k[yy, xx]) in col)
    if c: tile[col[c.most_common(1)[0][0]][0]] = (int(x), int(y))
st = open(L + C + 'descr_strat.txt', encoding='latin-1').read()
out = {}
for blk in re.split(r'\n(?=faction\s)', st):
    m = re.match(r'faction\s+([^\s,]+)', blk)
    if not m or 'settlement' not in blk: continue
    f = m.group(1); regs = re.findall(r'settlement[^{]*\{[^}]*?region\s+(\S+)', blk, re.S)
    chars = []
    for cm in re.finditer(r'^character\s+([^,]+),\s*(named character|general)\s*,\s*(?:male|female)\s*,([^\r\n]*?)x\s+(\d+),\s*y\s+(\d+)', blk, re.M):
        nm, kind, mid, x, y = cm.groups(); x, y = int(x), int(y)
        role = 'leader' if 'leader' in mid else 'heir' if 'heir' in mid else ''
        on = [r for r in regs if tile.get(r) == (x, y)]
        chars.append(dict(name=nm.strip(), kind=kind, role=role, x=x, y=y, in_settlement=on[0] if on else None))
    out[f] = dict(regions=regs, capital=regs[0] if regs else None, cap_tile=tile.get(regs[0]) if regs else None, chars=chars)
json.dump(out, open(OUT, 'w'), indent=0)
lead = [(f, d['capital']) for f, d in out.items() for c in d['chars'] if c['role'] == 'leader' and c['in_settlement'] != d['capital']]
heir = [(f) for f, d in out.items() for c in d['chars'] if c['role'] == 'heir' and c['in_settlement'] != d['capital']]
named = sum(c['kind'] == 'named character' for d in out.values() for c in d['chars'])
print(len(out), 'factions;', named, 'named;', len(lead), 'leaders not in capital;', len(heir), 'heirs not in capital; settlements', sum(len(d['regions']) for d in out.values()))
print(lead[:15])
