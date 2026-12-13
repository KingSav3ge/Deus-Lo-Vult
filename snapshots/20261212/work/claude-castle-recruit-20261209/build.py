"""Castle recruitment for the 56 starting castles of the historical-castles stage (work/claude-castles-20261209). Reads only.
  py -3.13 -B build.py   -> stage/export_descr_buildings.txt, PER-CASTLE.csv, ADDED.csv, summary on stdout
For each castle settlement in the STAGED strat: which land units its starting buildings recruit by turn 6 on the live EDB, per tree
(core_castle_building, castle_barracks, equestrian, missiles). Where castle_barracks or equestrian (if present) gives the owner nothing, add a
faction-gated pool (`requires factions { owner, }`) at that exact level:
  a) a copy of a pool at that level that names the owner or its culture but fails its religion/resource gate, else
  b) a copy of the owner's pool at the lowest level of the same tree (the unit moves down to the starting level), else nothing.
Units must be EDU-owned by the owner or its culture. rcg_ lines are kept untouched; every added pool follows a '; TAG' comment line."""
import os, re, sys, csv, json, collections as C
HERE = os.path.dirname(os.path.abspath(__file__)); W = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(W, 'claude-early-recruit-20261209')); import sim
STRAT = os.path.join(W, 'claude-castles-20261209', 'stage', 'data', 'world', 'maps', 'campaign', 'imperial_campaign', 'descr_strat.txt')
TAG = '; DLVA castle-recruit 12-09'
TREES = ['core_castle_building', 'castle_barracks', 'equestrian', 'missiles']
FIX = ['castle_barracks', 'equestrian']
PEASANT = re.compile(r'peasant|rabble|levy|levies', re.I)
ut = sim.edu_types(sim.rd(sim.MOD / 'export_descr_unit.txt'))
land = lambda u: ut.get(u, {}).get('category') in ('infantry', 'cavalry') and 'general_unit' not in ut.get(u, {}).get('attributes', '')


def world(edb_text):
    w = sim.World(edb_text); w.st = sim.strat(sim.rd(STRAT)); return w


def owned(u, f, w):
    o = {x.strip() for x in ut.get(u, {}).get('ownership', '').split(',')}
    return f in o or w.cult.get(f) in o


def names(req):
    fm = re.search(r'factions\s*\{([^}]*)\}', req)
    return {x.strip() for x in fm.group(1).split(',') if x.strip()} if fm else {'all'}


def castles(w):
    for f, v in w.st.items():
        for s in v['sets']:
            if s['castle']: yield f, s


def at(w, f, s, ch):
    lv = s['b'].get(ch); L = w.edb.get(ch, {}).get('lv', {}).get(lv) if lv else None
    if not L: return None, []
    reg = w.regs.get(s['region'], (set(), {})); out = []
    for u, ini, rep, mx, req in L['pools']:
        if land(u) and owned(u, f, w) and sim.holds(req, f, w.cult, reg):
            t = sim.pool_turn(ini, rep, mx)
            if t is not None and t <= 6: out.append(u)
    return lv, sorted(set(out))


