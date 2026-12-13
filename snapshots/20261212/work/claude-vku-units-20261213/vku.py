"""VKU units for DLVA: the transform applied to the live files. Ownership comes only from owners.csv."""
import csv, copy, json, hashlib, statistics as S, collections
from donor import *
HERE = os.path.dirname(os.path.abspath(__file__)); TAG = 'DLVA VKU units 12-13'; ART = os.path.join(HERE, 'art')
sha = lambda b: hashlib.sha256(b).hexdigest()
F = lambda b, k: (re.search(r'(?m)^%s[ \t]+([^\r\n;]*)' % k, b) or ['', ''])[1].strip()
BL = lambda t: {re.sub(r'\s*;.*', '', m[1]).strip(): m[0] for m in re.finditer(r'(?ms)^type\s+([^\r\n]+?)\s*$.*?(?=^type\s|\Z)', t)}
ns = {'__file__': W + r'\claude-donor-survey-20261209\survey.py'}
exec(compile(open(ns['__file__'], encoding='utf-8').read().split('LIVE = edu(')[0], 'survey', 'exec'), ns); power, role = ns['power'], ns['role']
import tempfile
def stats(t):
    p = os.path.join(tempfile.gettempdir(), 'vku_edu_%d.txt' % os.getpid()); open(p, 'wb').write(t.encode('latin-1')); r = ns['edu'](p); os.remove(p); return r
def units():
    return [dict(unit=r['unit'], owners=[x.strip() for x in r['owners'].split(',') if x.strip()], gate=r['gate']) for r in csv.DictReader(open(os.path.join(HERE, 'owners.csv'), encoding='utf-8-sig'))]
def factions():
    fac, c = {}, None
    for l in rd(D + r'\descr_sm_factions.txt').splitlines():
        w = l.split(';')[0].split()
        if len(w) > 1 and w[0] == 'faction': c = w[1].rstrip(',')
        elif len(w) > 1 and w[0] == 'culture' and c: fac[c] = w[1]; c = None
    return fac
def expand(o, fac): return list(dict.fromkeys(f for x in o for f in ([k for k, c in fac.items() if c == x] if x in fac.values() else [x])))
dname = lambda u: 'VKU_' + re.sub(r'\W+', '_', u).strip('_')
MOUNT = {'alt barded horse': 'barded horse'}
def mount_of(u, m):
    h = 'hospi' if 'ospital' in u else 'templ'
    return MOUNT.get(m, m.replace('order ', h + ' '))
MFIX = {'deisi_javelinmen_new': 'deisi_javelinmen', 'deisi_javelinmen_new_ug1': 'deisi_javelinmen_ug1'}
fam = lambda p: re.sub(r'\d$', '', p.lower()).replace('_sw', '').replace('composite_', '').replace('bodkin_', '').replace('steel_', '')
FAC2 = {'byzantium': 'byzantine_empire', 'egypt': 'ayyubids', 'turks': 'rum', 'aztecs': 'mexica', 'hre': 'holy_roman_empire', 'moors': 'almohads', 'milan': 'lombard_league', 'spain': 'castile', 'timurids': 'timurids'}
NAME = {'Dismounted Knights Of Jerusalem': 'Foot Knights of Jerusalem', 'Dismounted Knights of Antioch': 'Foot Knights of Antioch', 'Dismounted Latinkon': 'Dismounted Latinikon', 'Dismounted Byzantine Lancers': 'Dismounted Lancers', 'War Chief': "War Chief's Men", 'Khasseki': 'Khasseki Infantry', 'Frankish Swordsmen': 'Frankish Swordsmen', 'Al holpop militia': 'Al Holpop Militia', 'Priests Of Kukulcan': 'Priests of Kukulcan', 'Hobiguir': 'Hobelars', 'Sodeer Archers': 'Soudoyer Archers', 'Estonian Rebels': 'Maavald Warriors', 'Ostmen': 'Ostmen of Dublin', 'TO Bodyguard': "Grand Master's Household", 'L Cavalry Militia': 'Baltic Cavalry Militia', 'Byzantine Cavalry': 'Greek Horse Archers',
 "Onde's Men": "Onde's Men", 'SE Town Militia': 'Greek Town Militia', 'Byzantine Spearmen': 'Greek Spearmen', "iqta'dar": "Iqta'dar", 'al Ashair': 'Al-Ashair', 'canoe': 'War Canoe', 'Koitsenko': 'Koitsenko',
 'Armenians of Celicia': 'Armenians of Cilicia', 'Marshall of the Templars': 'Marshal of the Templars', 'Marshall of the Hospitallers': 'Marshal of the Hospitallers', 'Al Haqa Infantry': 'Al-Halqa Infantry',
 'Tlaxcalan Peasants': 'Tlaxcalan Peasants', 'Tarascan Peasants': 'Tarascan Peasants', 'Chichimec Shamen': 'Chichimec Shamans', 'Greek Militia Cavalry': 'Greek Militia Cavalry', 'Apachean Brave': 'Apachean Braves', 'Serbian Knights': 'Serbian Knights'}

