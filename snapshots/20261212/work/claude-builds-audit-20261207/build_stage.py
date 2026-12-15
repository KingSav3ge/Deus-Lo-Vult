"""Stage fixes found by audit.py (12-07). Rebuilds stage/ from the LIVE files every run.
1) EDB: (c_port/c_roads unlocks dropped, Map thread installed them)
   'Target building level not allowed' conversion errors); drop factions from recruit_pool lines whose unit they do not
   own (the 139 BuildingRegistry 'does not match up to the ownership' errors; the engine already ignores them, so no
   gameplay change).
2) Unit card / info gaps (add-only), from Sources donors and vanilla packs first, then same-culture mod folders.
3) (dropped) wise_man stand-in. 4) modeldb: copy a donor faction texture+attachment entry into each EDU model x owner gap.
Writes stage/, BASE.json (live sha256 of replaced files), ADDS.json, stage-plan.json."""
import os, re, sys, csv, json, glob, shutil, hashlib, collections
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.environ.get('DLVA_SIM_DATA') or os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')   # SIM: test copy, --check only
S = r'C:\Users\ian_c\Documents\DLVA\Sources'
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
HERE = os.environ.get('BA_OUT', SRC_DIR); ST = os.path.join(HERE, 'stage', 'data')   # BA_OUT: rebuild elsewhere (install_chain)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
if os.path.isdir(os.path.join(HERE, 'stage')): shutil.rmtree(os.path.join(HERE, 'stage'))
os.makedirs(ST)
base, adds, plan = {}, [], {'edb': [], 'art': [], 'no_source': [], 'ancillary': []}

# ---- 1 EDB
fac = {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
cultures = set(fac.values())
def expand(ts):
    o = []
    for t in ts:
        t = t.strip().rstrip(',')
        if t in cultures: o += [f for f, c in fac.items() if c == t]
        elif t: o.append(t)
    return o
edu = open(os.path.join(D, 'export_descr_unit.txt'), encoding='latin-1').read()
own = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', edu):
    om = re.search(r'(?m)^ownership\s+(.+)$', m.group(0))
    own[m.group(1).strip().lower()] = set(expand(om.group(1).split(';')[0].split(','))) if om else set()
raw = open(os.path.join(D, 'export_descr_buildings.txt'), 'rb').read()
txt = raw.decode('latin-1'); lines = txt.split('\n')
def add_factions(level, kind, new):
    for i, l in enumerate(lines):
        m = re.match(r'(\s*%s\s+%s\s+requires\s+factions\s*\{)([^}]*)(\}.*)' % (level, kind), l)
        if m:
            have = [x.strip() for x in m.group(2).split(',') if x.strip()]
            extra = [n for n in new if n not in have]
            if extra:
                lines[i] = m.group(1) + m.group(2).rstrip() + ' ' + ', '.join(extra) + ', ' + m.group(3)
                plan['edb'].append({'line': i + 1, 'change': '%s: allow %s' % (level, ', '.join(extra))})
            return
    raise SystemExit('level header not found: ' + level)
# c_port/c_roads unlocks dropped 12-07: the Map thread installed that fix (live EDB d190dd07)
dropped = 0
for i, l in enumerate(lines):
    m = re.search(r'recruit_pool\s+"([^"]+)"', l.split(';')[0])
    if not m: continue
    fm = re.search(r'(requires\s+factions\s*\{)([^}]*)(\})', l)
    if not fm: continue
    o = own.get(m.group(1).lower())
    if o is None: continue
    toks = [x.strip() for x in fm.group(2).split(',') if x.strip()]
    bad = [t for t in toks if t in fac and t not in o]
    if not bad: continue
    keep = [t for t in toks if t not in bad]
    if not keep:
        plan['edb'].append({'line': i + 1, 'change': 'SKIPPED (would empty list) %s %s' % (m.group(1), bad)}); continue
    lines[i] = l[:fm.start(2)] + ' ' + ', '.join(keep) + ', ' + l[fm.end(2):]
    dropped += len(bad)
    plan['edb'].append({'line': i + 1, 'change': '%s: drop non-owners %s' % (m.group(1), ', '.join(bad))})
new = '\n'.join(lines).encode('latin-1')
p = os.path.join(ST, 'export_descr_buildings.txt'); open(p, 'wb').write(new)
base['export_descr_buildings.txt'] = sha(os.path.join(D, 'export_descr_buildings.txt'))
plan['edb_dropped_tokens'] = dropped

# ---- 2 art gaps
gaps = list(csv.DictReader(open(os.path.join(SRC_DIR, 'audit', 'art-gaps.csv'), encoding='utf-8-sig')))
def tree(root):
    idx = collections.defaultdict(list)
    for sub in ('units', 'unit_info'):
        b = os.path.join(root, sub)
        if not os.path.isdir(b):
            b2 = [x for x in os.listdir(root) if x.lower() == sub] if os.path.isdir(root) else []
            if not b2: continue
            b = os.path.join(root, b2[0])
        for f in os.listdir(b):
            fd = os.path.join(b, f)
            if os.path.isdir(fd):
                for n in os.listdir(fd): idx[(sub, n.lower())].append((f.lower(), fd + os.sep + n))
    return idx
SRC = [('dlv60', tree(os.path.join(S, 'DLV 6.0', 'DLV 6.0', 'data', 'UI'))),
       ('bb436', tree(os.path.join(S, 'DLVBB4.36', 'DLVBB4.6', 'data', 'UI'))),
       ('bb435', tree(os.path.join(S, 'DLVBB4.35', 'DLVBB4.35', 'data', 'UI'))),
       ('rocss', tree(os.path.join(S, 'ROCSS_om', 'data', 'ui'))),
       ('m2ex-americas', tree(os.path.join(S, 'M2EX', 'mods', 'americas', 'data', 'ui')))]
vpk = collections.defaultdict(list)
for pp in sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))):
    P = packreader.Pack(pp)
    for k in P.entries:
        s = k.split('/')
        if len(s) == 5 and s[1] == 'ui' and s[2] in ('units', 'unit_info'): vpk[(s[2], s[4])].append((s[3], (P, k)))
