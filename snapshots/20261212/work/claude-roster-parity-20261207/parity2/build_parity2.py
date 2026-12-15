"""Build the parity2 stage on the staged chain: builds-audit (EDB+modeldb) -> recruit additions (EDB) -> parity2.
Inputs: live EDU + text/english/export_units, builds-audit stage EDB/modeldb, recruit-additions transform.
Outputs: stage/data/{export_descr_unit.txt, export_descr_buildings.txt, unit_models/battle_models.modeldb,
text/english/export_units.txt, ui/units/*, ui/unit_info/*}, BASE.json, ADDS.json, PLAN2.json.   py -3.13 build_parity2.py"""
import os, re, sys, json, glob, shutil, hashlib, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, '..', 'claude-builds-audit-20261207', 'modeldb'))
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import design as DS, build_stage as RA, modeldb_fix, packreader
G = RA.G; D = RA.D
if os.environ.get('PARITY_PHASE3'):   # phase 3 (design3.py) on top of parity2; output goes to P2_OUT
    import design3; design3.merge(DS)
BA = os.path.join(os.environ.get('BA_OUT', os.path.join(ROOT, '..', 'claude-builds-audit-20261207')), 'stage', 'data')
OUT = os.environ.get('P2_OUT', HERE)   # install_chain rebuilds into its own folder
ST = os.path.join(OUT, 'stage', 'data')
sha = lambda b: hashlib.sha256(b).hexdigest()
if os.path.isdir(os.path.join(OUT, 'stage')): shutil.rmtree(os.path.join(OUT, 'stage'))
os.makedirs(ST)
fac = RA.load_ctx(); cultures = set(fac.values())
def expand(ts):
    o = []
    for t in ts:
        t = t.strip().rstrip(',')
        if t in cultures: o += [f for f, c in fac.items() if c == t]
        elif t: o.append(t)
    return list(dict.fromkeys(o))
plan = {'grants': [], 'regional': [], 'sig': [], 'place': [], 'colony': [], 'problems': []}

# ---------- base texts
edu_raw = open(os.path.join(D, 'export_descr_unit.txt'), 'rb').read()
ba_edb = open(os.path.join(BA, 'export_descr_buildings.txt'), 'rb').read()
ra = json.load(open(os.path.join(ROOT, 'PLAN.json')))
edb_txt, _ = RA.transform(ba_edb.decode('latin-1'), ra['adds'], fac)
edb_base = edb_txt.encode('latin-1')
mdb_base_path = os.path.join(BA, 'unit_models', 'battle_models.modeldb')
txt_raw = open(os.path.join(D, 'text', 'english', 'export_units.txt'), 'rb').read()
BASE = {'export_descr_unit.txt': sha(edu_raw), 'export_descr_buildings.txt': sha(edb_base),
        'unit_models/battle_models.modeldb': sha(open(mdb_base_path, 'rb').read()), 'text/english/export_units.txt': sha(txt_raw)}

edu = edu_raw.decode('latin-1')
blocks = {}   # type -> (start, end)
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', edu): blocks[m.group(1).strip()] = (m.start(), m.end())
Ul = {k.lower(): k for k in blocks}
def block(t): a, b = blocks[t]; return edu[a:b]
def field(b, k):
    mm = re.search(r'(?m)^%s\s+(.+)$' % k, b); return mm.group(1).split(';')[0].strip() if mm else ''
OWN = {t: set(expand(field(block(t), 'ownership').split(','))) for t in blocks}
DICT = {t: field(block(t), 'dictionary').split()[0] for t in blocks}
# ---------- merged version (PARITY_MERGE=1): no two records with the same stats and model are created or granted to one faction
MERGE = bool(os.environ.get('PARITY_MERGE'))
SKEY_SKIP = re.compile(r'(type|dictionary|ownership|era|info_pic|card_pic|unit_info|recruit_priority_offset|voice_type|accent|banner)\b')
def skey(b):   # everything that plays: stats, attributes, model, officers, mount; not names/owners/art/voice
    return tuple(re.sub(r'\s+', ' ', l.split(';')[0].strip()) for l in b.splitlines()
                 if l.split(';')[0].strip() and not SKEY_SKIP.match(l.split(';')[0].strip()))
