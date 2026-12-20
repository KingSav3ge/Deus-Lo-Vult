"""Compare sim medians for the factions that own repriced units: own (after) vs own_prebalance (before).

python3 -I reprice_effect.py BASEDIR EDU REPRICE_JSON OUT_CSV
"""
import csv
import json
import re
import sys

base, edu, rep, out = sys.argv[1:5]
types = {r['type'] for r in json.load(open(rep))}
owners = {}
cur = None
for line in open(edu, encoding='latin-1'):
    m = re.match(r'\s*type\s+(.+?)\s*$', line)
    if m:
        cur = m.group(1)
    m = re.match(r'\s*ownership\s+(.+)$', line)
    if m and cur in types:
        for f in m.group(1).split(','):
            f = f.strip().split(';')[0].strip()
            if f and f not in ('slave',):
                owners.setdefault(f, set()).add(cur)

med = json.load(open(base + '/medians.json'))['factions']
keys = ['alive_share', 'regions_change', 'conquests', 'regions_lost_to_conquest', 'units', 'soldiers',
        'money', 'income', 'upkeep', 'eliminated_turn']
rows = []
for f in sorted(owners):
    a, b = med['own_prebalance'].get(f), med['own'].get(f)
    if not a or not b:
        continue
    row = {'faction': f, 'repriced_units': len(owners[f])}
    for k in keys:
        row[k + '_before'] = a.get(k)
        row[k + '_after'] = b.get(k)
    rows.append(row)
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['faction']:28} units {r['repriced_units']:2}  alive {r['alive_share_before']}->{r['alive_share_after']}  "
          f"regions {r['regions_change_before']}->{r['regions_change_after']}  units {r['units_before']}->{r['units_after']}  "
          f"money {r['money_before']}->{r['money_after']}  upkeep {r['upkeep_before']}->{r['upkeep_after']}")
