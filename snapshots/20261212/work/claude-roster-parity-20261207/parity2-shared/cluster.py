"""Cluster look-alike EDU records (read-only analysis). Input: parity2 staged EDU (live 552 + 125 new), live factions.
Groups records by culture group + role + category/class/mount/weapon + hit points, then by stats within a tolerance.
Writes clusters.json, clusters.csv. py -3.13 cluster.py [tol]"""
import os, re, sys, json, csv, collections as C
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
HERE = os.path.dirname(os.path.abspath(__file__))
EDU = os.environ.get('EDU', os.path.join(HERE, '..', 'parity2', 'stage', 'data', 'export_descr_unit.txt'))
TOL = float(sys.argv[1]) if len(sys.argv) > 1 else 2
fac = {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
CULT = set(fac.values())
def expand(ts):
    o = []
    for t in ts:
        t = t.strip().rstrip(',')
        if t in CULT: o += [f for f, c in fac.items() if c == t]
        elif t: o.append(t)
    return list(dict.fromkeys(o))
GROUP = {'northern_european': 'western', 'southern_european': 'western', 'eastern_european': 'eastern', 'greek': 'eastern',
         'middle_eastern': 'islamic', 'north_african': 'islamic', 'steppe': 'steppe', 'african': 'african', 'east_african': 'african',
         'mesoamerican': 'americas', 'nativeindian': 'americas'}
ORDERS = re.compile(r'templar|hospital|teuton|santiago|calatrava|st_?john|sepulch|lazar|brethren|livonian|order', re.I)
def num(s, i, d=0.0):
    try: return float(s[i])
    except Exception: return d
txt = open(EDU, encoding='latin-1').read()
R = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', txt):
    b = m.group(0); t = m.group(1).strip()
    def g(k):
        mm = re.search(r'(?m)^%s\s+(.+)$' % k, b); return mm.group(1).split(';')[0].strip() if mm else ''
    attr = {a.strip() for a in g('attributes').split(',')}
    pri = [x.strip() for x in g('stat_pri').split(',')]; sec = [x.strip() for x in g('stat_sec').split(',')]
    arm = [x.strip() for x in g('stat_pri_armour').split(',')]
    cat, cls = g('category'), g('class')
    own = [f for f in expand(g('ownership').split(',')) if f in fac and f != 'slave']
    missile = pri[2] if len(pri) > 2 and pri[2] != 'no' else ''
    if 'general_unit' in attr: kind = 'general'
    elif 'mercenary_unit' in attr: kind = 'merc'
    elif cat == 'ship': kind = 'ship'
    elif cat == 'siege' or g('engine') or 'handler' in b: kind = 'siege'
    elif not own: kind = 'unowned'
    else: kind = 'land'
    cults = C.Counter(GROUP.get(fac[f], fac[f]) for f in own)
    R[t] = {'dict': g('dictionary').split()[0] if g('dictionary') else '', 'kind': kind, 'cat': cat, 'cls': cls,
            'mount': g('mount'), 'model': g('soldier').split(',')[0].strip(), 'men': num(g('soldier').split(','), 1),
            'missile': missile, 'wtype': (pri[5] if len(pri) > 5 else '') + '/' + (pri[7] if len(pri) > 7 else ''),
            'atk': num(pri, 0), 'chg': num(pri, 1), 'satk': num(sec, 0), 'schg': num(sec, 1), 'rng': num(pri, 3), 'ammo': num(pri, 4),
            'arm': num(arm, 0), 'def': num(arm, 1), 'shd': num(arm, 2), 'mor': num(g('stat_mental').split(','), 0),
            'hp': num(g('stat_health').split(','), 0, 1), 'own': own, 'group': cults.most_common(1)[0][0] if cults else '',
            'order': bool(ORDERS.search(t)), 'sig': t.startswith('DLVA ') and not t.startswith('DLVA_')}
STATS = ['atk', 'chg', 'satk', 'schg', 'arm', 'def', 'shd', 'mor']
def close(a, b):
    if any(abs(a[k] - b[k]) > TOL for k in STATS): return False
    if a['missile'] and (abs(a['rng'] - b['rng']) > 20 or abs(a['ammo'] - b['ammo']) > 5): return False
    return abs(a['men'] - b['men']) <= 0.25 * max(a['men'], b['men'], 1)
keys = C.defaultdict(list)
for t, r in R.items():
    if r['kind'] != 'land' or r['order']: continue
    keys[(r['group'], r['cat'], r['cls'], r['mount'], r['missile'], r['wtype'], r['hp'])].append(t)
clusters = []
for k, ts in keys.items():
    left = sorted(ts, key=lambda t: (-len(R[t]['own']), t))
    while left:
        seed = left.pop(0); cl = [seed]
        for t in list(left):
            if all(close(R[t], R[x]) for x in cl): cl.append(t); left.remove(t)
        clusters.append({'key': list(map(str, k)), 'keep': seed, 'members': cl})
land = [t for t, r in R.items() if r['kind'] == 'land']
merged = sum(len(c['members']) - 1 for c in clusters)
json.dump({'tol': TOL, 'clusters': clusters, 'records': R}, open(os.path.join(HERE, 'clusters.json'), 'w'), indent=0)
with open(os.path.join(HERE, 'clusters.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['group', 'category', 'class', 'keep', 'merged_away', 'meshes', 'owners'])
    for c in sorted(clusters, key=lambda c: (c['key'][0], c['key'][1], c['key'][2])):
        if len(c['members']) > 1:
            w.writerow([c['key'][0], c['key'][1], c['key'][2], c['keep'], '; '.join(c['members'][1:]),
                        len({R[t]['model'] for t in c['members']}), len({f for t in c['members'] for f in R[t]['own']})])
print('records', len(R), C.Counter(r['kind'] for r in R.values()))
print('land', len(land), 'orders kept apart', sum(1 for t in land if R[t]['order']), '| clusters', len(clusters), 'merged away', merged,
      '| multi', sum(1 for c in clusters if len(c['members']) > 1), '| mesh-mixed', sum(1 for c in clusters if len({R[t]['model'] for t in c['members']}) > 1))
print('new records merged away', sum(1 for c in clusters for t in c['members'][1:] if t.startswith('DLVA')))
