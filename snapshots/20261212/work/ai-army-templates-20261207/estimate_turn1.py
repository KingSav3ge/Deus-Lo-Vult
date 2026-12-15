"""Turn-1 queueing estimate for a staged armies nut, from live data (12-09).
usage: py -3.13 -I -B estimate_turn1.py <armies nut> <system.log> [v2|v3]
For each faction: the turn-0 core pick (the simulator's port of the module's choice), the deficits against the starting
army, the module's role stand-ins, the start-recruitable units (feasibility.py on the live mod), the reserve and cap."""
import sys, json, collections, runpy, io, contextlib, re
nut, log = sys.argv[1], sys.argv[2]
L = r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War'
MOD = L + '/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
rec = runpy.run_path('feasibility.py')['start_recruitable'](MOD)
sys.argv = ['x', nut, '1', 'england']
with contextlib.redirect_stdout(io.StringIO()):
    sim = runpy.run_path('simulate_armies.py')
D, S = sim['D'], sim['S']
sys.argv = ['x', log, nut, 'england']
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path('diag_never_queued.py')
core, dry, never, fac, edu = g['core'], g['dry'], g['never'], g['fac'], g['edu']
U, ROLES = D['units'], D['roles']
name_role = {U[u]: ROLES[r] for fd in D['factions'].values() for row in fd['t'] for (u, c, r, fb) in row[6]}
def role(n): return name_role.get(n) or g['role'](n)
castle_only = {U[i] for i in D.get('castle_only', [])}
NEAR = {'spear': ['melee_inf', 'missile_inf'], 'melee_inf': ['spear', 'missile_inf'], 'missile_inf': ['spear', 'melee_inf'],
        'gunpowder': ['missile_inf', 'spear'], 'light_cav': ['missile_cav', 'shock_cav', 'missile_inf'],
        'shock_cav': ['light_cav', 'melee_inf', 'spear'], 'missile_cav': ['light_cav', 'missile_inf', 'shock_cav'], 'siege': []}
LR = ['spear', 'melee_inf', 'missile_inf', 'light_cav', 'missile_cav', 'shock_cav']
def est(fn):
    if fn not in fac or fn not in D['factions']: return 'n/a'
    F = fac[fn]; fd = D['factions'][fn]
    tps = sim['expand'](fd)
    p = {'type': fd['type'], 'play': fd['play'], 'play2': fd['play2'], 'temp': None, 'era': None}
    tp = sim['pick_core'](fn, tps, p, 1180, 0)
    row = next(r for r in fd['t'] if r[0] == tp['id'])
    ts = collections.Counter()
    for (u, c, r, fb) in row[6]:
        if ROLES[r] not in ('general', 'naval'): ts[ROLES[r]] += c
    tot = sum(ts.values()); have = F['units']; ht = sum(have.values())
    deficit = [r for r in ts if ts[r] / tot - (have[r] / ht if ht else 0) > S['min_gap']]
    if not deficit and ht < tot:
        deficit = sorted(ts, key=lambda r: -(ts[r] / tot - (have[r] / ht if ht else 0)))   # v3 growth rule
    if not deficit: return 'no deficit'
    own = set(deficit)
    roles = list(dict.fromkeys(deficit + [x for d in deficit for x in NEAR.get(d, [])] + (LR if ht < 8 else [])))
    allcastle = all(any(b[0] == 'core_castle_building' for b in blds) for _, blds in F['setts'])
    av = collections.defaultdict(list)
    for u, t in rec[fn].items():
        if t != 0 or (u in castle_only and not allcastle): continue
        r = role(u)
        if r: av[r].append(edu.get(u, {}).get('cost', 0))
    T = F['denari']; floor = max(T * 0.35, min(800, T * 0.4)); cap = T * 0.25
    opts = [(r, min(av[r])) for r in roles if r in av]
    if not opts: return 'no option'
    for r, c in opts:
        if T - c < floor: continue
        if c > cap and not ht < 8: continue
        return 'queues' if r in own else 'queues (stand-in)'
    return 'money'
res = {f: est(f) for f in never}
print('the 72:', collections.Counter(res.values()).most_common())
print('not queueing:', {f: r for f, r in res.items() if r != 'queues'})
print('the other 92:', collections.Counter(est(f) for f in dry if f in core).most_common())
