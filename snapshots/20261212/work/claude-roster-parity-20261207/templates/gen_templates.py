"""Generate PLAYSTYLES.csv, army_templates.json, roster_audit.csv and TEMPLATES.md from the parity2 stage scan.
Run scan.py first (EDU/EDB env vars -> parity2 stage), then:  py -3.13 gen_templates.py
Reads scan/ai.json (AI-recruitable lines: no player_only / locked / merc-event gate) and ../parity2/rescore/parity.json (player view)."""
import json, csv, math, os, sys, statistics as S, collections as C
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'parity2'))
import design  # SIG: faction -> (local name, base unit, tweak)

A = json.load(open(os.path.join(HERE, 'scan', 'ai.json')))
P = json.load(open(os.environ.get('PARITY_JSON') or os.path.join(HERE, '..', 'parity3', 'rescore', 'parity.json')))['rec']
U, FAC, REL, RAI = A['U'], A['fac'], A['rel'], A['rec_ai']
FACTIONS = sorted(f for f in FAC if f != 'slave')
LAND = ['spear', 'melee_inf', 'missile_inf', 'gunpowder', 'light_cav', 'shock_cav', 'missile_cav', 'siege']
COMBAT = [r for r in LAND if r != 'siege']
ERAS = [{'name': 'early', 'from': 1180, 'to': 1250}, {'name': 'high', 'from': 1250, 'to': 1400}, {'name': 'late', 'from': 1400, 'to': 1699}]
PURPOSES = ['field', 'shock', 'missile', 'siege', 'defence', 'raid', 'relief', 'levy', 'naval']
TAGS = {
    'heavy_shock': 'Armoured lance charge decides battles; knights and heavy cavalry lead the army.',
    'missile_line': 'Massed foot archers or crossbowmen shoot from behind a held line.',
    'horse_archer_mix': 'Mounted archers wear the enemy down, then heavy horse charges.',
    'horde': 'Mostly cavalry: fast and hard-hitting in the open, weak at holding ground and sieges.',
    'infantry_wall': 'Spears and pikes hold the line; cavalry and missiles work around it.',
    'heavy_infantry': 'Armoured swordsmen and axemen win the melee on foot.',
    'skirmish': 'Javelins and light foot harass, ambush and avoid a pitched slog.',
    'raider_cavalry': 'Light horse for raids, pursuit and flanking; few heavy troops.',
    'gunpowder': 'Takes up handguns and guns early in the late era.',
    'levy_host': 'Large numbers of cheap troops; quantity over quality.',
    'elite_core': 'Few unit types but very strong ones carry the army.',
    'naval': 'Fleet strength matters as much as the field army.',
    'siege_train': 'Strong engines; takes walled cities well.',
}
TAG_PURPOSE = {'heavy_shock': 'shock', 'missile_line': 'missile', 'horse_archer_mix': 'missile', 'horde': 'raid',
               'infantry_wall': 'defence', 'heavy_infantry': 'field', 'skirmish': 'raid', 'raider_cavalry': 'raid',
               'gunpowder': 'missile', 'levy_host': 'levy', 'elite_core': 'shock', 'naval': 'naval', 'siege_train': 'siege'}
# purpose weights the AI thread can paste into build_armies.W_PLAY
TAG_WEIGHTS = {'heavy_shock': {'shock': 1.4, 'field': 1.1}, 'missile_line': {'missile': 1.3, 'field': 1.2, 'defence': 1.1},
               'horse_archer_mix': {'raid': 1.3, 'field': 1.2, 'missile': 1.2}, 'horde': {'raid': 1.5, 'shock': 1.2, 'siege': 0.7},
               'infantry_wall': {'defence': 1.3, 'field': 1.2}, 'heavy_infantry': {'field': 1.3, 'siege': 1.1},
               'skirmish': {'raid': 1.3, 'missile': 1.2, 'relief': 1.1}, 'raider_cavalry': {'raid': 1.5, 'relief': 1.2},
               'gunpowder': {'missile': 1.3, 'siege': 1.2}, 'levy_host': {'levy': 1.4, 'defence': 1.2},
               'elite_core': {'shock': 1.3, 'field': 1.2, 'levy': 0.7}, 'naval': {'naval': 1.5}, 'siege_train': {'siege': 1.4}}
