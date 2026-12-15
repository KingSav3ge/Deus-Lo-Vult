"""Which start regions of the cultures left out of these lines meet a right-hand alternative. Reads live files only."""
import sys, struct, re, collections as C, json
sys.path.insert(0, '../claude-early-recruit-20261209'); import sim
from patch_or import patch
w = sim.World(); M = sim.MOD
txt = sim.rd(M/'world/maps/base/descr_regions.txt').splitlines(); col = {}; cur = None
for l in txt:
    if l and not l[0].isspace() and not l.startswith(';'): cur = l.split(';')[0].strip()
    m = re.match(r'\s+(\d+)\s+(\d+)\s+(\d+)\s*(;.*)?$', l)
    if m and cur and cur not in col.values(): col[tuple(map(int, m.groups()[:3]))] = cur
b = open(M/'world/maps/base/map_regions.tga', 'rb').read(); W, H = struct.unpack('<HH', b[12:16]); bpp = b[16]//8; off = 18 + b[0]; top = b[17] & 0x20
assert b[2] == 2, b[2]
def px(x, y):
    yy = H-1-y if top else y; p = off + (yy*W + x)*bpp; return b[p+2], b[p+1], b[p]
st = sim.rd(M/'world/maps/campaign/imperial_campaign/descr_strat.txt'); res = C.defaultdict(set); bad = 0; n = 0
for m in re.finditer(r'(?m)^resource\s+(\w+),\s*(\d+),\s*(\d+)', st):
    n += 1; r = col.get(px(int(m[2]), int(m[3])))
    if r: res[r].add(m[1])
    else: bad += 1
print('map', W, H, 'resources', n, 'not on a region colour', bad, 'regions', len(col))
rows = [r for r in patch(sim.rd(M/'export_descr_buildings.txt'))[1]]; out = {}
for r in rows:
    facs = set(re.findall(r'\w+', r['guard'][0].split('{')[1])); hit = []
    for f, v in w.st.items():
        if w.cult.get(f) in facs or f in facs or f == 'slave': continue
        for s in v['sets']:
            for a in r['alts'][1:]:
                t = a.split()
                ok = t[1] in res[s['region']] if t[0] == 'resource' else t[1] in w.regs[s['region']][0] if t[0] == 'hidden_resource' else \
                     t[1] in s['b'] and w.edb[t[1]]['levels'].index(s['b'][t[1]]) >= w.edb[t[1]]['levels'].index(t[2])
                if ok: hit.append((f, s['region'], a)); break
    out[r['level']] = hit; print('%-18s %3d regions, %2d factions' % (r['level'], len(hit), len({h[0] for h in hit})))
cnt = C.Counter(w.cult.get(f) for f, v in w.st.items() if v['sets'])
print({c: cnt[c] for c in ('mesoamerican', 'nativeindian')})
json.dump(out, open('exposure.json', 'w'), indent=1)
