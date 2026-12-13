"""Add one reference-backed mine per Old World region that lacks it (mappass/resources.csv), 1180-plausible goods only.
usage: add_mines.py RESOURCES.csv REGIONS.csv STRAT_IN STRAT_OUT"""
import sys, csv, re, json
RC, RG, SIN, SOUT = sys.argv[1:5]
Z = {o['region']: o['zone'] for o in csv.DictReader(open(RG, encoding='utf-8'))}
PRI = {'gold': 6, 'silver': 5, 'tin': 4, 'iron': 3, 'amber': 3, 'marble': 2, 'sulfur': 2}
best = {}
for r in csv.DictReader(open(RC, encoding='utf-8')):
    if r['good'] not in PRI or not r['x'] or Z.get(r['region']) == 'americas': continue
    if Z.get(r['region']) == 'africa' and r['good'] != 'gold': continue
    s = (int(r['votes']), PRI[r['good']])
    if r['region'] not in best or s > best[r['region']][0]: best[r['region']] = (s, r)
st = open(SIN, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in st else '\n'
last = list(re.finditer(r'(?m)^resource\s+\w+,\s*\d+,\s*\d+[^\n]*\n', st))[-1]
add = ''.join('resource %s, %s, %s%s' % (r['good'], r['x'], r['y'], nl) for _, r in sorted(best.values(), key=lambda t: t[1]['region']))
st = st[:last.end()] + add + st[last.end():]
open(SOUT, 'w', encoding='latin-1', newline='').write(st)
added = [[r['region'], r['good'], int(r['x']), int(r['y']), r['sources']] for _, r in sorted(best.values(), key=lambda t: t[1]['region'])]
json.dump(added, open('mappass/mines_added.json', 'w'), indent=0)
import collections; print('mines added', len(added), dict(collections.Counter(a[1] for a in added)))
