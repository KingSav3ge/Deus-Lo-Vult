"""Leaner starting treasuries for vassals (12-09 launch test: England 10k -> 50k by turn 3).

Every client/protectorate pays the engine's protectorate tribute out of its treasury, and most
vassals started with 10,000, so overlords were handed their vassals' purses in the first turns
(England's seven vassals held 53,000). Only the `denari` line of each vassal changes:
  1,500 + 500 per settlement beyond the first, at most 4,000 (and never more than it had).
Reads live descr_strat, writes stage/ + BASE.json. Install with tools/install_tribute.py.
"""
import os, re, json, hashlib, shutil
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
REL = r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
def sha(b): return hashlib.sha256(b).hexdigest()

raw = open(os.path.join(GAME, REL), 'rb').read()
s = raw.decode('latin-1')
vassals = {}
for c, kind, o in re.findall(r'^faction_relationships\s+(\w+),\s*(client_of|protectorate_of)\s+(\w+)', s, re.M):
    vassals[c] = o
blocks = list(re.finditer(r'^faction\s+(\w+),[^\n]*\n(.*?)(?=^faction\s|\Z)', s, re.M | re.S))
out, pos, rows = [], 0, []
for m in blocks:
    name, body = m.group(1), m.group(2)
    if name not in vassals: continue
    d = re.search(r'^denari\s+(-?\d+)', body, re.M)
    assert d, name
    n = len(re.findall(r'^\s*settlement\b', body, re.M))
    old = int(d.group(1)); new = min(old, min(4000, 1500 + 500 * max(0, n - 1)))
    a = m.start(2) + d.start(1); b = m.start(2) + d.end(1)
    out.append(s[pos:a]); out.append(str(new)); pos = b
    rows.append((vassals[name], name, n, old, new))
out.append(s[pos:])
t = ''.join(out)
assert len(rows) == len(vassals), (len(rows), len(vassals))
if os.path.isdir(ST): shutil.rmtree(ST)
p = os.path.join(ST, REL); os.makedirs(os.path.dirname(p))
open(p, 'wb').write(t.encode('latin-1'))
json.dump({REL: sha(raw)}, open(os.path.join(ST, 'BASE.json'), 'w'), indent=1)
by = {}
for o, c, n, old, new in sorted(rows):
    by.setdefault(o, [0, 0, []]); by[o][0] += old; by[o][1] += new; by[o][2].append('%s %d->%d' % (c, old, new))
with open(os.path.join(HERE, 'TREASURIES.txt'), 'w') as f:
    for o, (a, b, l) in sorted(by.items(), key=lambda x: -x[1][0]):
        line = '%-20s vassal cash %6d -> %6d   %s' % (o, a, b, ', '.join(l)); print(line); f.write(line + '\n')
print('strat', sha(raw)[:8], '->', sha(t.encode('latin-1'))[:8], '; vassals', len(rows))
