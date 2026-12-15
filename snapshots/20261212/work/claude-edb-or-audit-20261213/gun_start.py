"""Start settlements that meet a right-hand alternative of the first-level siege and cannon buildings, whatever the gunpowder counter or governor says."""
import sys; sys.path.insert(0, '../claude-early-recruit-20261209'); import sim
from patch_or import patch
w = sim.World()
for r in patch(sim.rd(sim.MOD/'export_descr_buildings.txt'))[1]:
    if r['level'] not in ('gunsmith', 'c_gunsmith', 'catapult_range', 'c_catapult_range'): continue
    L = w.edb[r['chain']]['lv'][r['level']]; big = []; small = 0
    for f, v in w.st.items():
        for s in v['sets']:
            if s['castle'] != (L['type'] == 'castle'): continue
            for a in r['alts'][1:]:
                _, c, n = a.split()
                if c in s['b'] and w.edb[c]['levels'].index(s['b'][c]) >= w.edb[c]['levels'].index(n):
                    if sim.SIZES.index(s['level']) >= sim.SIZES.index(L['min']): big.append((f, s['region']))
                    else: small += 1
                    break
    print(r['level'], 'min', L['min'], 'cost', L['cost'], '| start settlements big enough:', len(big), '| too small yet:', small, '|', big[:8])
