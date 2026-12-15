"""Read-only builds + units audit of the live DLVA mod (12-07). Writes HASHES.json, audit/*.csv, audit.json.
Run: py -3.13 audit.py"""
import os, re, sys, csv, json, glob, hashlib, collections
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180')
D = os.path.join(MOD, 'data')
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'audit'); os.makedirs(OUT, exist_ok=True)
FILES = {'EDU': 'export_descr_unit.txt', 'EDB': 'export_descr_buildings.txt', 'modeldb': 'unit_models/battle_models.modeldb',
         'descr_sm_factions': 'descr_sm_factions.txt', 'descr_strat': 'world/maps/campaign/imperial_campaign/descr_strat.txt',
         'export_units': 'text/english/export_units.txt', 'export_buildings': 'text/english/export_buildings.txt'}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
HASHES = {k: {'path': v, 'sha256': sha(os.path.join(D, v))} for k, v in FILES.items()}
json.dump(HASHES, open(os.path.join(HERE, 'HASHES.json'), 'w'), indent=1)
def wcsv(name, rows, cols):
    with open(os.path.join(OUT, name), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh); w.writerow(cols); w.writerows(rows)

# ---- factions
fac = {}; cur = None
for l in open(os.path.join(D, FILES['descr_sm_factions']), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
cultures = set(fac.values())
def expand(tokens):
    out = []
    for t in tokens:
        t = t.strip().rstrip(',')
        if t in cultures: out += [f for f, c in fac.items() if c == t]
        elif t: out.append(t)
    return list(dict.fromkeys(out))

# ---- EDU
edu_txt = open(os.path.join(D, FILES['EDU']), encoding='latin-1').read()
EDU = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', edu_txt):
    b = m.group(0)
    def g(k):
        mm = re.search(r'(?m)^%s\s+(.+)$' % k, b); return mm.group(1).split(';')[0].strip() if mm else ''
    t = m.group(1).strip()
    own = expand(g('ownership').split(','))
    models = [g('soldier').split(',')[0].strip()] + [x.strip() for x in g('armour_ug_models').split(',') if x.strip()]
    EDU[t] = {'dict': g('dictionary').split()[0] if g('dictionary') else '', 'cat': g('category'), 'class': g('class'),
              'attr': [a.strip() for a in g('attributes').split(',')], 'own_raw': g('ownership'), 'own': own,
              'models': list(dict.fromkeys(x for x in models if x)), 'line': edu_txt.count('\n', 0, m.start()) + 1}
EDUl = {k.lower(): k for k in EDU}
bad_own = [(t, o) for t, u in EDU.items() for o in u['own'] if o not in fac and o not in ('slave',)]

# ---- EDB recruit lines
edb_lines = open(os.path.join(D, FILES['EDB']), encoding='latin-1').read().splitlines()
rec_bad_type, rec_not_owner = [], []
recruit = collections.defaultdict(set)   # faction -> EDU types recruitable somewhere
for i, l in enumerate(edb_lines, 1):
    s = l.split(';')[0]
    m = re.search(r'recruit_pool\s+"([^"]+)"', s)
    if not m: continue
    t = m.group(1); tl = t.lower()
    if tl not in EDUl: rec_bad_type.append((i, t)); continue
    u = EDU[EDUl[tl]]
    fm = re.search(r'requires\s+factions\s*\{([^}]*)\}', s)
    who = expand(fm.group(1).split(',')) if fm else u['own']
    for f in who:
        if f not in fac: continue
        if f not in u['own']: rec_not_owner.append((i, EDUl[tl], f))
        else: recruit[f].add(EDUl[tl])

# ---- descr_strat units
strat = open(os.path.join(D, FILES['descr_strat']), encoding='latin-1').read().splitlines()
strat_bad = []; cf = None; strat_units = collections.defaultdict(set)
for i, l in enumerate(strat, 1):
    s = l.split(';')[0]
    m = re.match(r'\s*faction\s+([^\s,]+)', s)
    if m: cf = m.group(1); continue
    m = re.match(r'\s*unit\s+(.+?)\s+exp\s', s)
    if m and cf:
        t = m.group(1).strip(); tl = t.lower()
        if tl not in EDUl: strat_bad.append((i, cf, t, 'type not in EDU'))
        elif cf != 'slave' and cf not in EDU[EDUl[tl]]['own']: strat_bad.append((i, cf, EDUl[tl], 'faction not in ownership'))
        else: strat_units[cf].add(EDUl[tl] if tl in EDUl else t)

# ---- modeldb: model -> factions with textures
raw = open(os.environ.get('MDB', os.path.join(D, FILES['modeldb'])), 'rb').read().decode('latin-1')
strs = []   # length-prefixed strings; paths may contain spaces, so read by declared length
num = re.compile(r'(?:^|(?<=\s))(\d+) ')
for i, line in enumerate(raw.splitlines()):
    pos = 0
    while True:
        mm = num.search(line, pos)
        if not mm: break
        n = int(mm.group(1)); s = line[mm.end():mm.end() + n]
        if n > 1 and len(s) == n and re.match(r'[A-Za-z_]', s) and (len(line) == mm.end() + n or line[mm.end() + n] == ' '):
            strs.append((i, s)); pos = mm.end() + n
        else: pos = mm.end() - 1
MDB = {}; curm = None
for k, (pos, s) in enumerate(strs):
    nxt = strs[k + 1][1] if k + 1 < len(strs) else ''
    if '/' not in s and nxt.lower().endswith('.mesh'): curm = s.lower(); MDB[curm] = set(); continue
    if curm and '/' not in s and nxt.lower().endswith('.texture'): MDB[curm].add(s.lower())
mdb_missing_model, mdb_missing_tex = [], []
for t, u in EDU.items():
    if u['cat'] == 'ship' or 'siege' in u['cat']: pass
    for mname in u['models']:
        ml = mname.lower()
        if ml not in MDB: mdb_missing_model.append((t, mname)); continue
        for f in u['own']:
            if f in fac and f not in MDB[ml] and 'merc' not in MDB[ml]:
                mdb_missing_tex.append((t, mname, f, fac[f]))

# ---- per-faction ownership summary
summary = []
for f in fac:
    owned = [t for t, u in EDU.items() if f in u['own']]
    bg = [t for t in owned if 'general_unit' in EDU[t]['attr']]
    inf = sorted(t for t in recruit[f] if EDU[t]['cat'] == 'infantry')
    summary.append((f, fac[f], len(owned), len(bg), '; '.join(bg[:4]), len(recruit[f]), len(inf), '; '.join(inf[:6])))

# ---- art: unit card + info pic per type x owner (mod loose, base data loose, vanilla packs; mercs folder for mercenaries)
def tree_index(root):
    idx = {}
    for sub in ('units', 'unit_info'):
        base = os.path.join(root, sub)
        if not os.path.isdir(base): continue
        for f in os.listdir(base):
            fd = os.path.join(base, f)
            if os.path.isdir(fd):
                for n in os.listdir(fd): idx[(sub, f.lower(), n.lower())] = os.path.join(fd, n)
    return idx
def pack_index(paths):
    idx = {}
    for p in paths:
        P = packreader.Pack(p)
        for k in P.entries:
            s = k.split('/')
            if len(s) == 5 and s[1] == 'ui' and s[2] in ('units', 'unit_info'): idx.setdefault((s[2], s[3], s[4]), (p, k))
    return idx
live = tree_index(os.path.join(D, 'ui')); gamedata = tree_index(os.path.join(G, 'data', 'ui'))
vpk = pack_index(sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))))
art_gaps = []
for t, u in EDU.items():
    if not u['dict']: continue
    merc = any('mercenary' in a for a in u['attr'])
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        n = (pat % u['dict']).lower()
        for f in u['own']:
            if f not in fac: continue
            folders = [f.lower()] + (['mercs'] if merc else [])
            if any((sub, fo, n) in idx for fo in folders for idx in (live, gamedata, vpk)): continue
            art_gaps.append((t, u['dict'], sub, f, fac[f]))

