"""Plan mod-local unit card fills for recruitable or starting units.

For each (faction, unit) a faction can recruit (EDB recruit_pool naming the
faction or its culture, and EDU ownership) or starts with (descr_strat), where
data/ui/units/<faction>/#<dict>.tga or data/ui/unit_info/<faction>/<dict>_info.tga
is missing, pick a donor file that already exists inside the same mod:
  1. the faction's legacy folder (config/faction-native-standard-v2.json mapping),
  2. otherwise the first other faction folder, in sorted order, that has the card.
Factions whose id is an original M2TW faction id are skipped: the base game
already supplies their own cards. Nothing outside the mod's own data/ui is used. Writes a JSON plan; copies nothing.
"""
import argparse, collections, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '..', '..'))
VANILLA_IDS = {'england', 'france', 'hre', 'scotland', 'venice', 'sicily', 'milan', 'papal_states', 'spain', 'portugal',
               'denmark', 'hungary', 'poland', 'russia', 'byzantium', 'moors', 'egypt', 'turks', 'mongols', 'timurids', 'aztecs'}
CULTURES = {'northern_european', 'southern_european', 'eastern_european', 'middle_eastern', 'greek', 'mesoamerican'}


def rtext(p):
    b = open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'):
        return b.decode('utf-16')
    return b.decode('latin-1')


def strip(t):
    return '\n'.join(l.split(';', 1)[0] for l in t.splitlines())


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mod', required=True)
    ap.add_argument('--output-new', required=True)
    a = ap.parse_args(argv)
    D = os.path.join(a.mod, 'data')
    mapping = json.load(open(os.path.join(REPO, 'config/faction-native-standard-v2.json'), encoding='utf-8'))['mapping']
    legacy = collections.defaultdict(list)
    for old, new in mapping.items():
        legacy[new].append(old)
    edu = strip(rtext(os.path.join(D, 'export_descr_unit.txt')))
    units = {}
    for blk in re.split(r'^\s*type\s+', edu, flags=re.M)[1:]:
        L = blk.splitlines(); d = {}
        for l in L[1:]:
            p = l.strip().split(None, 1)
            if len(p) == 2 and p[0] in ('dictionary', 'ownership'):
                d[p[0]] = p[1].strip()
        units[L[0].strip().lower()] = d
    sm = strip(rtext(os.path.join(D, 'descr_sm_factions.txt')))
    culture = {}
    for m in re.finditer(r'^faction\s+(\w+)\s*\n\s*culture\s+(\w+)', sm, re.M):
        culture[m.group(1)] = m.group(2)
    edb = strip(rtext(os.path.join(D, 'export_descr_buildings.txt')))
    rec = collections.defaultdict(set)
    for m in re.finditer(r'recruit_pool\s+"([^"]+)"[^\n]*?factions\s*\{([^}]*)\}', edb):
        for f in m.group(2).replace(',', ' ').split():
            rec[f.strip()].add(m.group(1).lower())
    strat = strip(rtext(os.path.join(D, 'world/maps/campaign/imperial_campaign/descr_strat.txt')))
    start = collections.defaultdict(set); fac = None
    for l in strat.splitlines():
        s = l.strip(); m = re.match(r'^faction\s+(\w+)', s)
        if m: fac = m.group(1)
        m = re.match(r'^unit\s+(.+?)\s+exp\s', s)
        if m and fac: start[fac].add(m.group(1).strip().lower())
    rows, gaps = [], []
    for kind, sub, fmt in (('card', 'ui/units', '#%s.tga'), ('info', 'ui/unit_info', '%s_info.tga')):
        base = os.path.join(D, sub)
        folders = sorted(os.listdir(base))
        index = collections.defaultdict(list)
        for f in folders:
            fp = os.path.join(base, f)
            if os.path.isdir(fp):
                for c in os.listdir(fp):
                    index[c.lower()].append((f, c))
        for t, u in sorted(units.items()):
            if 'dictionary' not in u:
                continue
            dic = u['dictionary'].split()[0]
            fname = fmt % dic
            for o in [x.strip() for x in u.get('ownership', '').split(',') if x.strip()]:
                if o in CULTURES or o in ('all', 'slave') or o in VANILLA_IDS:
                    continue  # vanilla ids keep the base-game card fallback
                if not (t in rec.get(o, ()) or t in rec.get(culture.get(o), ()) or t in start.get(o, ())):
                    continue
                if os.path.exists(os.path.join(base, o, fname)):
                    continue
                cands = index.get(fname.lower(), [])
                pick = None
                for lg in legacy.get(o, []):
                    for f, c in cands:
                        if f == lg:
                            pick = (f, c); break
                    if pick: break
                if not pick and cands:
                    pick = cands[0]
                if not pick:
                    gaps.append({'kind': kind, 'faction': o, 'unit': t, 'file': fname})
                    continue
                src = os.path.join(sub, pick[0], pick[1]).replace('\\', '/')
                rows.append({'kind': kind, 'faction': o, 'unit': t, 'target': '%s/%s/%s' % (sub, o, fname),
                             'donor': src, 'donor_is_legacy_folder': pick[0] in legacy.get(o, []),
                             'sha256': sha(os.path.join(D, src)), 'bytes': os.path.getsize(os.path.join(D, src))})
    os.makedirs(a.output_new)
    plan = {'schema': 'dlva-unit-card-donor-plan/1', 'rows': rows, 'gaps': gaps,
            'summary': {'fills': len(rows), 'gaps': len(gaps),
                        'by_faction': dict(collections.Counter(r['faction'] for r in rows)),
                        'gaps_by_faction': dict(collections.Counter(g['faction'] for g in gaps))}}
    with open(os.path.join(a.output_new, 'PLAN.json'), 'x', encoding='utf-8') as f:
        json.dump(plan, f, indent=1)
    print(json.dumps(plan['summary'], indent=1))


if __name__ == '__main__':
    sys.exit(main())