KEYS = collections.defaultdict(list)   # stat key -> record types (live first, then new in creation order)
for t in blocks: KEYS[skey(block(t))].append(t)
SKEY = {t: skey(block(t)) for t in blocks}
SKIPPED = set(); LNADD = collections.defaultdict(dict); CMAP = []
plan.update({'merge_grant_skipped': [], 'merge_folded': [], 'merge_sig_retweak': []})

# ---------- text lookup (donor names/descr)
def load_text(raw):
    d = {}; key = None
    for line in raw.decode('utf-16').splitlines():
        m = re.match(r'\s*\{([^}]+)\}(.*)', line)
        if m: key = m.group(1).lower(); d[key] = m.group(2).strip()
        elif key and line.strip(): d[key] += ' ' + line.strip()
    return d
TXT = load_text(txt_raw)

# ---------- current recruitability (for colonies and line copies)
edb_lines = edb_txt.split('\n')
def unit_lines(unit):
    out = []
    for i, l in enumerate(edb_lines):
        s = l.split(';')[0]
        m = re.search(r'recruit_pool\s+"([^"]+)"', s)
        fm = re.search(r'requires\s+factions\s*\{([^}]*)\}', s)
        if m and fm and m.group(1).lower() == unit.lower() and not re.search(r'_never|(?<!not )event_counter is_the_ai', s):
            out.append((i, expand(fm.group(1).split(','))))
    return out
for u in list(DS.GRANTS) + [p[1] for p in DS.PLACE] + [r[1] for r in DS.REGIONAL] + [v[1] for v in DS.SIG.values()]:
    if u not in blocks: raise SystemExit('unknown unit in design: ' + u)

# ---------- colonies: parent mid/late open roster
pj = json.load(open(os.path.join(ROOT, 'parity.json')))
import csv
SCORES = {r['faction']: r for r in csv.DictReader(open(os.path.join(ROOT, 'faction_scores.csv'), encoding='utf-8-sig'))}
for col, par in DS.COLONY_PARENT.items():
    pr = pj['rec'].get(par, {})
    cands = [(v[0], t) for t, v in pr.items() if v[1] == 'open' and v[0] >= 1 and t in blocks
             and 'general_unit' not in field(block(t), 'attributes') and field(block(t), 'category') != 'ship'
             and 'mercenary_unit' not in field(block(t), 'attributes') and col not in OWN[t]]
    cands.sort(key=lambda x: (-x[0], x[1]))
    have = int(SCORES[col]['open_land_units'])
    take = [t for _, t in cands][:max(0, DS.COLONY_CAP - have)]
    for t in take: DS.GRANTS.setdefault(t, []).append(col)
    plan['colony'].append({'faction': col, 'parent': par, 'granted': take})

# ---------- 1 grants: ownership + culture-mate lines
new_lines = {}   # index -> list of extra lines inserted after it
def add_to_line(i, f):
    fm = re.search(r'(requires\s+factions\s*\{)([^}]*)(\})', edb_lines[i])
    body = fm.group(2).rstrip()
    if body and not body.endswith(','): body += ','
    edb_lines[i] = edb_lines[i][:fm.start(2)] + body + ' ' + f + ', ' + edb_lines[i][fm.end(2):]
for u, fs in DS.GRANTS.items():
    lines = unit_lines(u)
    for f in fs:
        if f not in fac: plan['problems'].append('grant to unknown faction %s' % f); continue
        same = [t for t in KEYS[SKEY[u]] if t != u and f in OWN[t]] if MERGE else []
        if same and f not in OWN[u]:   # f already has a record that plays exactly like u: the grant adds nothing
            SKIPPED.add((u, f)); plan['merge_grant_skipped'].append({'unit': u, 'faction': f, 'already_has': same[0]})
            CMAP.append({'merged_away': u, 'kept': same[0], 'how': 'grant skipped (identical unit already owned)', 'factions': f, 'local_name': ''})
            continue
        OWN[u].add(f)
        if any(f in w for i, w in lines): continue
        mates = [i for i, w in lines if any(fac.get(x) == fac[f] for x in w)]
        use = mates or [i for i, w in lines]
        if not use: plan['problems'].append('grant %s -> %s: unit has no recruit line' % (u, f)); continue
        for i in use: add_to_line(i, f)
        lines = unit_lines(u)
        plan['grants'].append({'unit': u, 'faction': f, 'lines': len(use)})

