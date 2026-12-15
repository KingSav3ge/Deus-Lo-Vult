"""Stage the safe part of the parity plan: EDB recruit access to units a faction ALREADY OWNS in EDU but cannot recruit.
For every faction below the count band, each owned-but-unrecruitable land unit is added to the factions{} list of the
existing recruit_pool lines for that unit that a culture-mate uses (same building, level and gates). No EDU change,
no new units. Units whose modeldb entry lacks the faction on live are skipped (they wait for the builds-audit modeldb fix).
transform(text) is pure, so install.py re-applies it to the live EDB at install time (works on d190dd07 or on the
builds-audit EDB). Writes stage/data/export_descr_buildings.txt, PLAN.json.   py -3.13 build_stage.py"""
import os, re, csv, json, hashlib, collections, statistics as S
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.environ.get('DLVA_SIM_DATA') or os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')   # SIM: test copy, --check only
HERE = os.path.dirname(os.path.abspath(__file__))
sha = lambda b: hashlib.sha256(b).hexdigest()

def load_ctx():
    fac = {}; cur = None
    for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
        w = l.split(';')[0].split()
        if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
        elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
    return fac

def transform(text, adds, fac):
    """adds: {unit: [factions]}. Returns new text and change log."""
    cults = set(fac.values())
    def expand(ts):
        o = []
        for t in ts:
            t = t.strip().rstrip(',')
            if t in cults: o += [f for f, c in fac.items() if c == t]
            elif t: o.append(t)
        return o
    lines = text.split('\n'); log = []
    by_unit = collections.defaultdict(list)
    for i, l in enumerate(lines):
        s = l.split(';')[0]
        m = re.search(r'recruit_pool\s+"([^"]+)"', s)
        fm = re.search(r'requires\s+factions\s*\{([^}]*)\}', s)
        if m and fm and not re.search(r'_never|(?<!not )event_counter is_the_ai', s):
            by_unit[m.group(1).lower()].append(i)
    for unit, fs in adds.items():
        for f in fs:
            cand = by_unit.get(unit.lower(), [])
            def members(i): return expand(re.search(r'requires\s+factions\s*\{([^}]*)\}', lines[i]).group(1).split(','))
            mates = [i for i in cand if any(fac.get(x) == fac[f] for x in members(i))]
            use = mates or cand
            for i in use:
                if f in members(i): continue
                fm = re.search(r'(requires\s+factions\s*\{)([^}]*)(\})', lines[i])
                body = fm.group(2).rstrip()
                if body and not body.endswith(','): body += ','
                lines[i] = lines[i][:fm.start(2)] + body + ' ' + f + ', ' + lines[i][fm.end(2):]
                log.append({'line': i + 1, 'unit': unit, 'faction': f, 'via': 'culture-mate line' if mates else 'any line'})
            if not use: log.append({'line': 0, 'unit': unit, 'faction': f, 'via': 'NO EXISTING LINE - skipped'})
    return '\n'.join(lines), log

if __name__ == '__main__':
    fac = load_ctx()
    rows = list(csv.DictReader(open(os.path.join(HERE, 'faction_scores.csv'), encoding='utf-8-sig')))
    med = S.median(int(r['open_land_units']) for r in rows); low = med * 0.8
    gaps = set()
    for r in csv.DictReader(open(os.path.join(HERE, '..', 'claude-builds-audit-20261207', 'audit', 'modeldb-missing-texture.csv'), encoding='utf-8-sig')):
        gaps.add((r['unit'].lower(), r['faction']))
    adds = collections.defaultdict(list); skipped_mdb = []
    for r in rows:
        if int(r['open_land_units']) >= low or not r['owned_not_recruitable_list']: continue
        for u in [x.strip() for x in r['owned_not_recruitable_list'].split(';') if x.strip()]:
            if (u.lower(), r['faction']) in gaps: skipped_mdb.append((r['faction'], u)); continue
            adds[u].append(r['faction'])
    raw = open(os.path.join(D, 'export_descr_buildings.txt'), 'rb').read()
    new, log = transform(raw.decode('latin-1'), adds, fac)
    os.makedirs(os.path.join(HERE, 'stage', 'data'), exist_ok=True)
    open(os.path.join(HERE, 'stage', 'data', 'export_descr_buildings.txt'), 'wb').write(new.encode('latin-1'))
    json.dump({'built_on': sha(raw), 'staged': sha(new.encode('latin-1')), 'band_low': low, 'median': med, 'adds': adds,
               'skipped_modeldb': skipped_mdb, 'log': log}, open(os.path.join(HERE, 'PLAN.json'), 'w'), indent=1)
    per = collections.Counter(x['faction'] for x in log if x['line'])
    print('median %.0f band low %.1f | factions helped %d | units added %d | lines touched %d | skipped (modeldb) %d | no line %d'
          % (med, low, len({f for v in adds.values() for f in v}), sum(len(v) for v in adds.values()), len({x['line'] for x in log if x['line']}),
             len(skipped_mdb), sum(1 for x in log if not x['line'])))
