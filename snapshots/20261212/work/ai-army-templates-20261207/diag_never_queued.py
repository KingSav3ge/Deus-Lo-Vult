"""Offline diagnosis for factions that picked a core template but never queued (12-09 7-turn run).

For each faction it rebuilds what the armies module would see at turn 1 and turn 7 from live data:
- the settlements and their buildings (descr_strat, faction blocks above the diplomacy section)
- the EDB recruit_pool lines at those building levels, filtered by `requires factions { }` (faction or culture)
- each pool's banked amount: initial at turn 1, initial + 6 * replenish at turn 7, capped at max
- each unit's role, as role_of_type does it: template role if the name is in the templates, else by EDU category/class
- the active early core template's roles and whether any recruitable unit fills a deficit role
- the cheapest recruitable unit against the money floor: max(reserve_floor, treasury * reserve_frac)

Usage: py -3.13 -I -B diag_never_queued.py <system.log> <armies nut> [faction ...]
"""
import json, re, sys, collections
from pathlib import Path

MOD = Path(r'C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data')
STRAT = MOD / 'world/maps/campaign/imperial_campaign/descr_strat.txt'

log, nut = Path(sys.argv[1]), Path(sys.argv[2])
want = sys.argv[3:]

# ---- armies DATA
t = nut.read_text(encoding='utf-8')
i = t.index('local DATA = ') + len('local DATA = ')
D = json.JSONDecoder().raw_decode(t[i:])[0]
U, ROLES, KINDS, PURP = D['units'], D['roles'], D['kinds'], D['purposes']
S = D['settings']
name_role = {}
for fn, fd in D['factions'].items():
    for row in fd['t']:
        for (u, c, r, fb) in row[6]:
            name_role[U[u]] = ROLES[r]

# ---- log: core picks per faction (last one) and DRY counts
core, dry = {}, collections.Counter()
for line in log.open(encoding='latin-1'):
    if '[ARMIES]' not in line:
        continue
    m = re.search(r'\[ARMIES\] (\w+): core template (\S+)', line)
    if m:
        core.setdefault(m.group(1), m.group(2))
    m = re.search(r'\[ARMIES\] DRY (\w+) @', line)
    if m:
        dry[m.group(1)] += 1
never = sorted(set(core) - set(dry))

# ---- EDU: category, class, ownership, cost
edu = {}
for blk in re.split(r'(?m)^type\s+', (MOD / 'export_descr_unit.txt').read_text(encoding='latin-1'))[1:]:
    nm = blk.split('\n')[0].split(';')[0].strip()
    g = lambda k: (re.search(r'(?m)^%s\s+(.+?)\s*$' % k, blk) or [None, ''])[1]
    cost = re.search(r'(?m)^stat_cost\s+\d+\s*,\s*(\d+)', blk)
    edu[nm] = {'cat': g('category'), 'cls': g('class'), 'attr': g('attributes'),
               'own': {x.strip() for x in g('ownership').split(',') if x.strip()}, 'cost': int(cost.group(1)) if cost else 0}

def role(nm):
    if nm in name_role:
        return name_role[nm]
    e = edu.get(nm)
    if not e:
        return None
    if 'general_unit' in e['attr']:
        return 'general'
    c, k = e['cat'], e['cls']
    if c == 'siege': return 'siege'
    if c == 'ship': return 'naval'
    if c == 'non_combatant': return None
    if 'gunpowder_unit' in e['attr']: return 'gunpowder'
    if c == 'cavalry':
        return 'missile_cav' if k in ('missile', 'skirmish') else ('light_cav' if k == 'light' else 'shock_cav')
    if c == 'infantry':
        return 'missile_inf' if k in ('missile', 'skirmish') else ('spear' if k == 'spearmen' else 'melee_inf')
    return None

# ---- cultures
cult, cur = {}, None
for line in (MOD / 'descr_sm_factions.txt').read_text(encoding='latin-1').splitlines():
    w = line.split(';')[0].split()
    if len(w) >= 2 and w[0] == 'faction': cur = w[1].strip(',')
    elif len(w) >= 2 and w[0] == 'culture' and cur: cult[cur] = w[1]

# ---- EDB: (chain, level) -> [(unit, initial, replenish, max, requires-text)]
edb = (MOD / 'export_descr_buildings.txt').read_text(encoding='latin-1')
pools = collections.defaultdict(list)
chain = level = None
for line in edb.splitlines():
    s = line.split(';')[0].strip()
    m = re.match(r'^building\s+(\S+)', s)
    if m: chain = m.group(1); continue
    m = re.match(r'^(\S+)\s+(city|castle)\b.*requires', s)
    if m and chain: level = m.group(1); continue
    m = re.match(r'^recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+\d+(.*)$', s)
    if m and chain and level:
        pools[(chain, level)].append((m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5)))