# ---------- line copies for new / placed units: duplicate donor lines for the owners
def copy_lines(new_unit, donor, owners, kind):
    lines = unit_lines(donor); per = collections.defaultdict(list)
    for f in owners:
        own = [i for i, w in lines if f in w]
        if not own: own = [i for i, w in lines if any(fac.get(x) == fac[f] for x in w)]
        if not own: own = [i for i, w in lines]
        if not own: plan['problems'].append('%s %s: donor %s has no lines' % (kind, new_unit, donor)); continue
        for i in own: per[i].append(f)
    for i, fs in per.items():
        l = edb_lines[i]
        l2 = re.sub(r'recruit_pool\s+"[^"]+"', 'recruit_pool "%s"' % new_unit, l, count=1)
        fm = re.search(r'(requires\s+factions\s*\{)([^}]*)(\})', l2)
        l2 = l2[:fm.start(2)] + ' ' + ', '.join(dict.fromkeys(fs)) + ', ' + l2[fm.end(2):]
        new_lines.setdefault(i, []).append(l2)
    return len(per)
for unit, donor, owners in DS.PLACE:
    n = copy_lines(unit, donor, [f for f in owners if f in OWN[unit] or (f in DS.GRANTS.get(unit, []) and (unit, f) not in SKIPPED)], 'place')
    plan['place'].append({'unit': unit, 'donor_lines': donor, 'lines': n})

# ---------- 2 new EDU records (regional + signature)
def tweak(b, kind):
    def edit(key, fn):
        nonlocal b
        m = re.search(r'(?m)^(%s\s+)([^;\n]*)' % key, b)
        if not m: return
        parts = [p.strip() for p in m.group(2).split(',')]
        parts = fn(parts); b = b[:m.start(2)] + ', '.join(parts) + b[m.end(2):]
    def add(i, n, cap=None):
        def f(p):
            try:
                v = float(p[i]) + n; v = min(v, cap) if cap else v
                p[i] = str(int(v)) if float(p[i]).is_integer() else str(round(v, 2))
            except Exception: pass
            return p
        return f
    def mul(i, k): return lambda p: (p.__setitem__(i, str(int(round(float(p[i]) * k)))) or p) if len(p) > i else p
    missile = field(b, 'stat_pri').split(',')[2].strip() != 'no'
    melee_key = 'stat_sec' if missile else 'stat_pri'
    if kind == 'elite': edit('stat_pri_armour', add(0, 1)); edit('stat_mental', add(0, 2)); edit('stat_cost', mul(1, 1.15)); edit('stat_cost', mul(2, 1.15))
    elif kind == 'missile':
        if missile:   # javelin projectiles top out at 91 in the engine (range must stay below it)
            jav = field(b, 'stat_pri').split(',')[2].strip().startswith('javelin')
            edit('stat_pri', add(3, 20, 90 if jav else 250)); edit('stat_pri', add(4, 5))
        else: edit('stat_mental', add(0, 1))
    elif kind == 'shock': edit(melee_key, add(1, 3)); edit(melee_key, add(0, 1))
    elif kind == 'wall': edit('stat_pri_armour', add(1, 2)); edit('stat_mental', add(0, 1))
    elif kind == 'raider': edit(melee_key, add(0, 1)); edit('stat_mental', add(0, 1)); edit('stat_cost', mul(1, 0.9))
    elif kind == 'levy': edit('stat_mental', add(0, 1)); edit('stat_cost', mul(1, 0.85))
    return b
TWEAK_TXT = {'elite': '+1 armour, +2 morale, costlier', 'missile': 'longer range and more ammunition', 'shock': '+3 charge, +1 attack',
             'wall': '+2 defence, +1 morale', 'raider': '+1 attack, +1 morale, cheaper', 'levy': '+1 morale, cheaper'}
