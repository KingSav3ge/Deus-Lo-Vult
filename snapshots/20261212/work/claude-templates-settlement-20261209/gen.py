"""Army templates with settlement_type (12-09). Reads only; writes this folder.
  py -3.13 -B gen.py
Input: the live templates (claude-roster-parity-20261207/templates/army_templates.json), PLAYSTYLES.csv, live EDU, and the
early-recruit STAGED EDB (claude-early-recruit-20261209/stage), i.e. it assumes that stage is installed.
Output: templates/army_templates.json (every template gets "settlement_type": castle | city | either, plus "settlement_cover"),
plus per faction and per starting settlement type it holds: one early core (19) and one early quick (8) built ONLY from land units
recruitable by turn 6 at that settlement type (starting buildings + one cheap build there, cost <= min(treasury, 3000)).
Older templates are kept unchanged apart from the two new keys. Also SHARES.csv and SUMMARY.json."""
import os, sys, re, json, csv, collections as C, statistics as S
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(W, 'claude-early-recruit-20261209'))
import sim
SRC = os.path.join(W, 'claude-roster-parity-20261207', 'templates')
EDB_STAGE = os.environ.get('DLVA_EDB') or os.path.join(W, 'claude-early-recruit-20261209', 'stage', 'export_descr_buildings.txt')
STRAT_STAGE = os.environ.get('DLVA_STRAT')   # optional staged descr_strat (e.g. the historical-castles stage)
OUT = os.environ.get('DLVA_OUT') or HERE
ROLES = ['general', 'spear', 'melee_inf', 'missile_inf', 'gunpowder', 'light_cav', 'shock_cav', 'missile_cav', 'siege', 'naval']
LAND = ['spear', 'melee_inf', 'missile_inf', 'gunpowder', 'light_cav', 'shock_cav', 'missile_cav']
EARLY = {'name': 'early', 'from': 1180, 'to': 1250}
TAGCOMP = {   # copied from gen_templates.py (19 slots)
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
QUICK = {'spear': 2, 'missile_inf': 2, 'shock_cav': 2, 'light_cav': 1, 'missile_cav': 1}
SUB = {'shock_cav': ['light_cav', 'missile_cav', 'melee_inf'], 'light_cav': ['missile_cav', 'shock_cav', 'melee_inf'],
       'missile_cav': ['light_cav', 'missile_inf', 'shock_cav'], 'spear': ['melee_inf', 'missile_inf'],
       'melee_inf': ['spear', 'missile_inf'], 'missile_inf': ['missile_cav', 'spear'], 'gunpowder': ['missile_inf', 'missile_cav']}
TAG_PURPOSE = {'heavy_shock': 'shock', 'missile_line': 'missile', 'horse_archer_mix': 'missile', 'horde': 'raid', 'infantry_wall': 'defence',
               'heavy_infantry': 'field', 'skirmish': 'raid', 'raider_cavalry': 'raid', 'gunpowder': 'missile', 'levy_host': 'levy',
               'elite_core': 'shock', 'naval': 'naval', 'siege_train': 'siege'}

ns = {'__file__': os.path.join(W, 'claude-donor-survey-20261209', 'survey.py')}
exec(compile(open(ns['__file__'], encoding='utf-8').read().split('LIVE = edu(')[0], 'survey-head', 'exec'), ns)
EDU = ns['edu'](os.path.join(sim.MOD, 'export_descr_unit.txt')); power = ns['power']
world = sim.World(open(EDB_STAGE, 'rb').read().decode('latin-1'))
if STRAT_STAGE: world.st = sim.strat(sim.rd(STRAT_STAGE))
world_live = sim.World()


def role_of(u):   # as build_armies.role_of for units not in templates
    e = EDU.get(u)
    if not e: return None
    c, k, at = e['cat'], e['cls'], e['attrs']
    if 'general_unit' in at: return 'general'
    if c == 'siege': return 'siege'
    if c == 'ship': return 'naval'
    if c in ('non_combatant', ''): return None
    if 'gunpowder_unit' in at: return 'gunpowder'
    if c == 'cavalry': return 'missile_cav' if k in ('missile', 'skirmish') else ('light_cav' if k == 'light' else 'shock_cav')
    return 'missile_inf' if k in ('missile', 'skirmish') else ('spear' if k == 'spearmen' else 'melee_inf')


def owned(u, f):
    o = set(EDU.get(u, {}).get('owners', []))
    return f in o or world.cult.get(f) in o


def kinds_ever(w, f):
    """{unit: {'castle','city'}}: settlement types where some EDB pool can recruit the unit for f (faction/culture gate only)"""
    out = C.defaultdict(set)
    for ch, Cc in w.edb.items():
        for lv, L in Cc['lv'].items():
            for u, *_r, req in L['pools']:
                fm = re.search(r'factions\s*\{([^}]*)\}', req)
                names = {x.strip() for x in fm.group(1).split(',')} if fm else {'all'}
                if f in names or w.cult.get(f) in names or 'all' in names: out[u].add(L['type'])
    return out


def by_turn_kind(w, f, kind, turns=6):
    """land units f can recruit by `turns` at its starting settlements of `kind`: starting buildings + the one cheap build there
    that adds the most land unit types (new roles first)"""
    st = w.st[f]; got = {}
    for s in st['sets']:
        if ('castle' if s['castle'] else 'city') != kind: continue
        reg = w.regs.get(s['region'], (set(), {}))
        for ch, lv in s['b'].items():
            L = w.edb.get(ch, {}).get('lv', {}).get(lv)
            if not L: continue
            for u, ini, rep, mx, req in L['pools']:
                if not sim.holds(req, f, w.cult, reg): continue
                t = sim.pool_turn(ini, rep, mx)
                if t is not None and t <= turns and (u not in got or t < got[u]): got[u] = t
    land = lambda d: {u: t for u, t in d.items() if role_of(u) in LAND and owned(u, f)}
    got = land(got); roles = {role_of(u) for u in got}; best = (0, None, {})
    for i, ch, n, con, cost in w.builds(f):
        s = st['sets'][i]
        if ('castle' if s['castle'] else 'city') != kind: continue
        reg = w.regs.get(s['region'], (set(), {})); add = {}
        for u, ini, rep, mx, req in w.edb[ch]['lv'][n]['pools']:
            if u in got or not sim.holds(req, f, w.cult, reg): continue
            t = sim.pool_turn(ini, rep, mx)
            if t is not None and con + t <= turns: add[u] = con + t
        add = land(add)
        score = len({role_of(u) for u in add} - roles) * 100 + len(add)
        if score > best[0]: best = (score, {'region': s['region'], 'building': ch, 'level': n, 'cost': cost, 'turns': con}, add)
    got.update(best[2])
    return got, best[1]


def fill(avail, comp):
    br = C.defaultdict(list)
    for u in avail: br[role_of(u)].append(u)
    for r in br: br[r].sort(key=lambda u: (-power(EDU[u]), EDU[u]['cost'], u))
    counts = C.Counter()
    for r, n in comp.items():
        tgt = r if br[r] else next((s for s in SUB.get(r, []) if br[s]), None)
        if tgt is None: tgt = max(br, key=lambda x: (len(br[x]), x)) if br else None
        if tgt: counts[tgt] += n
    out = []
    for r in sorted(counts, key=ROLES.index):
        n, cand = counts[r], br[r]
        k = min(len(cand), 3 if n >= 6 else (2 if n >= 3 else 1))
        for i, u in enumerate(cand[:k]):
            c = n // k + (1 if i < n % k else 0)
            out.append({'type': u, 'count': c, 'role': r, 'fallback': [x for x in cand if x != u][:3]})
    return out


def cover(units, ke):
    n = sum(u['count'] for u in units if u['role'] not in ('general', 'naval')) or 1
    return {k: round(sum(u['count'] for u in units if u['role'] not in ('general', 'naval') and k in ke.get(u['type'], set())) / n, 3)
            for k in ('castle', 'city')}


def stype(cv, kind):
    if kind == 'naval': return 'either'   # ports, not the castle/city split
    if cv['castle'] >= 1 and cv['city'] >= 1: return 'either'
    return 'castle' if cv['castle'] >= cv['city'] else 'city'


def slot_share(units, got):
    n = sum(u['count'] for u in units if u['role'] in LAND or u['role'] == 'siege')
    return round(sum(u['count'] for u in units if u['type'] in got and u['role'] in LAND) / n, 3) if n else None


raw = json.load(open(os.path.join(SRC, 'army_templates.json'), encoding='utf-8'))
play = {r['faction']: r for r in csv.DictReader(open(os.path.join(SRC, 'PLAYSTYLES.csv'), encoding='utf-8-sig'))}
doc = {k: v for k, v in raw.items() if k.startswith('_') or k in ('schema_version', 'eras', 'purposes', 'playstyle_tags')}
doc['_about'] = raw['_about'] + (' 12-09: every template carries settlement_type (castle, city or either = recruitable at both) and '
                'settlement_cover (share of land slots recruitable at each type for this faction). *_start_* templates use only land units '
                'recruitable by turn 6 at that starting settlement type (starting buildings + one cheap build), assuming the early-recruit stage.')
rows, issues, summ = [], [], C.Counter()
for f, tps in raw.items():
    if f in doc or not isinstance(tps, list): continue
    ke = kinds_ever(world, f)
    new = []
    for tp in tps:
        tp = dict(tp); cv = cover(tp['units'], ke)
        tp['settlement_type'] = stype(cv, tp['kind']); tp['settlement_cover'] = cv
        new.append(tp); summ['old_' + tp['settlement_type']] += 1
    if f not in world.st: issues.append('%s: no descr_strat block' % f); doc[f] = new; continue
    kinds = sorted({'castle' if s['castle'] else 'city' for s in world.st[f]['sets']})
    tag = (play.get(f) or {}).get('tag') or 'heavy_infantry'
    any_ok = False
    all_got = {}
    for kind in kinds:
        got, build = by_turn_kind(world, f, kind); all_got.update(got)
        if not got: issues.append('%s: no land unit recruitable by turn 6 at its %s(s)' % (f, kind)); continue
        any_ok = True
        meta = {'settlement_type': kind, 'settlement_cover': {kind: 1.0}, 'start_build': build}
        core = fill(got, TAGCOMP.get(tag, TAGCOMP['heavy_infantry']))
        quick = fill(got, QUICK)
        new.append({'id': '%s_early_core_start_%s' % (TAG_PURPOSE.get(tag, 'field') if TAG_PURPOSE.get(tag) not in ('naval', 'siege') else 'field', kind),
                    'kind': 'core', 'era': EARLY, 'purpose': TAG_PURPOSE.get(tag, 'field') if TAG_PURPOSE.get(tag) not in ('naval', 'siege') else 'field',
                    'weight': 0.8, 'units': core, **meta})
        new.append({'id': 'relief_early_quick_start_%s' % kind, 'kind': 'quick', 'era': EARLY, 'purpose': 'relief', 'weight': 0.7, 'units': quick, **meta})
        summ['new_core'] += 1; summ['new_quick'] += 1
        rows.append({'faction': f, 'settlement_type': kind, 'land_types_by_t6': len(got), 'roles': ' '.join(sorted({role_of(u) for u in got}, key=ROLES.index)),
                     'cheap_build': '%s/%s in %s (%s, %d t)' % (build['building'], build['level'], build['region'], build['cost'], build['turns']) if build else '',
                     'core_units': len(core), 'quick_units': len(quick)})
    if not any_ok: summ['factions_without_start_templates'] += 1
    # share by turn 6 for the faction's early templates (unit slots recruitable anywhere, starting buildings + one cheap build per settlement type)
    live_got = {}
    for kind in kinds: live_got.update(by_turn_kind(world_live, f, kind)[0])
    for tp in new:
        if tp['era']['name'] != 'early' or tp['kind'] == 'naval': continue
        tp_old = '_start_' not in tp['id']
        rows.append({'faction': f, 'template': tp['id'], 'settlement_type': tp['settlement_type'],
                     'share_t6_live_edb': slot_share(tp['units'], live_got) if tp_old else '',
                     'share_t6_with_early_recruit': slot_share(tp['units'], all_got)})
    doc[f] = new

os.makedirs(os.path.join(OUT, 'templates'), exist_ok=True)
json.dump(doc, open(os.path.join(OUT, 'templates', 'army_templates.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
fields = ['faction', 'template', 'settlement_type', 'share_t6_live_edb', 'share_t6_with_early_recruit', 'land_types_by_t6', 'roles', 'cheap_build', 'core_units', 'quick_units']
with open(os.path.join(OUT, 'SHARES.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fields); w.writeheader(); w.writerows(rows)


def stats(sel, key):
    v = [r[key] for r in rows if sel(r) and r.get(key) not in ('', None)]
    return {'n': len(v), 'mean': round(S.mean(v), 3) if v else None, 'median': round(S.median(v), 3) if v else None,
            'full': sum(1 for x in v if x >= 1), 'zero': sum(1 for x in v if x == 0)}
old = lambda r: 'template' in r and '_start_' not in r['template']
newsel = lambda r: 'template' in r and '_start_' in r['template']
fac_full = C.defaultdict(lambda: {'core': False, 'quick': False})
META = ('schema_version', 'eras', 'purposes', 'playstyle_tags')
for f, tps in doc.items():
    if f.startswith('_') or f in META: continue
    for tp in tps:
        if '_start_' in tp['id']: fac_full[f][tp['kind']] = True
out = {'factions': sum(1 for k in doc if not k.startswith('_') and k not in META), 'counts': dict(summ),
       'old_early_templates': {'live_edb': stats(old, 'share_t6_live_edb'), 'with_early_recruit': stats(old, 'share_t6_with_early_recruit')},
       'new_start_templates': stats(newsel, 'share_t6_with_early_recruit'),
       'factions_with_full_core_and_quick': sum(1 for v in fac_full.values() if v['core'] and v['quick']),
       'issues': issues}
json.dump(out, open(os.path.join(OUT, 'SUMMARY.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