def pool_ok(req, fn):
    fm = re.search(r'factions\s*\{([^}]*)\}', req)
    if fm:
        names = {x.strip() for x in fm.group(1).split(',') if x.strip()}
        if fn not in names and cult.get(fn) not in names and 'all' not in names:
            return False, ''
    other = re.sub(r'factions\s*\{[^}]*\}', '', req).replace('requires', '').strip()
    return True, other

# ---- descr_strat: faction -> denari, settlements with buildings
st = STRAT.read_text(encoding='latin-1')
st = st[:st.index('faction_relationships')]
fac = {}
for blk in re.split(r'(?m)^faction\s+', st)[1:]:
    fn = re.match(r'(\w+)', blk).group(1)
    d = re.search(r'(?m)^denari\s+(\d+)', blk)
    setts = []
    for sb in re.findall(r'(?ms)^settlement.*?^\}', blk):
        reg = re.search(r'region\s+(\S+)', sb)
        blds = re.findall(r'type\s+(\S+)\s+(\S+)', sb)
        setts.append((reg.group(1) if reg else '?', blds))
    units = [role(u) for u in re.findall(r'(?m)^unit\s+(.+?)\s+exp\s', blk)]
    fac[fn] = {'denari': int(d.group(1)) if d else 0, 'setts': setts, 'units': collections.Counter(u for u in units if u and u != 'general')}

def template(fn, tid):
    for row in D['factions'][fn]['t']:
        if row[0] == tid:
            return row
    return None

out = []
targets = want or never
for fn in targets:
    if fn not in fac or fn not in D['factions']:
        out.append('%s: not in strat or DATA' % fn); continue
    F = fac[fn]
    tp = template(fn, core.get(fn, ''))
    tshare = collections.Counter()
    if tp:
        for (u, c, r, fb) in tp[6]:
            if ROLES[r] not in ('general', 'naval'): tshare[ROLES[r]] += c
    tot = sum(tshare.values()) or 1
    have = F['units']; htot = sum(have.values())
    deficit = [r for r in tshare if tshare[r] / tot - (have[r] / htot if htot else 0) > S['min_gap']]
    recruit1, recruit7, gated = collections.defaultdict(list), collections.defaultdict(list), []
    for reg, blds in F['setts']:
        for ch, lv in blds:
            for (u, ini, rep, mx, req) in pools.get((ch, lv), []):
                ok, other = pool_ok(req, fn)
                if not ok: continue
                if other: gated.append((u, other[:60]))
                r = role(u)
                if r in (None, 'general', 'naval'): continue
                if ini >= 1: recruit1[r].append((u, edu.get(u, {}).get('cost', 0)))
                if min(mx, ini + 6 * rep) >= 1: recruit7[r].append((u, edu.get(u, {}).get('cost', 0)))
    floor = max(S['reserve_floor'], F['denari'] * S['reserve_frac'])
    fill1 = [r for r in deficit if r in recruit1]
    fill7 = [r for r in deficit if r in recruit7]
    cheapest = min([c for r in deficit for (_, c) in recruit7.get(r, [])] or [0])
    verdict = []
    if not deficit: verdict.append('NO DEFICIT (starting army already matches the template within min_gap)')
    elif not fill7: verdict.append('NO OPTION for any deficit role by turn 7')
    elif not fill1: verdict.append('pools empty at turn 1; filled later')
    if fill7 and F['denari'] - cheapest < floor: verdict.append('BELOW RESERVE at start (denari %d - %d < floor %d)' % (F['denari'], cheapest, floor))
    out.append('%-26s %-22s settl %2d denari %6d floor %5d | template %s | army %s | deficits %s | fill t1 %s t7 %s | %s%s' % (
        fn, cult.get(fn), len(F['setts']), F['denari'], floor, dict(tshare), dict(have), deficit, fill1, fill7,
        '; '.join(verdict) or 'should queue', (' | gated pools: %d' % len(gated)) if gated else ''))
print('\n'.join(out))
if not want:
    print('\nsummary:', collections.Counter(re.sub(r'\(.*?\)', '', l.split('| ')[-1].split(' | gated')[0]).strip() for l in out).most_common())