new_blocks, new_text, clones = [], [], []
NEWB = {}   # new type -> index in new_blocks
def clone(new_type, new_dict, donor, owners, kind, local, note):
    if new_type in blocks or new_type.lower() in Ul: plan['problems'].append('type exists: ' + new_type); return
    b = block(donor)
    b = re.sub(r'(?m)^type\s+.+$', 'type             ' + new_type, b, count=1)
    b = re.sub(r'(?m)^dictionary\s+.+$', 'dictionary       %s      ; %s' % (new_dict, local), b, count=1)
    b = re.sub(r'(?m)^ownership\s+.+$', 'ownership        ' + ', '.join(owners), b, count=1)
    b = re.sub(r'(?m)^era\s+\d+\s+.*\n', '', b)
    b0 = b; b = tweak(b, kind)
    if MERGE:
        k = skey(b)
        if new_dict.startswith('DLVA_Sig_'):   # a signature must play differently from every other record
            tried = [kind]
            for alt in [x for x in ('elite', 'shock', 'wall', 'missile', 'raider', 'levy') if x != kind] + \
                       [(kind, x) for x in ('elite', 'shock', 'wall', 'raider')]:
                if not KEYS.get(k): break
                b = tweak(tweak(b0, alt[0]), alt[1]) if isinstance(alt, tuple) else tweak(b0, alt)
                k = skey(b); tried.append(alt)
            bump = 0
            while KEYS.get(k) and bump < 6:   # last resort: one more point of morale at a time
                bump += 1; b = re.sub(r'(?m)^(stat_mental\s+)(\d+)', lambda m: m.group(1) + str(int(m.group(2)) + 1), b, count=1)
                k = skey(b)
            if bump: tried.append('morale+%d' % bump)
            if len(tried) > 1:
                last = [x for x in tried if not (isinstance(x, str) and x.startswith('morale'))][-1]
                kind = last if not isinstance(last, tuple) else last[0]
                plan['merge_sig_retweak'].append({'type': new_type, 'tried': [str(x) for x in tried], 'clash_free': not KEYS.get(k)})
                CMAP.append({'merged_away': '', 'kept': new_type, 'how': 'signature re-tweaked (%s played exactly like %s)' % (tried[0], 'another record'),
                             'factions': ', '.join(owners), 'local_name': local})
        elif KEYS.get(k):   # regional record that plays exactly like an existing one: share that record, keep the local name
            T = KEYS[k][0]; dname = TXT.get(DICT[donor].lower(), donor)
            took = []
            for f in owners:
                if any(f in OWN.get(t, ()) for t in KEYS[k]): continue
                OWN.setdefault(T, set()).add(f); took.append(f)
                LNADD[f][DICT[T]] = '%s (%s)' % (local, dname)
            n = copy_lines(T, donor, took, 'fold') if took else 0
            plan['merge_folded'].append({'type': new_type, 'into': T, 'factions': took, 'lines': n})
            CMAP.append({'merged_away': new_type, 'kept': T, 'how': 'record not created: plays exactly like the kept record (same stats and model)',
                         'factions': ', '.join(took), 'local_name': '%s (%s)' % (local, dname)})
            return n
        KEYS[k].append(new_type)
    b = b.rstrip() + '\n\n'
    NEWB[new_type] = len(new_blocks)
    new_blocks.append(b)
    for f in owners: OWN.setdefault(new_type, set()).add(f)
    DICT[new_type] = new_dict
    dd = DICT[donor].lower()
    dname = TXT.get(dd, donor)
    new_text.append((new_dict, '%s (%s)' % (local, dname),
                     '%s: %s. %s.\\n\\n%s' % (local, TWEAK_TXT[kind], note, TXT.get(dd + '_descr', '')),
                     '%s. %s' % (note, TXT.get(dd + '_descr_short', ''))))
    clones.append({'type': new_type, 'dict': new_dict, 'donor': donor, 'owners': owners, 'tweak': kind, 'name': local})
    return copy_lines(new_type, donor, owners, 'clone')
for t, donor, owners, kind, note in DS.REGIONAL:
    d = 'DLVA_Reg_' + re.sub(r'[^A-Za-z0-9]+', '_', t).strip('_')
    n = clone(t, d, donor, owners, kind, t, note); plan['regional'].append({'type': t, 'owners': owners, 'lines': n})