# ---------- stats: nearest live unit of the same role and weapon at the same strength rank, then a small unique tweak
def donors(live_t, todo, K):
    st = {k: u for k, u in stats(live_t).items() if u['cat'] in ('infantry', 'cavalry', 'ship') and 'general_unit' not in u['attrs'] and u['hp'] == 1 and not u['type'].startswith('DLVA ')}
    kst = {k: u for k, u in stats(rd(V + r'\export_descr_unit.txt')).items() if u['cat'] in ('infantry', 'cavalry')}
    fac = factions(); NO = re.compile(r'merc|hussite|gulay|wagon|zweih|conquist|demi lancer|landsknecht|voulg|pike|gothic|bodyguard|reiter', re.I)
    AMER = ('mesoamerican', 'nativeindian'); cul = {n: {fac.get(o, o) for o in expand(v['owners'], fac) if o != 'slave'} for n, v in st.items()}
    by, kby = collections.defaultdict(list), collections.defaultdict(list)
    for u in st.values(): by[role(u)].append(power(u))
    for u in kst.values(): kby[role(u)].append(power(u))
    rank = lambda L, p: sum(x < p for x in L) / len(L)
    out = {}
    for s in todo:
        u = s['unit']
        if u == 'canoe': out[u] = ('dhow', 0, 'ship'); continue
        k = kst[u]; r = role(k); med = S.median(by[r]); pr = rank(kby[r], power(k)); best = None
        mine = {fac.get(o, o) for o in expand(s['owners'], fac) if o != 'slave'} or {fac.get(FAC2.get(o, o), 'southern_european') for o in k['owners'] if o != 'slave'} or {'greek'}
        am = mine <= set(AMER)
        for n, v in st.items():
            if role(v) != r or NO.search(n) or 'mercenary_unit' in v['attrs'] or v['upkeep'] < 20: continue
            if cul[n] and am != (cul[n] <= set(AMER)): continue
            p = power(v)
            if not .84 * med <= p <= 1.16 * med: continue
            if fam(v['missile']) != fam(k['missile']): continue
            if ('long_pike' in v['block']) != ('long_pike' in k['block']) or 'phalanx' in v['attrs'] or (not v['missile'] and 'area' in v['block']): continue
            d = abs(rank(by[r], p) - pr) * 4
            d += 0 if v['wtype'] == k['wtype'] else 1.5
            d += 0 if (v['shield'] > 0) == (k['shield'] > 0) else 1.2
            d += 0 if v['cls'] == k['cls'] else .8
            d += 0 if cul[n] & mine else 1.0
            d += abs(min(v['armour'], 12) / 12 - min(k['armour'], 8) / 8)
            if best is None or d < best[0]: best = (d, n)
        if best is None: raise SystemExit('no donor for %s (%s)' % (u, r))
        near = sorted((abs(power(v) - power(st[best[1]])), v['cost'], v['upkeep']) for n, v in st.items() if role(v) == r and not NO.search(n) and 'mercenary_unit' not in v['attrs'] and v['upkeep'] >= 20)[:9]
        out[u] = (best[1], round(pr, 2), r, int(S.median(x[1] for x in near) // 5 * 5), int(S.median(x[2] for x in near)))
    return out
def setf(b, k, v): return re.sub(r'(?m)^(%s[ \t]+)[^\r\n]*' % k, lambda m: m[1] + v, b, count=1)
SIGK = ('stat_health', 'stat_pri', 'stat_sec', 'stat_pri_armour', 'stat_mental', 'soldier', 'mount')
def sig(b): return tuple(re.sub(r'\s+', '', F(b, k)).lower() for k in SIGK)
def make(live_B, K, s, dn, models, used):
    u = s['unit']; don = dn[0]; kb = K[u]; b = live_B[don].replace('\r\n', '\n').rstrip()
    b = '\n'.join(l for l in b.split('\n') if l.strip() and not l.startswith((';', 'officer', 'era ', 'accent')))
    b = re.sub(r'(?m)^type[^\n]*', 'type             ' + u, b, count=1); b = setf(b, 'dictionary', '%s      ; %s (VKU)' % (dname(u), NAME.get(u, u)))
    if u == 'canoe':
        b = setf(b, 'ownership', ', '.join(s['owners'])); return b.replace('\n', '\r\n') + '\r\n'
    for k in ('category', 'class', 'voice_type', 'banner faction'): b = setf(b, k, F(kb, k)) if F(kb, k) and F(b, k) else b
    if re.search(r'(?m)^accent\s+Native', kb): b = b.replace('\nvoice_type', '\naccent           Native\nvoice_type', 1)
    b = re.sub(r'(?m)^soldier([ \t]+)[^,]+', lambda m: 'soldier' + m[1] + models[0], b, count=1)
    if F(kb, 'mount'): b = setf(b, 'mount', mount_of(u, F(kb, 'mount')))
    at = [x.strip() for x in F(kb, 'attributes').split(',')]; da = [x.strip() for x in F(b, 'attributes').split(',')]
    at = [x for x in at if x and x not in ('mercenary_unit', 'general_unit', 'general_unit_upgrade', 'command', 'free_upkeep_unit', 'gunpowder_unit', 'no_custom')] + [x for x in da if x in ('free_upkeep_unit', 'is_peasant', 'hardy', 'very_hardy')]
    if F(b, 'category') == 'infantry' and not any(x.startswith('can_phalanx') for x in da): at = [x for x in at if not x.startswith('can_phalanx')]
    b = setf(b, 'attributes', ', '.join(dict.fromkeys(at)))
    # weapon kind follows the model, numbers stay on the DLVA scale
    for k in ('stat_pri', 'stat_sec'):
        a, c = [x.strip() for x in F(b, k).split(',')], [x.strip() for x in F(kb, k).split(',')]
        if len(a) > 8 and len(c) > 8 and (a[2] == 'no') == (c[2] == 'no') and a[2] == 'no' and c[5] != 'no' and a[5] != 'no': a[7:9] = c[7:9]; b = setf(b, k, ', '.join(a))
    c = [x.strip() for x in F(b, 'stat_cost').split(',')]; c[1], c[2] = str(dn[3]), str(dn[4]); b = setf(b, 'stat_cost', ', '.join(c))   # price of live units of the same strength
    lv = [x.strip() for x in F(kb, 'armour_ug_levels').split(',')][:len(models)]
    while len(lv) < len(models): lv.append(str(int(lv[-1]) + 1))
    b = setf(b, 'armour_ug_levels', ', '.join(lv)); b = setf(b, 'armour_ug_models', ', '.join(models)); b = setf(b, 'ownership', ', '.join(dict.fromkeys(s['owners'] + ['slave'])))
    def num(x, key, i, d):
        p = [q.strip() for q in F(x, key).split(',')]; p[i] = str(max(1, int(p[i]) + d)); return setf(x, key, ', '.join(p))
    def stat_only(x): return re.sub(r'(?m)^(soldier[ \t]+)[^,]+', r'\1', x)
    mis = F(b, 'stat_pri').split(',')[2].strip() != 'no'; ch = 'stat_sec' if mis else 'stat_pri'; base_b = b
    for n, (mo, ar, sk, cg) in enumerate([(m, a, k, c) for m in (1, 0, -1, 2) for a in (0, 1, -1) for k in (0, 1, -1, 2) for c in (0, 1, -1, 2)]):
        x = num(num(num(num(base_b, 'stat_mental', 0, mo), 'stat_pri_armour', 0, ar) if F(base_b, 'stat_pri_armour')[0] != '0' else num(base_b, 'stat_mental', 0, mo), 'stat_pri_armour', 1, sk), ch, 1, cg)
        g = sig(stat_only(x))
        if g not in used: used.add(g); b = x; break
    else: raise SystemExit('no free stat signature for ' + u)
    return b.replace('\n', '\r\n') + '\r\n'

# ---------- models
def kmodels():
    out = {}
    for k in KING:
        for P in packs(k):
            e = 'mods/%s/data/unit_models/battle_models.modeldb' % k
            if e in P.entries:
                for m in parse(P.read(e).decode('latin-1'))[1]: out.setdefault(m['name'].lower(), (m, k))
    return out
w_str = lambda s: '%d %s' % (len(s), s) if s else '0'
def write_model(m):
    L = ['%s %s %d' % (w_str(m['name']), m['scale'], len(m['lods']))] + ['%s %s' % (w_str(f), d) for f, d in m['lods']]
    for k in ('tex', 'att'): L.append(str(len(m[k]))); L += ['\n'.join(w_str(x) for x in r) for r in m[k]]
    L.append(str(len(m['mounts'])))
    for ty, a, c, w1, w2 in m['mounts']: L += [' '.join(map(w_str, (ty, a, c)))] + [' '.join([str(len(w))] + [w_str(x) for x in w]) for w in (w1, w2)]
    L.append(' '.join(m.get('torch') or ['-1'] + ['0'] * 6) + ' '); return '\n'.join(L)