# ---- text
def load(n):
    t = open(os.path.join(D, 'text', 'english', n), 'rb').read().decode('utf-16')
    d = {}
    for line in t.splitlines():
        m = re.match(r'\s*\{([^}]+)\}(.*)', line)
        if m: d[m.group(1).lower()] = m.group(2).strip()
    return d
U, B = load('export_units.txt'), load('export_buildings.txt')
text_units = []
for t, u in EDU.items():
    d = u['dict'].lower()
    miss = [k for k in (d, d + '_descr', d + '_descr_short') if not U.get(k, '').strip()]
    if miss: text_units.append((t, u['dict'], ' '.join(miss)))
text_bld = []
edb = '\n'.join(edb_lines)
for bm in re.finditer(r'(?ms)^building\s+(\S+)\s*$(.*?)(?=^building\s|\Z)', edb):
    lv = re.search(r'(?m)^\s*levels\s+(.+)$', bm.group(2))
    if not lv: continue
    for L in lv.group(1).split(';')[0].split():
        lk = L.lower()
        hdr = re.search(r'(?m)^\s*%s\s+(?:city|castle)?\s*requires(.*)$' % re.escape(L), bm.group(2))
        fm = re.search(r'factions\s*\{([^}]*)\}', hdr.group(1) if hdr else '')
        cults = sorted({fac[f] for f in (expand(fm.group(1).split(',')) if fm else fac) if f in fac})
        for c in cults:
            ok_name = U is not None and (B.get('%s_%s' % (lk, c), '').strip() or B.get(lk, '').strip())
            ok_desc = B.get('%s_%s_desc' % (lk, c), '').strip() or B.get(lk + '_desc', '').strip()
            if not ok_name or not ok_desc:
                text_bld.append((bm.group(1), L, c, ('name ' if not ok_name else '') + ('desc' if not ok_desc else '')))