for f, (local, donor, kind) in DS.SIG.items():
    t = 'DLVA %s %s' % (f, donor)
    if t in blocks: plan['problems'].append('signature exists: ' + t); continue
    d = 'DLVA_Sig_%s_%s' % (f, DICT[donor])
    n = clone(t, d, donor, [f], kind, local, 'Signature unit of the %s' % f.replace('_', ' ').title())
    plan['sig'].append({'faction': f, 'type': t, 'name': local, 'lines': n})

# ---------- write EDU: ownership edits + new records
def own_line(t):
    b = block(t); m = re.search(r'(?m)^(ownership\s+)([^;\r\n]*)', b)
    cur = [x.strip() for x in m.group(2).split(',') if x.strip()]
    curx = set(expand(cur)); add = [f for f in sorted(OWN[t]) if f not in curx and f in fac]
    return (blocks[t][0] + m.start(2), blocks[t][0] + m.end(2), ', '.join(cur + add)) if add else None
edits = [e for e in (own_line(t) for t in blocks) if e]
out = edu
for a, b, rep in sorted(edits, reverse=True): out = out[:a] + rep + out[b:]
for t_, i in NEWB.items():   # folds can add owners to a new record after it was made
    nb = new_blocks[i]; m = re.search(r'(?m)^(ownership\s+)([^;\r\n]*)', nb)
    cur = [x.strip() for x in m.group(2).split(',') if x.strip()]
    add = [f for f in sorted(OWN[t_]) if f not in cur]
    if add: new_blocks[i] = nb[:m.start(2)] + ', '.join(cur + add) + nb[m.end(2):]
out = out.rstrip() + '\r\n\r\n' + ''.join(nb.replace('\r\n', '\n').replace('\n', '\r\n') for nb in new_blocks)
open(os.path.join(ST, 'export_descr_unit.txt'), 'wb').write(out.encode('latin-1'))
plan['ownership_edits'] = len(edits); plan['new_records'] = len(new_blocks)

# ---------- write EDB
res = []
for i, l in enumerate(edb_lines):
    res.append(l)
    for x in new_lines.get(i, []): res.append(x)
open(os.path.join(ST, 'export_descr_buildings.txt'), 'wb').write('\n'.join(res).encode('latin-1'))

# ---------- text
t = txt_raw.decode('utf-16')
add = ''.join('\r\n{%s}%s\r\n{%s_descr}%s\r\n{%s_descr_short}%s\r\n' % (d, n, d, de, d, sh) for d, n, de, sh in new_text)
os.makedirs(os.path.join(ST, 'text', 'english'), exist_ok=True)
open(os.path.join(ST, 'text', 'english', 'export_units.txt'), 'wb').write(('\ufeff' + t.lstrip('\ufeff').rstrip() + '\r\n' + add).encode('utf-16-le'))

# ---------- modeldb: textures for every owner of every model of changed/new units
final = out
mdl = collections.defaultdict(set); mdl_units = collections.defaultdict(set); edu_own = {}
for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', final):
    b = m.group(0); t_ = m.group(1).strip()
    if field(b, 'category') == 'ship': continue
    o = [f for f in expand(field(b, 'ownership').split(',')) if f in fac]; edu_own[t_] = set(o)
    for mn in [field(b, 'soldier').split(',')[0].strip()] + [x.strip() for x in field(b, 'armour_ug_models').split(',') if x.strip()]:
        if mn: mdl[mn.lower()] |= set(o); mdl_units[mn.lower()].add(t_)
modeldb_fix.edu_models_units = mdl_units
have = set()
for root in (D, os.path.join(G, 'data')):
    for dp, dn, fn in os.walk(os.path.join(root, 'unit_models')):
        for f in fn: have.add(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/').lower())
for pp in sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))):
    for k in packreader.Pack(pp).entries:
        if k.startswith('data/unit_models/'): have.add(k[5:].lower())
os.makedirs(os.path.join(ST, 'unit_models'), exist_ok=True)
mplan, mprob = modeldb_fix.build(mdb_base_path, os.path.join(ST, 'unit_models', 'battle_models.modeldb'), dict(mdl), fac, edu_own,
                                 lambda p: p.replace(chr(92), '/').lower() in have)
plan['modeldb_added'] = len(mplan); plan['modeldb_problems'] = mprob[:50]