SRC.append(('vanilla-pack', vpk))
SRC.append(('mod', tree(os.path.join(D, 'ui'))))
for g in gaps:
    sub, f, dct = g['kind'], g['faction'], g['dictionary']
    n = ('#%s.tga' % dct if sub == 'units' else '%s_info.tga' % dct)
    out = os.path.join(ST, 'ui', sub, f, n); got = None
    for sname, idx in SRC:
        c = [x for x in idx.get((sub, n.lower()), []) if not (sname == 'mod' and x[0] == f.lower())]
        c.sort(key=lambda x: (x[0] != f.lower(), fac.get(x[0]) != fac.get(f), x[0] == 'mercs' and False, x[0]))
        if c: got = (sname, c[0]); break
    if not got: plan['no_source'].append('ui/%s/%s/%s' % (sub, f, n)); continue
    os.makedirs(os.path.dirname(out), exist_ok=True)
    ref = got[1][1]
    if isinstance(ref, tuple): open(out, 'wb').write(ref[0].read(ref[1]))
    else: shutil.copyfile(ref, out)
    adds.append('ui/%s/%s/%s' % (sub, f, n)); plan['art'].append({'file': adds[-1], 'from': '%s:%s' % (got[0], got[1][0])})

# ---- 3 wise_man stand-in dropped 12-07: Ancillaries points wise_man at academic_scholar.tga in EDAN

# ---- 4 modeldb texture gaps
sys.path.insert(0, os.path.join(SRC_DIR, 'modeldb')); import modeldb_fix
mdl = collections.defaultdict(set); mdl_units = collections.defaultdict(set); edu_own = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', edu):
    b_ = m.group(0); t_ = m.group(1).strip()
    def g(k):
        mm = re.search(r'(?m)^%s\s+(.+)$' % k, b_); return mm.group(1).split(';')[0].strip() if mm else ''
    if g('category') == 'ship': continue
    o = [f for f in expand(g('ownership').split(',')) if f in fac]; edu_own[t_] = set(o)
    for mn in [g('soldier').split(',')[0].strip()] + [x.strip() for x in g('armour_ug_models').split(',') if x.strip()]:
        if mn: mdl[mn.lower()] |= set(o); mdl_units[mn.lower()].add(t_)
modeldb_fix.edu_models_units = mdl_units
have_files = set()
for root in (D, os.path.join(G, 'data')):
    for sub in ('unit_models',):
        for dp, dn, fn in os.walk(os.path.join(root, sub)):
            for f in fn: have_files.add(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/').lower())
for pp in sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))):
    for k in packreader.Pack(pp).entries:
        if k.startswith('data/unit_models/'): have_files.add(k[5:].lower())
def exists(p): return p.replace(chr(92), '/').lower() in have_files
os.makedirs(os.path.join(ST, 'unit_models'), exist_ok=True)
mlive = os.path.join(D, 'unit_models', 'battle_models.modeldb')
mplan, mprob = modeldb_fix.build(mlive, os.path.join(ST, 'unit_models', 'battle_models.modeldb'), dict(mdl), fac, edu_own, exists)
base['unit_models/battle_models.modeldb'] = sha(mlive)
plan['modeldb'] = mplan; plan['modeldb_problems'] = mprob
print('modeldb entries added', len(mplan), 'problems', len(mprob))
plan['art_already_live'] = [a for a in adds if os.path.exists(os.path.join(D, *a.split('/')))]   # re-application: keep live, skip
adds = [a for a in adds if a not in plan['art_already_live']]
json.dump(base, open(os.path.join(HERE, 'BASE.json'), 'w'), indent=1)
json.dump(adds, open(os.path.join(HERE, 'ADDS.json'), 'w'), indent=1)
json.dump(plan, open(os.path.join(HERE, 'stage-plan.json'), 'w'), indent=1)
print('edb changes', len(plan['edb']), 'tokens dropped', dropped, '| art adds', len(plan['art']), 'no source', len(plan['no_source']),
      '| ancillary', plan['ancillary'])
print(collections.Counter(a['from'].split(':')[0] for a in plan['art']))
