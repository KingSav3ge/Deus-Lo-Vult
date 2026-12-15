"""Early-recruitment simulator for the 1180 start (read-only on the mod).

Turn counting follows ai-army-templates feasibility.py: turn 0 is the start. A pool counts when its `requires` holds:
factions { } names the faction or its culture, every hidden_resource is (or is not) in the region, every region_religion share is met,
event counters are 0. Level-level requires (the line naming the level) are checked the same way, except `event_counter governor_present`,
which is treated as met (a general can be put in the settlement).

by turn 6 = starting buildings, plus ONE cheap build: the single build anywhere in the faction (next level of a building it has, or the first
level of a chain it lacks, allowed for the settlement type and size) costing at most min(treasury, CHEAP) and done in time; the build that adds
the most early-core template units is chosen. A unit counts when construction + pool fill time <= 6.
"""
import math, re, json, collections
from pathlib import Path
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
MOD = GAME / 'mods' / 'Deus_Lo_Vult_Ascendance_Beta_1180' / 'data'
TEMPLATES = Path(r'C:\Users\ian_c\Documents\DLVA\work\claude-roster-parity-20261207\templates\army_templates.json')
TURNS, CHEAP, BEFORE = 6, 3000, 1230
SIZES = ['village', 'town', 'large_town', 'city', 'large_city', 'huge_city']
rd = lambda p: Path(p).read_bytes().decode('latin-1')

def cultures(text):
    out, cur = {}, None
    for line in text.splitlines():
        w = line.split(';')[0].split()
        if len(w) >= 2 and w[0] == 'faction': cur = w[1].strip(',')
        elif len(w) >= 2 and w[0] == 'culture' and cur: out[cur] = w[1]
    return out

def regions(text):
    out, lines, i = {}, text.splitlines(), 0
    while i < len(lines):
        l = lines[i]
        if l and not l[0].isspace() and not l.startswith(';'):
            name, block, j = l.split(';')[0].strip(), [], i + 1
            while j < len(lines) and (not lines[j] or lines[j][0].isspace()):
                if lines[j].strip(): block.append(lines[j].split(';')[0].strip())
                j += 1
            res, rel = set(), {}
            for k, b in enumerate(block):
                if re.fullmatch(r'\d+\s+\d+\s+\d+', b) and k + 1 < len(block):
                    res = {x.strip() for x in block[k + 1].split(',') if x.strip()}
                m = re.match(r'religions\s*\{(.*)\}?', b)
                if m:
                    t = m.group(1).replace('}', '').split()
                    rel = {t[n]: float(t[n + 1]) for n in range(0, len(t) - 1, 2)}
            out[name] = (res, rel); i = j
        else: i += 1
    return out

def edb(text):
    """{chain: {'levels': [names], 'lv': {name: {...}}}}"""
    out, chain, cur, depth = {}, None, None, 0
    for line in text.splitlines():
        s = line.split(';')[0].strip()
        m = re.match(r'^building\s+(\S+)$', s)
        if m: chain = m.group(1); out[chain] = {'levels': [], 'lv': {}}; cur = None; continue
        if not chain: continue
        m = re.match(r'^levels\s+(.*)$', s)
        if m and not out[chain]['levels']: out[chain]['levels'] = m.group(1).split(); continue
        m = re.match(r'^(\S+)\s+(city|castle)\b\s*(.*)$', s)
        if m and m.group(1) in out[chain]['levels']:
            cur = {'type': m.group(2), 'req': m.group(3), 'pools': [], 'construction': 1, 'cost': 0, 'min': 'village', 'up': []}
            out[chain]['lv'][m.group(1)] = cur; continue
        if cur is None: continue
        m = re.match(r'^recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+\d+(.*)$', s)
        if m: cur['pools'].append((m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5))); continue
        m = re.match(r'^construction\s+(\d+)', s)
        if m: cur['construction'] = int(m.group(1)); continue
        m = re.match(r'^cost\s+(\d+)', s)
        if m: cur['cost'] = int(m.group(1)); continue
        m = re.match(r'^settlement_min\s+(\S+)', s)
        if m: cur['min'] = m.group(1); continue
        if re.match(r'^[a-z_0-9]+$', s) and s in out[chain]['levels'] and s != '{': cur['up'].append(s)
    return out

def holds(req, fn, cult, region, have=None, level_req=False):
    fm = re.search(r'factions\s*\{([^}]*)\}', req)
    if fm:
        names = {x.strip() for x in fm.group(1).split(',') if x.strip()}
        if fn not in names and cult.get(fn) not in names and 'all' not in names: return False
    if re.search(r'\bnot\s+factions\s*\{', req): pass
    res, rel = region
    for m in re.finditer(r'(not\s+)?hidden_resource\s+(\w+)', req):
        if (m.group(2) in res) == bool(m.group(1)): return False
    for m in re.finditer(r'region_religion\s+(\w+)\s+(\d+)', req):
        if rel.get(m.group(1), 0.0) < float(m.group(2)): return False
    for m in re.finditer(r'(not\s+)?event_counter\s+(\w+)', req):
        if level_req and m.group(2) == 'governor_present': continue
        if not m.group(1): return False
    if have is not None:
        for m in re.finditer(r'(not\s+)?building_present_min_level\s+(\w+)\s+(\w+)', req):
            ok = m.group(2) in have and have[m.group(2)][1] >= have[m.group(2)][2].index(m.group(3)) if m.group(3) in have.get(m.group(2), (0, 0, []))[2] else False
            if ok == bool(m.group(1)): return False
    return True