# ---------- cards / info pics for every (dict, owner) now missing
def tree(root):
    idx = collections.defaultdict(list)
    if not os.path.isdir(root): return idx
    for sub in os.listdir(root):
        if sub.lower() not in ('units', 'unit_info'): continue
        for f in os.listdir(os.path.join(root, sub)):
            fd = os.path.join(root, sub, f)
            if os.path.isdir(fd):
                for n in os.listdir(fd): idx[(sub.lower(), n.lower())].append((f.lower(), os.path.join(fd, n)))
    return idx
live = tree(os.path.join(D, 'ui')); bast = tree(os.path.join(BA, 'ui')); gd = tree(os.path.join(G, 'data', 'ui'))
pk = collections.defaultdict(list)
for pp in sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))):
    P = packreader.Pack(pp)
    for k in P.entries:
        s = k.split('/')
        if len(s) == 5 and s[1] == 'ui' and s[2] in ('units', 'unit_info'): pk[(s[2], s[4])].append((s[3], (P, k)))
SRC = [live, bast, gd, pk]
adds = []; missing_art = []
final_types = {m.group(1).strip(): m.group(0) for m in re.finditer(r'(?ms)^type\s+(.+?)\s*$.*?(?=^type\s|\Z)', final)}
donor_of = {c['type']: c['donor'] for c in clones}
for t_, b in final_types.items():
    if field(b, 'category') == 'ship' or 'mercenary_unit' in field(b, 'attributes'): continue
    d = field(b, 'dictionary').split()[0]
    owners = [f for f in expand(field(b, 'ownership').split(',')) if f in fac and f != 'slave']
    for sub, pat in (('units', '#%s.tga'), ('unit_info', '%s_info.tga')):
        n = pat % d
        for f in owners:
            if any(any(x[0] == f.lower() for x in idx.get((sub, n.lower()), [])) for idx in SRC): continue
            if os.path.exists(os.path.join(ST, 'ui', sub, f, n)): continue
            src = None
            for key in ([n] + ([pat % DICT[donor_of[t_]]] if t_ in donor_of else [])):
                for idx in SRC:
                    c = idx.get((sub, key.lower()), [])
                    c = sorted(c, key=lambda x: (fac.get(x[0]) != fac[f], x[0]))
                    if c: src = c[0][1]; break
                if src: break
            if not src: missing_art.append('ui/%s/%s/%s' % (sub, f, n)); continue
            outp = os.path.join(ST, 'ui', sub, f, n); os.makedirs(os.path.dirname(outp), exist_ok=True)
            if isinstance(src, tuple): open(outp, 'wb').write(src[0].read(src[1]))
            else: shutil.copyfile(src, outp)
            adds.append('ui/%s/%s/%s' % (sub, f, n))
plan['art_added'] = len(adds); plan['art_missing'] = missing_art
# an added file must not exist live or in the builds-audit stage (that stage installs first)
adds = [a for a in adds if not os.path.exists(os.path.join(D, *a.split('/')))]
plan['clones'] = clones
json.dump(BASE, open(os.path.join(OUT, 'BASE.json'), 'w'), indent=1)
json.dump(adds, open(os.path.join(OUT, 'ADDS.json'), 'w'), indent=1)
json.dump(plan, open(os.path.join(OUT, 'PLAN2.json'), 'w'), indent=1)
if MERGE:
    json.dump(LNADD, open(os.path.join(OUT, 'LNADD.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    with open(os.path.join(OUT, 'consolidation_map.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, ['merged_away', 'kept', 'how', 'factions', 'local_name']); w.writeheader(); w.writerows(CMAP)
    print('merged: %d grants skipped (identical unit owned), %d regional records folded, %d signatures re-tweaked, %d local names'
          % (len(plan['merge_grant_skipped']), len(plan['merge_folded']), len(plan['merge_sig_retweak']), sum(len(v) for v in LNADD.values())))
print('grants %d | ownership edits %d | new records %d (regional %d, signature %d) | placed %d | modeldb +%d (problems %d) | art +%d missing %d | problems %d'
      % (len(plan['grants']), len(edits), len(new_blocks), len(plan['regional']), len(plan['sig']), len(plan['place']), len(mplan),
         len(mprob), len(adds), len(missing_art), len(plan['problems'])))
for p in plan['problems'][:20]: print(' !', p)
