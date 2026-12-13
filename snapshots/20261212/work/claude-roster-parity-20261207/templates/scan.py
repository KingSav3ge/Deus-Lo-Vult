"""Roster parity audit (read-only) on the live DLVA mod, 12-07.
Per faction: what it can recruit from EDB (with gates), role + tier per unit, ability scores from EDU stats.
Writes units.csv, faction_scores.csv, faction_roles.csv, parity.json.  py -3.13 parity.py"""
import os, re, csv, json, hashlib, statistics as S, collections
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'scan')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
HASH = {n: sha(os.path.join(D, n)) for n in ('export_descr_unit.txt', 'export_descr_buildings.txt', 'descr_sm_factions.txt')}

fac, rel = {}, {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
    elif len(w) > 1 and w[0] == 'religion' and cur: rel.setdefault(cur, w[1])
PLAY = [f for f in fac if f != 'slave']
cultures = set(fac.values())
def expand(ts):
    o = []
    for t in ts:
        t = t.strip().rstrip(',')
        if t in cultures: o += [f for f, c in fac.items() if c == t]
        elif t: o.append(t)
    return list(dict.fromkeys(o))

# ---------- EDU
txt = open(os.environ.get('EDU', os.path.join(D, 'export_descr_unit.txt')), encoding='latin-1').read()
def nums(s): return [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', s)]
U = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', txt):
    b = m.group(0)
    def g(k):
        mm = re.search(r'(?m)^%s\s+(.+)$' % k, b); return mm.group(1).split(';')[0].strip() if mm else ''
    t = m.group(1).strip()
    attr = {a.strip() for a in g('attributes').split(',')}
    pri = [x.strip() for x in g('stat_pri').split(',')]; sec = [x.strip() for x in g('stat_sec').split(',')]
    arm = nums(g('stat_pri_armour')); hp = nums(g('stat_health')) or [1]; mor = nums(g('stat_mental'))[:1] or [0]
    cost = nums(g('stat_cost')); sold = nums(g('soldier').split(',', 1)[1]) if ',' in g('soldier') else [0]
    def fl(a, i):
        try: return float(a[i])
        except Exception: return 0.0
    missile = pri[2] if len(pri) > 2 and pri[2] != 'no' else ''
    melee = max(fl(pri, 0) + 0.5 * fl(pri, 1) if not missile else 0, fl(sec, 0) + 0.5 * fl(sec, 1))
    mval = fl(pri, 0) * min(fl(pri, 3), 200) / 100.0 * min(fl(pri, 4), 40) / 30.0 if missile else 0
    defn = sum(arm[:3]) if arm else 0
    cat, cls = g('category').strip(), g('class').strip()
    gun = bool(re.search(r'bullet|gun|musket|arquebus|rocket|bomb', missile))
    if 'general_unit' in attr: role = 'general'
    elif cat == 'ship': role = 'naval'
    elif cat == 'siege' or g('engine') or 'handler' in b: role = 'siege'
    elif gun: role = 'gunpowder'
    elif cat == 'cavalry':
        role = 'missile_cav' if missile and cls in ('missile', 'skirmish') else ('shock_cav' if cls == 'heavy' else 'light_cav')
    else:
        if missile and cls in ('missile', 'skirmish'): role = 'missile_inf'
        elif cls == 'spearmen' or 'can_phalanx' in attr or re.search(r'\bspear|pike', ','.join(pri)): role = 'spear'
        else: role = 'melee_inf'
    ability = (melee + 0.8 * defn + 0.6 * mval + 0.4 * mor[0]) * (1 + 0.5 * (hp[0] - 1))
    U[t] = {'dict': g('dictionary').split()[0] if g('dictionary') else '', 'role': role, 'cat': cat, 'class': cls,
            'merc': 'mercenary_unit' in attr, 'own': set(expand(g('ownership').split(','))), 'melee': round(melee, 1),
            'defence': defn, 'missile': round(mval, 1), 'morale': mor[0], 'hp': hp[0], 'men': sold[0] if sold else 0,
            'cost': cost[1] if len(cost) > 1 else 0, 'upkeep': cost[2] if len(cost) > 2 else 0, 'ability': round(ability, 1)}
Ul = {k.lower(): k for k in U}
LAND = ['general', 'spear', 'melee_inf', 'missile_inf', 'gunpowder', 'light_cav', 'shock_cav', 'missile_cav', 'siege']

# ---------- EDB: recruit lines with building/level tier and gates
PRESENCE = {'governor_present', 'banneret_present', 'knight_present', 'commander_present', 'grandcross_present'}
edb = open(os.environ.get('EDB', os.path.join(D, 'export_descr_buildings.txt')), encoding='latin-1').read().splitlines()
rec_ai = collections.defaultdict(dict)
rec = collections.defaultdict(dict)   # faction -> unit -> best (tier, gate, building)
bld = None; levels = []; lvl = None
TIERN = {'early': 0, 'mid': 1, 'late': 2}
for l in edb:
    s = l.split(';')[0]
    m = re.match(r'\s*building\s+(\S+)', s)
    if m: bld = m.group(1); levels = []; lvl = None; continue
    m = re.match(r'\s*levels\s+(.+)', s)
    if m: levels = m.group(1).split(); continue
    m = re.match(r'\s*(\S+)\s+(?:city|castle)?\s*requires', s)
    if m and m.group(1) in levels: lvl = m.group(1); continue
    m = re.search(r'recruit_pool\s+"([^"]+)"', s)
    if not m or m.group(1).lower() not in Ul: continue
    t = Ul[m.group(1).lower()]
    fm = re.search(r'requires\s+factions\s*\{([^}]*)\}', s)
    who = [f for f in (expand(fm.group(1).split(',')) if fm else U[t]['own']) if f in U[t]['own']]
    i = levels.index(lvl) if lvl in levels else 0
    frac = i / (len(levels) - 1) if len(levels) > 1 else 0
    tier = 'early' if frac < 0.34 else ('mid' if frac < 0.67 else 'late')
    gates = []
    for neg, ev in re.findall(r'(not\s+)?event_counter\s+(\w+)', s):
        if ev in PRESENCE: continue
        if ev == 'is_the_ai': gates.append('player_only' if neg else 'ai_only')
        elif ev == 'gunpowder_discovered' and not neg: tier = 'late'
        elif ev.endswith('_never') and not neg: gates.append('locked')
        elif not neg: gates.append('event:' + ev)
    if re.search(r'hidden_resource|resource\s', s): gates.append('resource')
    if 'region_religion' in s: gates.append('religion')
    gate = 'open' if not gates or gates == ['religion'] or gates == ['player_only'] or gates == ['resource'] else ','.join(sorted(set(gates)))
    for f in who:
        if f == 'slave': continue
        old = rec[f].get(t)
        new = (TIERN[tier], gate, bld, lvl or (levels[0] if levels else ''))
        better = old is None or (old[1] != 'open' and gate == 'open') or (old[1] == gate and new[0] < old[0])
        if better: rec[f][t] = new
        if not any(g in ('player_only', 'locked') or g.startswith('event:') for g in gates):
            o2 = rec_ai[f].get(t)
            if o2 is None or new[0] < o2[0]: rec_ai[f][t] = new

# ---------- per faction scores
rows, rolerows = [], []
def med(x): return round(S.median(x), 1) if x else 0
for f in PLAY:
    units = {t: v for t, v in rec[f].items() if not U[t]['merc'] and U[t]['role'] != 'naval'}
    open_u = {t: v for t, v in units.items() if v[1] == 'open'}
    gated = {t: v for t, v in units.items() if v[1] != 'open'}
    roles = collections.defaultdict(list)
    for t in open_u: roles[U[t]['role']].append(t)
    for t, u in U.items():   # generals come from ownership (bodyguards are granted, not recruited)
        if u['role'] == 'general' and f in u['own'] and t not in roles['general']: roles['general'].append(t)
    filled = [r for r in LAND if roles.get(r)]
    tiers = collections.Counter(['early', 'mid', 'late'][v[0]] for v in open_u.values())
    best = {r: max(U[t]['ability'] for t in roles[r]) for r in filled}
    combat = [r for r in filled if r not in ('general', 'siege')]
    ab_best = round(S.mean(best[r] for r in combat), 1) if combat else 0
    ab_med = med([U[t]['ability'] for t in open_u if U[t]['role'] not in ('general', 'siege')])
    val = med([U[t]['ability'] * U[t]['men'] / max(U[t]['upkeep'], 1) for t in open_u if U[t]['role'] not in ('general', 'siege')])
    owned_unrec = sorted(t for t, u in U.items() if f in u['own'] and t not in rec[f] and not u['merc'] and u['role'] not in ('naval', 'general'))
    rows.append({'faction': f, 'culture': fac[f], 'religion': rel.get(f, ''), 'open_land_units': len(open_u), 'gated_units': len(gated),
                 'roles_filled': len(filled), 'missing_roles': ' '.join(r for r in LAND if r not in filled),
                 'early': tiers['early'], 'mid': tiers['mid'], 'late': tiers['late'],
                 'best_per_role_mean': ab_best, 'median_ability': ab_med, 'value_per_upkeep': val,
                 'owned_not_recruitable': len(owned_unrec), 'owned_not_recruitable_list': '; '.join(owned_unrec[:12]),
                 'gated_list': '; '.join('%s[%s]' % (t, v[1]) for t, v in sorted(gated.items())[:10])})
    for r in LAND:
        rolerows.append({'faction': f, 'role': r, 'count': len(roles.get(r, [])), 'best': best.get(r, 0),
                         'median': med([U[t]['ability'] for t in roles.get(r, [])]), 'units': '; '.join(sorted(roles.get(r, [])))})
def wcsv(n, rs):
    with open(os.path.join(HERE, n), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=list(rs[0].keys())); w.writeheader(); w.writerows(rs)
wcsv('faction_scores.csv', rows); wcsv('faction_roles.csv', rolerows)
wcsv('units.csv', [dict({'type': t}, **{k: (', '.join(sorted(v)) if isinstance(v, set) else v) for k, v in u.items()}) for t, u in U.items()])
json.dump({'hash': HASH, 'rec': {f: {t: list(v) for t, v in d.items()} for f, d in rec.items()}}, open(os.path.join(HERE, 'parity.json'), 'w'))
c = [r['open_land_units'] for r in rows]; a = [r['best_per_role_mean'] for r in rows]
q = lambda x, p: sorted(x)[int(p * (len(x) - 1))]
print('hash', HASH)
print('count: min %d p10 %d median %d p90 %d max %d' % (min(c), q(c, .1), S.median(c), q(c, .9), max(c)))
print('ability: min %.1f p10 %.1f median %.1f p90 %.1f max %.1f' % (min(a), q(a, .1), S.median(a), q(a, .9), max(a)))
print('roles filled dist', collections.Counter(r['roles_filled'] for r in rows))
print('no late', sum(1 for r in rows if r['late'] == 0), 'owned-not-recruitable total', sum(r['owned_not_recruitable'] for r in rows))

json.dump({'rec_ai': {f: {t: list(v) for t, v in d.items()} for f, d in rec_ai.items()},
           'fac': fac, 'rel': rel, 'U': {t: dict(u, own=sorted(u['own'])) for t, u in U.items()}}, open(os.path.join(HERE, 'ai.json'), 'w'))