def strat(text):
    m = re.search(r'(?m)^(faction_relationships|core_attitudes)\b', text)
    text = text[:m.start()] if m else text
    out = {}
    for blk in re.split(r'(?m)^faction[ \t]+', text)[1:]:
        fn = re.match(r'(\w+)', blk).group(1)
        den = re.search(r'(?m)^denari\s+(\d+)', blk)
        sets = []
        for sm in re.finditer(r'(?ms)^settlement([^\n]*)\n\{.*?^\}', blk):
            sb = sm.group(0)
            rg = re.search(r'(?m)^\s*region\s+(\S+)', sb); lv = re.search(r'(?m)^\s*level\s+(\S+)', sb)
            blds = re.findall(r'(?m)^\s*type\s+(\S+)\s+(\S+)', sb)
            castle = 'castle' in sm.group(1) or any(c == 'core_castle_building' for c, _ in blds)
            sets.append({'region': rg.group(1) if rg else '', 'level': lv.group(1) if lv else 'town', 'castle': castle, 'b': dict(blds)})
        out[fn] = {'denari': int(den.group(1)) if den else 0, 'sets': sets}
    return out

def pool_turn(ini, rep, mx):
    if ini >= 1: return 0
    if rep > 0 and mx >= 1: return math.ceil((1 - ini) / rep - 1e-9)
    return None

class World:
    def __init__(s, edb_text=None):
        s.cult = cultures(rd(MOD / 'descr_sm_factions.txt'))
        s.regs = regions(rd(MOD / 'world/maps/base/descr_regions.txt'))
        s.edb = edb(edb_text if edb_text is not None else rd(MOD / 'export_descr_buildings.txt'))
        s.st = strat(rd(MOD / 'world/maps/campaign/imperial_campaign/descr_strat.txt'))
        raw = json.loads(TEMPLATES.read_text(encoding='utf-8'))
        s.core = {}
        for f, tps in raw.items():
            if f.startswith('_') or not isinstance(tps, list) or not all(isinstance(t, dict) for t in tps): continue
            u = set()
            for tp in tps:
                if tp.get('kind') == 'core' and int((tp.get('era') or {}).get('from', 9999)) < BEFORE:
                    u |= {x['type'] for x in tp.get('units', []) if x.get('role') not in ('general', 'naval', 'siege')}
            if u: s.core[f] = u

    def start(s, fn):
        """{unit: turn} from starting buildings"""
        got = {}
        for st in s.st[fn]['sets']:
            reg = s.regs.get(st['region'], (set(), {}))
            for ch, lv in st['b'].items():
                L = s.edb.get(ch, {}).get('lv', {}).get(lv)
                if not L: continue
                for u, ini, rep, mx, req in L['pools']:
                    if not holds(req, fn, s.cult, reg): continue
                    t = pool_turn(ini, rep, mx)
                    if t is not None and (u not in got or t < got[u]): got[u] = t
        return got

    def builds(s, fn):
        """candidate single builds: (settlement index, chain, level, construction, cost)"""
        out, cap = [], min(s.st[fn]['denari'], CHEAP)
        for i, st in enumerate(s.st[fn]['sets']):
            reg = s.regs.get(st['region'], (set(), {})); kind = 'castle' if st['castle'] else 'city'
            size = SIZES.index(st['level']) if st['level'] in SIZES else 1
            for ch, C in s.edb.items():
                if ch.startswith('core_') or ch.startswith('guild_'): continue
                if ch in st['b']:
                    L = C['lv'].get(st['b'][ch]); nxt = L['up'] if L else []
                else:
                    nxt = [n for n in C['levels'][:1]]
                for n in nxt:
                    L = C['lv'].get(n)
                    if not L or L['type'] != kind or L['cost'] > cap: continue
                    if (SIZES.index(L['min']) if L['min'] in SIZES else 0) > size: continue
                    if not holds(L['req'], fn, s.cult, reg, level_req=True): continue
                    out.append((i, ch, n, L['construction'], L['cost']))
        return out

    def by_turn(s, fn, turns=TURNS):
        got = {u: t for u, t in s.start(fn).items() if t <= turns}
        core = s.core.get(fn, set()); best = (0, None, {})
        for i, ch, n, con, cost in s.builds(fn):
            reg = s.regs.get(s.st[fn]['sets'][i]['region'], (set(), {})); add = {}
            for u, ini, rep, mx, req in s.edb[ch]['lv'][n]['pools']:
                if u in got or not holds(req, fn, s.cult, reg): continue
                t = pool_turn(ini, rep, mx)
                if t is not None and con + t <= turns: add[u] = con + t
            score = len(set(add) & core) * 100 + len(add)
            if score > best[0]: best = (score, (s.st[fn]['sets'][i]['region'], ch, n, cost), add)
        got.update(best[2])
        return got, best[1]

    def share(s, fn):
        core = s.core.get(fn, set())
        if not core: return None, set(), set(), None
        got, build = s.by_turn(fn)
        have = core & set(got)
        return len(have) / len(core), have, core - have, build

    def land_at_start(s, fn, utype):
        return {u for u in s.start(fn) if utype.get(u, {}).get('category') in ('infantry', 'cavalry') and 'general_unit' not in utype.get(u, {}).get('attributes', '')}

def edu_types(text):
    out, cur = {}, None
    for line in text.splitlines():
        s = line.split(';')[0].strip(); w = s.split(None, 1)
        if not w: continue
        if w[0] == 'type' and len(w) > 1: cur = w[1].strip(); out[cur] = {}
        elif cur and w[0] in ('category', 'class', 'attributes', 'ownership', 'dictionary') and len(w) > 1: out[cur][w[0]] = w[1].strip()
    return out
