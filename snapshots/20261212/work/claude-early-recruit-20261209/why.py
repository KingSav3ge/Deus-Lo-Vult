"""Why early-core units stay out of reach by turn 6 after the stage (reads stage EDB). py -3.13 -B why.py -> WHY.csv"""
import re, csv, collections, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import sim, build
w = sim.World(sim.rd(HERE / 'stage' / 'export_descr_buildings.txt')); ut = sim.edu_types(sim.rd(sim.MOD / 'export_descr_unit.txt'))
own = build.owners(ut, w.cult); rel = build.religions()
idx = collections.defaultdict(list)
for ch, C in w.edb.items():
    for lv, L in C['lv'].items():
        for p in L['pools']: idx[p[0]].append((ch, lv, C['levels'].index(lv), p[4]))
rows, cnt = [], collections.Counter()
for f in sorted(w.core):
    if f not in w.st: continue
    sh, have, miss, b = w.share(f)
    for u in miss:
        lines = [x for x in idx[u] if (lambda n: n and (f in n or w.cult[f] in n))(build.names_of(x[3]))]
        if f not in own.get(u, ()): why = 'not owned by faction in EDU'
        elif not lines: why = 'no recruit line names faction'
        elif all('rcg_' in x[3] or 'rcs_' in x[3] for x in lines): why = 'only rcg_/rcs_ regional culture pools'
        elif all(re.search(r'region_religion\s+(\w+)', x[3]) and re.search(r'region_religion\s+(\w+)', x[3]).group(1) != rel.get(f) for x in lines if 'rcg_' not in x[3]): why = 'other-religion (flavour) gate'
        else: why = 'building tier not reachable by turn 6 (min tier %d)' % min(x[2] for x in lines)
        k = why.split(' (min')[0]; cnt[k] += 1
        rows.append({'faction': f, 'unit': u, 'class': ut.get(u, {}).get('category', '') + '/' + ut.get(u, {}).get('class', ''), 'why': why})
with open(HERE / 'WHY.csv', 'w', newline='', encoding='utf-8-sig') as fh:
    wr = csv.DictWriter(fh, list(rows[0])); wr.writeheader(); wr.writerows(rows)
print(cnt.most_common())
