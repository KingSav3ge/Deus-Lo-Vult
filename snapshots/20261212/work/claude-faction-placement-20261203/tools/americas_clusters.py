"""Grow each native American faction to a homeland cluster: nearest COMM rebel settlements, total <= MAXN, within MAXD degrees."""
import csv, math, collections, sys
MAXN, MAXD = 4, 5.0
rows = list(csv.DictReader(open('settlements-live-named.csv', encoding='utf-8')))
pl = {r['settlement']: r for r in csv.DictReader(open('gazetteer/placement-1180.csv', encoding='utf-8'))}
new = set()
for l in open('gazetteer/new-factions-1180.txt', encoding='utf-8'):
    if l.strip() and not l.startswith('#'): new |= set(l.split('|')[3].split(';'))
d = lambda a, b: math.hypot((float(a['lon']) - float(b['lon'])) * math.cos(math.radians((float(a['lat']) + float(b['lat'])) / 2)), float(a['lat']) - float(b['lat']))
facs = collections.defaultdict(list)
for r in rows:
    if float(r['lon']) < -30 and r['owner'] != 'slave': facs[r['owner']].append(r)
free = [r for r in rows if r['owner'] == 'slave' and float(r['lon']) < -30 and pl[r['sname']]['treatment'] == 'COMM' and r['sname'] not in new]
cand = sorted(((d(c, f), fac, f['sname']) for fac, own in facs.items() for c in own for f in free), key=lambda t: t[0])
take, got = {}, collections.Counter({k: len(v) for k, v in facs.items()})
for dist, fac, s in cand:
    if dist > MAXD or s in take or got[fac] >= MAXN: continue
    take[s] = (fac, round(dist, 1)); got[fac] += 1
out = collections.defaultdict(list)
for s, (f, dd) in take.items(): out[f].append(f"{s} ({dd})")
with open('gazetteer/americas-clusters.txt', 'w', encoding='utf-8') as fh:
    fh.write('# settlement | faction | distance in degrees (tools/americas_clusters.py, MAXN=%d MAXD=%.1f)\n' % (MAXN, MAXD))
    for s, (f, dd) in sorted(take.items(), key=lambda kv: kv[1][0]): fh.write(f"{s}|{f}|{dd}\n")
for f in facs: print(f"{f:36s} {len(facs[f])}+{len(out[f])}: {', '.join(out[f])}")
print('total moved', len(take))