ROLE_TAG = {'shock_cav': 'heavy_shock', 'missile_inf': 'missile_line', 'missile_cav': 'horse_archer_mix', 'spear': 'infantry_wall',
            'melee_inf': 'heavy_infantry', 'light_cav': 'raider_cavalry', 'gunpowder': 'gunpowder', 'siege': 'siege_train', 'naval': 'naval'}
LABEL = {'spear': 'spears', 'melee_inf': 'heavy foot', 'missile_inf': 'foot missiles', 'gunpowder': 'gunpowder', 'light_cav': 'light horse',
         'shock_cav': 'heavy cavalry', 'missile_cav': 'horse archers', 'siege': 'siege engines', 'naval': 'fleet'}
# 19 slots: the 20th is the general's own bodyguard
TAGCOMP = {
    'heavy_shock':      {'spear': 4, 'melee_inf': 3, 'missile_inf': 4, 'shock_cav': 5, 'light_cav': 1, 'missile_cav': 1, 'gunpowder': 1},
    'missile_line':     {'spear': 4, 'melee_inf': 3, 'missile_inf': 7, 'shock_cav': 3, 'light_cav': 1, 'gunpowder': 1},
    'horse_archer_mix': {'spear': 3, 'melee_inf': 2, 'missile_inf': 3, 'shock_cav': 4, 'light_cav': 1, 'missile_cav': 6},
    'horde':            {'spear': 1, 'melee_inf': 1, 'missile_inf': 2, 'shock_cav': 5, 'light_cav': 3, 'missile_cav': 7},
    'infantry_wall':    {'spear': 7, 'melee_inf': 3, 'missile_inf': 4, 'shock_cav': 3, 'light_cav': 1, 'gunpowder': 1},
    'heavy_infantry':   {'spear': 3, 'melee_inf': 7, 'missile_inf': 4, 'shock_cav': 3, 'light_cav': 1, 'gunpowder': 1},
    'skirmish':         {'spear': 4, 'melee_inf': 4, 'missile_inf': 6, 'shock_cav': 2, 'light_cav': 2, 'missile_cav': 1},
    'raider_cavalry':   {'spear': 3, 'melee_inf': 3, 'missile_inf': 3, 'shock_cav': 3, 'light_cav': 5, 'missile_cav': 2},
    'gunpowder':        {'spear': 4, 'melee_inf': 3, 'missile_inf': 3, 'shock_cav': 3, 'light_cav': 1, 'gunpowder': 5},
    'levy_host':        {'spear': 6, 'melee_inf': 5, 'missile_inf': 5, 'shock_cav': 2, 'light_cav': 1},
    'elite_core':       {'spear': 4, 'melee_inf': 4, 'missile_inf': 4, 'shock_cav': 4, 'light_cav': 1, 'missile_cav': 2},
}
SIEGECOMP = {'siege': 3, 'spear': 4, 'melee_inf': 5, 'missile_inf': 5, 'shock_cav': 2}
QUICK = {'relief': {'spear': 2, 'missile_inf': 2, 'shock_cav': 2, 'light_cav': 1, 'missile_cav': 1},
         'raid': {'light_cav': 3, 'missile_cav': 3, 'missile_inf': 1, 'melee_inf': 1},
         'siege': {'siege': 2, 'melee_inf': 3, 'missile_inf': 2, 'spear': 1},
         'defence': {'spear': 4, 'missile_inf': 3, 'melee_inf': 1}}