def run(edb_text):
    w = world(edb_text); adds = C.defaultdict(list); rows, added = [], []; seen = set()
    for f, s in castles(w):
        for ch in FIX:
            lv, got = at(w, f, s, ch)
            if lv is None: continue
            if got and not (ch == 'castle_barracks' and all(PEASANT.search(u) for u in got)): continue
            L = w.edb[ch]['lv'][lv]; pick = []
            if got:   # peasants only: bring the owner's first proper foot unit down from the next castle_barracks levels (slower pool)
                reg = w.regs.get(s['region'], (set(), {})); cands = []
                for n in w.edb[ch]['levels'][w.edb[ch]['levels'].index(lv) + 1:]:
                    Ln = w.edb[ch]['lv'].get(n)
                    if not Ln or Ln['type'] != 'castle': continue
                    for p in Ln['pools']:
                        if land(p[0]) and owned(p[0], f, w) and not PEASANT.search(p[0]) and p[0] not in got and ut[p[0]].get('category') == 'infantry'                                 and (f in names(p[4]) or w.cult.get(f) in names(p[4])):
                            cands.append((not sim.holds(p[4], f, w.cult, reg), ut[p[0]].get('class') != 'spearmen', p, n))
                    if cands: break
                if cands:
                    _, _, (u, ini, rep, mx, req), n = sorted(cands, key=lambda c: c[:2])[0]
                    k = (ch, lv, u, f)
                    if k not in seen:
                        seen.add(k); adds[(ch, lv)].append((u, 1.0, 0.25, 2.0, f))
                        added.append({'owner': f, 'settlement_region': s['region'], 'chain': ch, 'level': lv, 'unit': u, 'why': 'c: peasants only; from %s, pool 1 0.25 2' % n})
                continue
            fails = [p for p in L['pools'] if land(p[0]) and owned(p[0], f, w) and (f in names(p[4]) or w.cult.get(f) in names(p[4]))]
            if fails: pick = [(p, 'a: same level, gate failed') for p in fails[:3]]
            else:
                for n in w.edb[ch]['levels'][:2]:   # only the first two levels: no knights pulled down from barons' stables
                    Ln = w.edb[ch]['lv'].get(n)
                    if not Ln or Ln['type'] != 'castle': continue
                    c = [p for p in Ln['pools'] if land(p[0]) and owned(p[0], f, w) and (f in names(p[4]) or w.cult.get(f) in names(p[4]))]
                    if c: pick = [(p, 'b: from %s' % n) for p in c[:2]]; break
            for (u, ini, rep, mx, req), why in pick:
                k = (ch, lv, u, f)
                if k in seen: continue
                seen.add(k)
                adds[(ch, lv)].append((u, max(ini, 1.0), max(rep, 0.3), max(mx, 2.0), f))
                added.append({'owner': f, 'settlement_region': s['region'], 'chain': ch, 'level': lv, 'unit': u, 'why': why})
    # write: after the last recruit_pool (or after 'capability {') of each target level
    lines = edb_text.split('\n'); idx = {}; chain = cur = None; depth = 0
    for i, l in enumerate(lines):
        st = l.split(';')[0].strip()
        m = re.match(r'^building\s+(\S+)$', st)
        if m: chain = m.group(1); continue
        m = re.match(r'^(\S+)\s+(city|castle)\b', st)
        if m and cur is None and (chain, m.group(1)) in adds: cur = (chain, m.group(1)); depth = 0; lastp = cap = None; continue
        if cur:
            if st.startswith('recruit_pool'): lastp = i
            if st == 'capability': cap = i + 1
            depth += st.count('{') - st.count('}')
            if depth == 0 and '}' in st: idx[cur] = lastp if lastp is not None else cap; cur = None
    crlf = edb_text.count('\r\n') * 2 > edb_text.count('\n')
    for key in sorted(adds, key=lambda k: -idx[k]):
        new = []
        for u, ini, rep, mx, f in adds[key]:
            new += ['                ' + TAG, '                recruit_pool "%s"  %g   %g   %g  0  requires factions { %s, }' % (u, ini, rep, mx, f)]
        lines[idx[key] + 1:idx[key] + 1] = [x + ('\r' if crlf else '') for x in new]
    return '\n'.join(lines), added


def run_all(edb_text):
    new, added = run(edb_text)
    new2, added2 = run(new)   # second pass: a castle that got only peasants in pass 1 gets its proper foot unit
    return new2, added + added2


def use_live_strat_if_castled():
    """after the castles stage is installed, read the live strat instead of the stage"""
    global STRAT
    live = str(sim.MOD / 'world/maps/campaign/imperial_campaign/descr_strat.txt')
    n = lambda p: len(re.findall(r'(?m)^settlement\s+castle', sim.rd(p)))
    if n(live) >= n(STRAT): STRAT = live
    return STRAT


def report(edb_text):
    w = world(edb_text); rows = []
    for f, s in castles(w):
        r = {'owner': f, 'region': s['region'], 'level': s['level']}
        tot = set()
        for ch in TREES:
            lv, got = at(w, f, s, ch)
            r[ch] = ('%s: %s' % (lv, ' | '.join(got) if got else 'NOTHING')) if lv else '-'
            tot |= set(got)
        r['land_types_t6'] = len(tot); r['_units'] = tot; rows.append(r)
    return rows


if __name__ == '__main__':
    live = sim.rd(sim.MOD / 'export_descr_buildings.txt')
    new, added = run_all(live)
    before, after = report(live), report(new)
    os.makedirs(os.path.join(HERE, 'stage'), exist_ok=True)
    open(os.path.join(HERE, 'stage', 'export_descr_buildings.txt'), 'wb').write(new.encode('latin-1'))
    with open(os.path.join(HERE, 'PER-CASTLE.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        wr = csv.writer(fh); wr.writerow(['owner', 'region', 'level', 'land_types_before', 'land_types_after'] + [t + '_after' for t in TREES])
        for b, a in zip(before, after): wr.writerow([a['owner'], a['region'], a['level'], b['land_types_t6'], a['land_types_t6']] + [a[t] for t in TREES])
    with open(os.path.join(HERE, 'ADDED.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        wr = csv.DictWriter(fh, ['owner', 'settlement_region', 'chain', 'level', 'unit', 'why']); wr.writeheader(); wr.writerows(added)
    cnt = lambda rs, k: sum(1 for r in rs if k(r['land_types_t6']))
    print(json.dumps({'castles': len(after), 'added_pools': len(added), 'owners_fixed': sorted({a['owner'] for a in added}),
                      'before': {'zero': cnt(before, lambda n: n == 0), 'under3': cnt(before, lambda n: n < 3), 'mean': round(sum(r['land_types_t6'] for r in before) / len(before), 2)},
                      'after': {'zero': cnt(after, lambda n: n == 0), 'under3': cnt(after, lambda n: n < 3), 'mean': round(sum(r['land_types_t6'] for r in after) / len(after), 2)},
                      'still_under3': [(r['owner'], r['region'], r['land_types_t6']) for r in after if r['land_types_t6'] < 3]}, indent=1))
