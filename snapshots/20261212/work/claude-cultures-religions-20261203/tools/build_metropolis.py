"""Stage the `metropolis` region tag on the great cities of 1180 (only change: one tag appended per region's resource line).
Builds on LIVE descr_regions. No American regions: several EDB lines read `... or hidden_resource metropolis`, which may
skip the culture check in a tagged region. usage: python tools/build_metropolis.py -> stage-metropolis/"""
import sys, os, json, hashlib
sys.path.insert(0, 'tools'); import metropolis_survey as m
CITIES = {
 'Western Europe': 'London Bruges Paris Toulouse Cologne Prague Krakow Esztergom',
 'Italy': 'Venice Milan Genoa Florence Bologna Rome Naples Palermo',
 'Iberia and the Maghreb': 'Barcelona Toledo Lisbon Seville Cordoba Granada Marrakesh Fez Tunis',
 'Rus and the Caucasus': 'Novgorod Kiev Tbilisi',
 'Byzantium and Anatolia': 'Constantinople Thessalonica Konya',
 'Levant and Egypt': 'Antioch Aleppo Damascus Acre Jerusalem Kerak Cairo Alexandria',
 'Iraq and Arabia': 'Baghdad Mosul Mecca',
 'Iran and Central Asia': 'Tabriz Rayy Isfahan Shiraz Nishapur Merv Herat Balkh Bukhara Samarkand Gurganj',
 'Africa': 'Gao Ile-Ife Aksum'}
REL = '/world/maps/base/descr_regions.txt'; OUT = 'stage-metropolis'
p = m.M + REL; raw = open(p, 'rb').read(); nm = m.names(); rs = m.regions(p)
by = {}
for r, c, t in rs: by.setdefault(nm.get(c) or c, []).append((r, t))
pick = {}
for g, s in CITIES.items():
    for n in s.split():
        assert len(by.get(n, [])) == 1, (n, by.get(n))
        pick[by[n][0][0]] = (n, g)
L = raw.decode('latin-1').splitlines(keepends=True); cur = None; k = 0; done = []
for i, l in enumerate(L):
    b = l.split(';')[0].rstrip()
    if not b: continue
    if not b[0].isspace(): cur, k = b.strip(), 0; continue
    if b.strip().startswith('legion'): continue
    k += 1
    if k == 5 and cur in pick:
        assert 'metropolis' not in b and 'rcg_' in b and ';' not in l, (cur, l)
        end = l[len(l.rstrip()):]; L[i] = l.rstrip() + ', metropolis' + end; done.append(cur)
assert sorted(done) == sorted(pick), set(pick) ^ set(done)
new = ''.join(L).encode('latin-1')
assert new.replace(b', metropolis', b'') == raw
os.makedirs(OUT + '/data' + os.path.dirname(REL), exist_ok=True); open(OUT + '/data' + REL, 'wb').write(new)
h = lambda b: hashlib.sha256(b).hexdigest()
json.dump({'base': {REL: h(raw)}}, open(OUT + '/BASE.json', 'w'), indent=1)
open(OUT + '/CITIES.md', 'w', encoding='utf-8').write('# Great cities carrying the metropolis tag\n\n' + ''.join('- **%s:** %s\n' % (g, ', '.join(s.split())) for g, s in CITIES.items()))
print('descr_regions', h(raw)[:8], '->', h(new)[:8], 'tagged', len(done))