SUB = {'shock_cav': ['light_cav', 'missile_cav', 'melee_inf'], 'light_cav': ['missile_cav', 'shock_cav', 'melee_inf'],
       'missile_cav': ['light_cav', 'missile_inf', 'shock_cav'], 'spear': ['melee_inf', 'missile_inf'],
       'melee_inf': ['spear', 'missile_inf'], 'missile_inf': ['missile_cav', 'gunpowder', 'spear'],
       'gunpowder': ['missile_inf', 'missile_cav'], 'siege': []}
TIERW = ['early', 'mid', 'late']
_L = open(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules\dlva_ai_reigns.nut', encoding='utf-8').read().splitlines()
_i = next(i for i, l in enumerate(_L) if l.startswith('local DATA = {'))
_e = next(j for j in range(_i, len(_L)) if _L[j] == '}')
RD = json.loads('{' + chr(10).join(_L[_i + 1:_e + 1]))
REIGN_GROUP = {f: g for g, ts in RD['type_groups'].items() for f, v in RD['factions'].items() if v['type'] in ts}


GUN_ENGINE = __import__('re').compile(r'bombard|cannon|mortar|ribault|culverin|serpentine|basilisk|rocket|monster', __import__('re').I)


def roster(f, era=2, ai=True):
    src = RAI.get(f, {}) if ai else P.get(f, {})
    return {t: v for t, v in src.items() if t in U and not U[t]['merc'] and U[t]['role'] != 'general' and v[0] <= era
            and (U[t]['role'] != 'gunpowder' or era == 2) and (era == 2 or not GUN_ENGINE.search(t))}


def byrole(rs):
    d = C.defaultdict(list)
    for t in rs: d[U[t]['role']].append(t)
    return d


# ---------- features
feat = {}
for f in FACTIONS:
    br = byrole(roster(f))
    feat[f] = {r: (max(U[t]['ability'] for t in br[r]) if br[r] else 0, len(br[r])) for r in LAND + ['naval']}
    feat[f]['_n'] = sum(len(br[r]) for r in LAND)
    feat[f]['_med'] = S.median([U[t]['ability'] for r in COMBAT for t in br[r]] or [0])
    feat[f]['_jav'] = sum(1 for t in br['missile_inf'] if U[t]['class'] == 'skirmish')
gmed = {r: S.median([feat[f][r][0] for f in FACTIONS if feat[f][r][1]] or [1]) for r in LAND + ['naval']}
cult = C.defaultdict(list)
for f in FACTIONS: cult[FAC[f]].append(f)
cmed = {(c, r): S.median([feat[f][r][0] for f in fs if feat[f][r][1]] or [gmed[r]]) for c, fs in cult.items() for r in LAND + ['naval']}
ccnt = {(c, r): S.median([feat[f][r][1] for f in fs] or [1]) for c, fs in cult.items() for r in LAND + ['naval']}
n_med = S.median(feat[f]['_n'] for f in FACTIONS)
gmed_all = S.median(feat[f]['_med'] for f in FACTIONS)
best_mean = {f: S.mean([feat[f][r][0] for r in COMBAT if feat[f][r][1]] or [0]) for f in FACTIONS}
p75 = sorted(best_mean.values())[int(.75 * (len(FACTIONS) - 1))]


gsd = {r: (S.pstdev([feat[f][r][0] for f in FACTIONS if feat[f][r][1]]) or 1) for r in LAND + ['naval']}
gmean = {r: S.mean([feat[f][r][0] for f in FACTIONS if feat[f][r][1]] or [0]) for r in LAND + ['naval']}
cmean = {(c, r): S.mean([feat[f][r][0] for f in fs if feat[f][r][1]] or [gmean[r]]) for c, fs in cult.items() for r in LAND + ['naval']}
nmean = {r: S.mean(feat[f][r][1] for f in FACTIONS) for r in LAND + ['naval']}
nsd = {r: (S.pstdev([feat[f][r][1] for f in FACTIONS]) or 1) for r in LAND + ['naval']}

shmean = {r: S.mean(feat[f][r][1] / max(feat[f]['_n'], 1) for f in FACTIONS) for r in LAND + ['naval']}
shsd = {r: (S.pstdev([feat[f][r][1] / max(feat[f]['_n'], 1) for f in FACTIONS]) or 1) for r in LAND + ['naval']}


def score(f, r):
    b, n = feat[f][r]
    if not n: return -99
    cn = S.mean(feat[g][r][1] for g in cult[FAC[f]])
    sh = n / max(feat[f]['_n'], 1)
    prior = {'missile_cav': 1.2, 'light_cav': 0.4}.get(r, 0) if FAC[f] == 'steppe' else 0
    return prior + 0.8 * (sh - shmean[r]) / shsd[r] + 0.5 * (b - gmean[r]) / gsd[r] + 1.0 * (b - cmean[(FAC[f], r)]) / gsd[r] + 0.3 * (n - nmean[r]) / nsd[r] + 0.3 * (n - cn) / nsd[r]


def owners(t): return len([o for o in U[t]['own'] if o != 'slave'])


def sig_units(f, prim_roles=()):
    out = []
    if f in design.SIG:
        t = 'DLVA %s %s' % (f, design.SIG[f][1])
        if t in U: out.append(t)
    rs = roster(f, ai=False)
    rare = sorted((t for t in rs if t not in out and U[t]['role'] not in ('naval', 'siege')),
                  key=lambda t: (owners(t), U[t]['role'] not in prim_roles, -U[t]['ability'], t))
    return (out + rare)[:3]


play = {}
for f in FACTIONS:
    sc = {r: score(f, r) for r in COMBAT}
    order = sorted(sc, key=lambda r: (-sc[r], r))
    tags = []
    cav = sum(feat[f][r][1] for r in ('light_cav', 'shock_cav', 'missile_cav'))
    if feat[f]['missile_cav'][1] >= 2 and cav >= 0.45 * max(feat[f]['_n'], 1): tags.append('horde')
    for r in order:
        t = ROLE_TAG[r]
        if t == 'missile_line' and feat[f]['_jav'] * 2 > feat[f]['missile_inf'][1]: t = 'skirmish'
        if sc[r] > -99 and t not in tags: tags.append(t)
    if tags[0] == 'gunpowder' and len(tags) > 1: tags[0], tags[1] = tags[1], tags[0]   # a late-era arm, not a 1180 identity
    prim = tags[0]
    if feat[f]['_n'] >= n_med and feat[f]['_med'] < 0.92 * gmed_all and prim not in ('horde',): prim = 'levy_host'
    elif feat[f]['_n'] < 0.8 * n_med and best_mean[f] >= p75: prim = 'elite_core'
    if REIGN_GROUP.get(f) == 'steppe' and feat[f]['missile_cav'][1] and prim not in ('horde', 'horse_archer_mix'): prim = 'horse_archer_mix'
    sec = next(t for t in tags + ['heavy_infantry'] if t != prim)
    if REIGN_GROUP.get(f) == 'sea' and feat[f]['naval'][1]: sec = 'naval'
    strong = [r for r in sorted(LAND + ['naval'], key=lambda r: -(feat[f][r][0] / gmed[r] if feat[f][r][1] else 0))
              if feat[f][r][1] and feat[f][r][0] >= 1.06 * gmed[r]][:3]
    weak = [r for r in COMBAT if not feat[f][r][1] and r != 'gunpowder'] + \
           [r for r in sorted(COMBAT, key=lambda r: feat[f][r][0] / gmed[r]) if feat[f][r][1] and feat[f][r][0] < 0.9 * gmed[r]]
    sw = ['%s (best %.0f vs %.0f median)' % (LABEL[r], feat[f][r][0], gmed[r]) for r in strong]
    if feat[f]['_n'] >= 1.25 * n_med: sw.append('deep roster (%d types)' % feat[f]['_n'])
    ww = [('no ' if not feat[f][r][1] else 'weak ') + LABEL[r] for r in weak][:3]
    if not feat[f]['gunpowder'][1]: ww.append('no gunpowder')
    if not feat[f]['naval'][1]: ww.append('no ships')
    if feat[f]['_n'] < 0.8 * n_med: ww.append('small roster (%d types)' % feat[f]['_n'])
    play[f] = {'tags': [prim] + [t for t in tags if t != prim], 'tag': prim, 'secondary_tag': sec, 'sig': sig_units(f, [r for r, t in ROLE_TAG.items() if t in (prim, sec)]), 'str': sw or ['balanced; no standout arm'], 'weak': ww[:4] or ['none stands out']}

# identical AI rosters: give each member its own doctrine (tag pair) so the AI fields them differently
grp = C.defaultdict(list)
for f in FACTIONS: grp[frozenset(t for t in RAI.get(f, {}) if not U[t]['merc'])].append(f)
GROUP = {}
for i, fs in enumerate(sorted((sorted(v) for v in grp.values() if len(v) > 1), key=lambda v: v[0])):
    tl = play[fs[0]]['tags'][:5]
    pairs = sorted(((a, b) for a in tl for b in tl if a != b), key=lambda ab: (tl.index(ab[0]) > 0, tl.index(ab[0]) + tl.index(ab[1]), tl.index(ab[0])))
    for j, f in enumerate(fs):
        GROUP[f] = '+'.join(fs) if len(fs) <= 3 else '%s and %d others' % (fs[0], len(fs) - 1)
        play[f]['tag'], play[f]['secondary_tag'] = pairs[j % len(pairs)]


# last pass: no two factions share tag pair + signature set
seen = set()
for f in FACTIONS:
    p = play[f]
    k = (p['tag'], p['secondary_tag'], tuple(p['sig']))
    if k in seen:
        tl = p['tags'][:6]
        for a, b in sorted(((a, b) for a in tl for b in tl if a != b), key=lambda ab: (tl.index(ab[0]) > 0, tl.index(ab[0]) + tl.index(ab[1]))):
            if (a, b, tuple(p['sig'])) not in seen: p['tag'], p['secondary_tag'] = a, b; break
        k = (p['tag'], p['secondary_tag'], tuple(p['sig']))
    seen.add(k)


# ---------- templates
def fill(f, era, comp, purpose, lead=()):
    rs = roster(f, era)
    br = byrole(rs)
    allr = byrole(roster(f, 2))
    counts = C.Counter()
    for r, n in comp.items():
        if r == 'gunpowder' and era < 2: r = 'missile_inf'
        tgt = r if br[r] else next((s for s in SUB[r] if br[s]), None)
        if tgt: counts[tgt] += n
    slots = {}
    for t in lead:   # signature-led: the faction's signature units take up to 3 places of their role
        r = U[t]['role'] if t in U else None
        if t in rs and counts.get(r, 0) > 0:
            c = min(3, counts[r]); counts[r] -= c; v = rs[t]
            fb = sorted((x for x in br[r] if x != t), key=lambda x: (rs[x][0], -U[x]['ability']))[:3]
            slots[t] = {'type': t, 'count': c, 'role': r, 'fallback': fb, 'min_building': {'building': v[2], 'level': v[3]}}
    for r, n in counts.items():
        if n <= 0: continue
        key = (lambda t: (U[t]['ability'] / max(U[t]['cost'], 1), U[t]['ability'])) if purpose == 'levy' else (lambda t: (U[t]['ability'], -U[t]['cost']))
        cand = sorted(br[r], key=key, reverse=True)
        cand = [t for t in cand if not rs[t][2].startswith('guild_')] + [t for t in cand if rs[t][2].startswith('guild_')]
        k = 3 if n >= 6 and len(cand) >= 3 else (2 if n >= 3 and len(cand) >= 2 else 1)
        parts = [n // k + (1 if i < n % k else 0) for i in range(k)]
        for t, c in zip(cand, parts):
            if t in slots: slots[t]['count'] += c; continue
            fb = sorted((x for x in br[r] if x != t), key=lambda x: (rs[x][0], -U[x]['ability']))[:3]
            if not fb:
                for s in SUB[r]:
                    if br[s]: fb = sorted(br[s], key=lambda x: (rs[x][0], -U[x]['ability']))[:2]; break
            v = rs[t]
            slots[t] = {'type': t, 'count': c, 'role': r, 'fallback': fb, 'min_building': {'building': v[2], 'level': v[3]}}
    out = list(slots.values())
    tgt = sum(comp.values())
    i = 0
    while out and sum(u['count'] for u in out) < tgt:
        out[i % len(out)]['count'] += 1; i += 1
    return out


def blend(a, b, wa=0.6):
    keys = set(a) | set(b)
    raw = {k: wa * a.get(k, 0) + (1 - wa) * b.get(k, 0) for k in keys}
    out = {k: int(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: -(raw[k] - int(raw[k])))[:19 - sum(out.values())]: out[k] += 1
    return {k: v for k, v in out.items() if v}


def ships(f, era):
    return sorted((t for t, v in RAI.get(f, {}).items() if t in U and U[t]['role'] == 'naval' and v[0] <= era),
                  key=lambda t: -U[t]['ability'])


T = {}
issues = []
for f in FACTIONS:
    p = play[f]
    prim = TAGCOMP.get(p['tag'], TAGCOMP['heavy_infantry'])
    secc = TAGCOMP.get(p['secondary_tag'], TAGCOMP['heavy_infantry'])
    sig = p['sig']
    se0 = bool(byrole(roster(f, 0))['siege'])
    plan = [('core', 0, 'field', prim, 0.7), ('core', 0, TAG_PURPOSE[p['tag']], prim, 0.9, sig),
            ('core', 0, TAG_PURPOSE.get(p['secondary_tag'], 'field') if p['secondary_tag'] not in ('naval', 'siege_train') else 'field', blend(secc, prim), 0.6, sig)]
    if se0: plan.append(('core', 0, 'siege', SIEGECOMP, 0.5))
    plan += [('core', 1, TAG_PURPOSE[p['tag']], prim, 1.0, sig),
            ('core', 2, TAG_PURPOSE.get(p['secondary_tag'], 'field') if p['secondary_tag'] not in ('naval', 'siege_train') else 'field', blend(prim, secc), 0.85)]
    se = 1 if byrole(roster(f, 1))['siege'] else (2 if byrole(roster(f, 2))['siege'] else None)
    if se is not None: plan.append(('core', se, 'siege', SIEGECOMP, 0.55))
    fast = 'raid' in (TAG_PURPOSE[p['tag']], TAG_PURPOSE.get(p['secondary_tag']))
    plan += [('quick', 0, 'relief', QUICK['relief'], 0.6), ('quick', 0, 'raid', QUICK['raid'], 0.65 if fast else 0.45)]
    plan.append(('quick', se, 'siege', QUICK['siege'], 0.5) if se is not None else ('quick', 0, 'defence', QUICK['defence'], 0.5))
    out, ids = [], set()
    for item in plan:
        kind, era, purpose, comp, w = item[:5]
        units = fill(f, era, comp, purpose, item[5] if len(item) > 5 else ())
        if not units: issues.append('%s: %s %s %s empty' % (f, kind, purpose, ERAS[era]['name'])); continue
        tid = '%s_%s_%s' % (purpose, ERAS[era]['name'], kind)
        if any(o['id'] == tid for o in out):
            if [u['type'] for u in units] == [u['type'] for o in out if o['id'] == tid for u in o['units']]: continue   # same army twice
            n = 2
            while any(o['id'] == '%s_%d' % (tid, n) for o in out): n += 1
            tid = '%s_%d' % (tid, n)
        out.append({'id': tid, 'kind': kind, 'era': ERAS[era], 'purpose': purpose, 'weight': w, 'units': units})
    for era, n, w in ((0, 4, 0.5), (2, 6, 0.5)):
        sh = ships(f, era)
        if not sh: continue
        w = 0.9 if 'naval' in (p['tag'], p['secondary_tag']) else w
        k = min(len(sh), 2 if n == 4 else 3)
        parts = [n // k + (1 if i < n % k else 0) for i in range(k)]
        us = [{'type': t, 'count': c, 'role': 'naval', 'fallback': [x for x in ships(f, 0) if x != t][:2],
               'min_building': {'building': RAI[f][t][2], 'level': RAI[f][t][3]}} for t, c in zip(sh, parts)]
        if era == 2 and out and out[-1]['kind'] == 'naval' and [u['type'] for u in out[-1]['units']] == [u['type'] for u in us][:len(out[-1]['units'])] and len(sh) <= 2:
            continue
        out.append({'id': 'naval_%s' % ERAS[era]['name'], 'kind': 'naval', 'era': ERAS[era], 'purpose': 'naval', 'weight': w, 'units': us})
    for tp in out:
        if tp['kind'] != 'naval':
            n = sum(u['count'] for u in tp['units'])
            if tp['kind'] == 'core' and n != 19: issues.append('%s/%s: %d slots' % (f, tp['id'], n))
    T[f] = out

doc = {'_about': 'DLVA AI army templates from Builds and Units (roster parity 2 stage). Units are AI-recruitable EDB lines '
                 '(no player_only / locked / mercenary-event gate) on the parity2 staged EDU+EDB. Core stacks are 19 units: '
                 'the 20th slot is the general. era.from/to are campaign years; a unit appears in an era when its EDB level tier '
                 '(early/mid/late position in its chain) is at or below the era; gunpowder units only in late.',
       'schema_version': 1, 'eras': ERAS, 'purposes': PURPOSES, 'playstyle_tags': TAGS}
doc.update(T)
json.dump(doc, open(os.path.join(HERE, 'army_templates.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

with open(os.path.join(HERE, 'PLAYSTYLES.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['faction', 'culture', 'tag', 'secondary_tag', 'signature_units', 'strengths', 'weaknesses', 'shared_roster_with'])
    for f in FACTIONS:
        p = play[f]
        w.writerow([f, FAC[f], p['tag'], p['secondary_tag'], '; '.join(p['sig']), '; '.join(p['str']), '; '.join(p['weak']), GROUP.get(f, '')])

with open(os.path.join(HERE, 'roster_audit.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['faction', 'culture', 'unit', 'role', 'tier', 'ai_recruitable', 'player_recruitable', 'building', 'level',
                'ability', 'cost', 'upkeep', 'signature'])
    for f in FACTIONS:
        ai, pl = RAI.get(f, {}), P.get(f, {})
        for t in sorted(set(ai) | set(pl), key=lambda t: (U[t]['role'], t)):
            if U[t]['merc']: continue
            v = ai.get(t) or pl.get(t)
            w.writerow([f, FAC[f], t, U[t]['role'], TIERW[v[0]], 'yes' if t in ai else 'no', 'yes' if pl.get(t, [0, ''])[1] == 'open' else 'no',
                        v[2], v[3], U[t]['ability'], U[t]['cost'], U[t]['upkeep'], 'yes' if t in play[f]['sig'] else ''])

# distinctness
key = C.Counter((p['tag'], p['secondary_tag'], tuple(p['sig'])) for p in play.values())
dups = sorted(f for f in FACTIONS if key[(play[f]['tag'], play[f]['secondary_tag'], tuple(play[f]['sig']))] > 1)
pair = C.Counter((p['tag'], p['secondary_tag']) for p in play.values())
summary = {'factions': len(T), 'templates': sum(len(v) for v in T.values()),
           'by_kind': C.Counter(tp['kind'] for v in T.values() for tp in v),
           'tags': C.Counter(p['tag'] for p in play.values()), 'tag_pairs': len(pair),
           'no_signature': [f for f in FACTIONS if not play[f]['sig']], 'not_distinct': dups, 'shared_roster_factions': len(GROUP), 'issues': issues}
json.dump(summary, open(os.path.join(HERE, 'summary.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in summary.items() if k not in ('not_distinct',)}, indent=0)[:3000])
print('not distinct', len(dups), dups[:40])
