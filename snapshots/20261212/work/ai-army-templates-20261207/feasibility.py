"""What each faction can recruit at the 1180 start, from live data (v2, 12-09).

start_recruitable(mod_data) -> {faction: {unit name: first turn its pool reaches 1}}. Turn 0 means available at the start.

Read from:
- descr_strat: the settlements and buildings in each faction block above the diplomacy section
- export_descr_buildings: the recruit_pool lines at those exact building levels
- descr_regions: each region's resources line (hidden resources) and its starting religion shares
- descr_sm_factions: cultures, for `requires factions { <culture>, }`

A pool counts when its `requires` holds at the start:
- factions { } names the faction or its culture
- every `hidden_resource X` is in the region's resources line
- every `region_religion R N` has R's share >= N
- `event_counter X N` is false and `not event_counter` is true (1180 counters start at 0)
Turn = 0 if initial >= 1, otherwise ceil((1 - initial) / replenish), capped by max.
"""
import math, re, collections
from pathlib import Path


def cultures(sm_text):
    out, cur = {}, None
    for line in sm_text.splitlines():
        w = line.split(';')[0].split()
        if len(w) >= 2 and w[0] == 'faction':
            cur = w[1].strip(',')
        elif len(w) >= 2 and w[0] == 'culture' and cur:
            out[cur] = w[1]
    return out


def regions(text):
    """{region: (set of resources, {religion: share})}"""
    out, lines = {}, text.splitlines()
    i = 0
    while i < len(lines):
        l = lines[i]
        if l and not l[0].isspace() and not l.startswith(';'):
            name = l.strip()
            block = []
            j = i + 1
            while j < len(lines) and (not lines[j] or lines[j][0].isspace()):
                if lines[j].strip():
                    block.append(lines[j].strip())
                j += 1
            res, rel = set(), {}
            for k, b in enumerate(block):
                if re.fullmatch(r'\d+\s+\d+\s+\d+', b) and k + 1 < len(block):
                    res = {x.strip() for x in block[k + 1].split(',') if x.strip()}
                m = re.match(r'religions\s*\{(.*)\}?', b)
                if m:
                    toks = m.group(1).replace('}', '').split()
                    rel = {toks[n]: float(toks[n + 1]) for n in range(0, len(toks) - 1, 2)}
            out[name] = (res, rel)
            i = j
        else:
            i += 1
    return out


def pools(edb_text):
    """{(chain, level): [(unit, initial, replenish, max, requires)]}"""
    out = collections.defaultdict(list)
    chain = level = None
    for line in edb_text.splitlines():
        s = line.split(';')[0].strip()
        m = re.match(r'^building\s+(\S+)', s)
        if m:
            chain = m.group(1); continue
        m = re.match(r'^(\S+)\s+(city|castle)\b.*requires', s)
        if m and chain:
            level = m.group(1); continue
        m = re.match(r'^recruit_pool\s+"([^"]+)"\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+\d+(.*)$', s)
        if m and chain and level:
            out[(chain, level)].append((m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5)))
    return out


def holds(req, fn, cult, region):
    fm = re.search(r'factions\s*\{([^}]*)\}', req)
    if fm:
        names = {x.strip() for x in fm.group(1).split(',') if x.strip()}
        if fn not in names and cult.get(fn) not in names and 'all' not in names:
            return False
    res, rel = region
    for m in re.finditer(r'(not\s+)?hidden_resource\s+(\w+)', req):
        if (m.group(2) in res) == bool(m.group(1)):
            return False
    for m in re.finditer(r'region_religion\s+(\w+)\s+(\d+)', req):
        if rel.get(m.group(1), 0.0) < float(m.group(2)):
            return False
    for m in re.finditer(r'(not\s+)?event_counter\s+\w+', req):
        if not m.group(1):
            return False
    return True


def start_recruitable(mod_data):
    mod_data = Path(mod_data)
    rd = lambda p: (mod_data / p).read_bytes().decode('latin-1')
    cult = cultures(rd('descr_sm_factions.txt'))
    regs = regions(rd('world/maps/base/descr_regions.txt'))
    pl = pools(rd('export_descr_buildings.txt'))
    st = rd('world/maps/campaign/imperial_campaign/descr_strat.txt')
    m = re.search(r'(?m)^(faction_relationships|core_attitudes)\b', st)
    st = st[:m.start()] if m else st
    out = {}
    for blk in re.split(r'(?m)^faction[ \t]+', st)[1:]:
        fn = re.match(r'(\w+)', blk).group(1)
        got = {}
        for sb in re.findall(r'(?ms)^settlement.*?^\}', blk):
            rm = re.search(r'(?m)^\s*region\s+(\S+)', sb)
            region = regs.get(rm.group(1) if rm else '', (set(), {}))
            for ch, lv in re.findall(r'(?m)^\s*type\s+(\S+)\s+(\S+)', sb):
                for (u, ini, rep, mx, req) in pl.get((ch, lv), []):
                    if not holds(req, fn, cult, region):
                        continue
                    if ini >= 1:
                        t = 0
                    elif rep > 0 and mx >= 1:
                        t = math.ceil((1 - ini) / rep)
                    else:
                        continue
                    if u not in got or t < got[u]:
                        got[u] = t
        out[fn] = got
    return out