wcsv('ownership-by-faction.csv', summary, ['faction', 'culture', 'edu_types_owned', 'bodyguards', 'bodyguard_types', 'edb_recruitable', 'edb_infantry', 'infantry_types'])
wcsv('edb-recruit-bad-type.csv', rec_bad_type, ['edb_line', 'unit'])
wcsv('edb-recruit-not-owner.csv', rec_not_owner, ['edb_line', 'unit', 'faction'])
wcsv('edu-bad-ownership.csv', bad_own, ['unit', 'token'])
wcsv('strat-units-bad.csv', strat_bad, ['strat_line', 'faction', 'unit', 'problem'])
wcsv('modeldb-missing-model.csv', mdb_missing_model, ['unit', 'model'])
wcsv('modeldb-missing-texture.csv', mdb_missing_tex, ['unit', 'model', 'faction', 'culture'])
wcsv('art-gaps.csv', art_gaps, ['unit', 'dictionary', 'kind', 'faction', 'culture'])
wcsv('text-units-missing.csv', text_units, ['unit', 'dictionary', 'missing_keys'])
wcsv('text-buildings-missing.csv', text_bld, ['tree', 'level', 'culture', 'missing'])
res = {'factions': len(fac), 'edu_types': len(EDU), 'modeldb_models': len(MDB),
       'no_bodyguard': [s[0] for s in summary if s[3] == 0], 'no_edb_infantry': [s[0] for s in summary if s[6] == 0],
       'edb_recruit_bad_type': len(rec_bad_type), 'edb_recruit_not_owner': len(rec_not_owner),
       'edu_bad_ownership': len(bad_own), 'strat_units_bad': len(strat_bad),
       'modeldb_missing_model': len(mdb_missing_model), 'modeldb_missing_texture': len(mdb_missing_tex),
       'modeldb_missing_texture_units': len({r[0] for r in mdb_missing_tex}),
       'art_gaps': len(art_gaps), 'art_gaps_units': len({r[0] for r in art_gaps}),
       'text_units_missing': len(text_units), 'text_building_level_cultures_missing': len(text_bld)}
json.dump(res, open(os.path.join(HERE, 'audit.json'), 'w'), indent=1)
print(json.dumps(res, indent=1)); print(json.dumps({k: v['sha256'][:8] for k, v in HASHES.items()}))
