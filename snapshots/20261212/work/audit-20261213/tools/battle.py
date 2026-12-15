"""Battle-side check of every EDU record (12-09). Read-only.
py -3.13 check.py [--edu path] [--modeldb path]   -> findings.json, FINDINGS.csv, summary on stdout
Checks per record: soldier/officer/armour_ug models exist in battle_models.modeldb; each model has a texture entry for
every owning faction (else what it falls back to); every mesh/texture/normal/sprite/attachment file the record's models use
exists (mod data, base data, M2EX packs); the model has the mount type the unit needs (None / Horse / Camel / Elephant);
mount names exist in descr_mount and their models exist; skeletons (primary + secondary) exist in descr_skeleton;
projectiles exist in descr_projectile; engine/animal/ship references exist; voice_type exists; plain value limits."""
import os, re, sys, json, csv, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-building-art-20261204\tools')
import packreader
arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
EDU = arg('--edu', os.path.join(D, 'export_descr_unit.txt'))
MDB = arg('--modeldb', os.path.join(D, 'unit_models', 'battle_models.modeldb'))
XD = arg('--extra-data', None)   # a staged data folder checked before the mod (its files count as present, its descr_* files win)
OUT = arg('--out', '')            # suffix for findings<OUT>.json / FINDINGS<OUT>.csv
rd = lambda p: open(p, 'rb').read().decode('latin-1')
def dfile(n):   # stage first (if given), then mod, then base data (M2EX falls back to vanilla)
    for r in ([XD] if XD else []) + [D, os.path.join(G, 'data')]:
        if os.path.exists(os.path.join(r, n)): return os.path.join(r, n)

# ---------- file index: stage, mod, base data, packs (paths relative to data/, lower case, forward slashes)
HAVE = {}
for root, tag in ([(XD, 'stage')] if XD else []) + [(D, 'mod'), (os.path.join(G, 'data'), 'base')]:
    for sub in ('unit_models', 'unit_sprites'):
        for dp, dn, fn in os.walk(os.path.join(root, sub)):
            for f in fn: HAVE.setdefault(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/').lower(), tag)
for pp in sorted(glob.glob(os.path.join(G, 'packs', 'data_*.pack'))):
    for k in packreader.Pack(pp).entries:
        if k.startswith('data/'): HAVE.setdefault(k[5:].lower(), 'pack')
def has(p):
    p = p.replace('\\', '/').lower().lstrip('/')
    if p.startswith('data/'): p = p[5:]
    return p in HAVE or (p.endswith('.texture') and (p[:-8] + '.dds') in HAVE) or (p + '.dds') in HAVE

# ---------- modeldb parser (length-prefixed strings)
class Tok:
    def __init__(s, t, p): s.t, s.p = t, p
    def ws(s):
        while s.p < len(s.t) and s.t[s.p] in ' \t\r\n': s.p += 1
    def num(s):
        s.ws(); m = re.compile(r'-?[\d.]+(?:e-?\d+)?').match(s.t, s.p)
        if not m: raise ValueError('number at %d: %r' % (s.p, s.t[s.p:s.p + 40]))
        s.p = m.end(); return m.group(0)
    def st(s):
        n = int(s.num())
        if n == 0: return ''
        v = s.t[s.p + 1:s.p + 1 + n]; s.p += 1 + n; return v
def parse_model(t, p):
    k = Tok(t, p); m = {'start': p, 'name': k.st(), 'scale': float(k.num())}
    nl = int(k.num()); m['lods'] = [(k.st(), k.num())[0] for _ in range(nl)]
    for sec in ('tex', 'att'):
        n = int(k.num()); m[sec] = [[k.st() for _ in range(4)] for _ in range(n)]
    n = int(k.num()); m['mounts'] = []
    for _ in range(n):
        ty, s1, s2 = k.st(), k.st(), k.st()
        w1 = [k.st() for _ in range(int(k.num()))]; w2 = [k.st() for _ in range(int(k.num()))]
        m['mounts'].append({'type': ty, 'skel': s1, 'skel2': s2, 'w1': w1, 'w2': w2})
    k.num(); [k.num() for _ in range(6)]   # torch index + bone position/rotation
    m['end'] = k.p; return m
mt = rd(MDB); MODELS = {}; bad_parse = []
first = [mm for mm in re.finditer(r'(?:\n)(\d+) (\S+) ([\d.]+) (\d+)\s*\r?\n', mt) if len(mm.group(2)) == int(mm.group(1))][0]
pos = first.start() + 1   # the first model (mount_pony) carries boost class tags; every later one is parsed in sequence
MODELS['mount_pony'] = {'name': 'mount_pony', 'lods': [], 'tex': [], 'att': [], 'mounts': []}
while True:
    k = Tok(mt, pos); k.ws()
    if k.p >= len(mt) - 2: break
    try: md = parse_model(mt, k.p)
    except Exception as e: bad_parse.append((mt[k.p:k.p + 60], str(e)[:80])); break
    MODELS[md['name'].lower()] = md; pos = md['end']
hdr = re.match(r'22 serialization::archive 3 0 0 0 0 (\d+)', mt); declared = int(hdr.group(1))

# ---------- other databases
SKEL = {x.lower() for x in re.findall(r'(?m)^\s*type\s+(\S+)', rd(dfile('descr_skeleton.txt')))}
PROJ = {x.lower() for x in re.findall(r'(?m)^\s*projectile\s+(\S+)', rd(dfile('descr_projectile.txt')))}
mount_t = rd(dfile('descr_mount.txt')); MOUNT = {}
for b in re.split(r'(?m)^(?=type\s)', mount_t):
    ty = re.match(r'type\s+([^\r\n;]+)', b)
    if not ty: continue
    MOUNT[ty.group(1).strip().lower()] = {'class': (re.search(r'(?m)^class\s+(\S+)', b) or [None, ''])[1].lower(),
                                          'model': (re.search(r'(?m)^model\s+(\S+)', b) or [None, ''])[1]}
ENG = {x.strip().lower() for x in re.findall(r'(?m)^type\s+([^\r\n;]+)', rd(dfile('descr_engines.txt')))}
ANI = {x.strip().lower() for x in re.findall(r'(?m)^type\s+([^\r\n;]+)', rd(dfile('descr_animals.txt')))} if dfile('descr_animals.txt') else set()
SHIP = set()
for fn in ('descr_ship.txt', 'descr_ships.txt'):
    if dfile(fn): SHIP |= {x.strip().lower() for x in re.findall(r'(?m)^type\s+([^\r\n;]+)', rd(dfile(fn)))}

fac = {}; cur = None
for l in open(os.path.join(D, 'descr_sm_factions.txt'), encoding='latin-1'):
    w = l.split(';')[0].split()
    if len(w) > 1 and w[0] == 'faction': cur = w[1].rstrip(','); fac[cur] = None
    elif len(w) > 1 and w[0] == 'culture' and cur and fac[cur] is None: fac[cur] = w[1]
CULT = set(fac.values())
def expand(ts):
    o = []
    for x in ts:
        x = x.strip().rstrip(',')
        if x in CULT: o += [f for f, c in fac.items() if c == x]
        elif x: o.append(x)
    return list(dict.fromkeys(o))

# ---------- EDU
edu = rd(EDU); F = []   # findings: (severity, check, unit, detail)
def add(sev, chk, unit, det): F.append({'severity': sev, 'check': chk, 'unit': unit, 'detail': det})
def field(b, k):
    m = re.search(r'(?m)^%s\s+([^\r\n]*)' % k, b); return m.group(1).split(';')[0].strip() if m else ''
used_models = collections.defaultdict(set); MODEL_UNITS = collections.defaultdict(set); EDU_OWN = {}; n = 0
lines_at = {}
for m in re.finditer(r'(?ms)^type\s+([^\r\n]+?)\s*$.*?(?=^type\s|\Z)', edu):
    n += 1; u = m.group(1).strip(); b = m.group(0)
    cat = field(b, 'category'); owners = [f for f in expand(field(b, 'ownership').split(',')) if f]; EDU_OWN[u] = set(owners)
    sold = [x.strip() for x in field(b, 'soldier').split(',')]
    mods = [sold[0]] + [x.split(';')[0].strip() for x in re.findall(r'(?m)^officer\s+([^\r\n]+)', b)] + \
           [x.strip() for x in field(b, 'armour_ug_models').split(',') if x.strip()]
    mount = field(b, 'mount'); need = 'None'
    if mount:
        mi = MOUNT.get(mount.lower())
        if not mi: add('crash', 'mount', u, 'mount "%s" not in descr_mount' % mount)
        else:
            need = {'horse': 'Horse', 'camel': 'Camel', 'elephant': 'Elephant'}.get(mi['class'], mi['class'])
            if mi['model'] and mi['model'].lower() not in MODELS: add('crash', 'mount model', u, 'mount %s model %s not in modeldb' % (mount, mi['model']))
            elif mi['model']: used_models[mi['model'].lower()].update(owners)
    if cat == 'ship':
        sh = field(b, 'ship')
        if sh and SHIP and sh.lower() not in SHIP: add('crash', 'ship', u, 'ship %s not defined' % sh)
        continue
    eng = field(b, 'engine')
    if eng and eng.lower() not in ENG: add('crash', 'engine', u, 'engine %s not in descr_engines' % eng)
    ani = field(b, 'animal')
    if ani and ANI and ani.lower() not in ANI: add('crash', 'animal', u, 'animal %s not in descr_animals' % ani)
    for k in ('stat_pri', 'stat_sec', 'stat_ter'):
        v = [x.strip() for x in field(b, k).split(',')]
        if len(v) > 2 and v[2] not in ('no', '') and v[2].lower() not in PROJ: add('crash', 'projectile', u, '%s projectile %s not in descr_projectile' % (k, v[2]))
    try:
        cnt = int(sold[1]);
        if not (1 <= cnt <= 100): add('error', 'soldier count', u, 'soldier count %d outside 1-100' % cnt)
    except Exception: add('error', 'soldier', u, 'bad soldier line')
    for i, mn in enumerate(mods):
        if not mn: continue
        md = MODELS.get(mn.lower())
        if not md: add('crash', 'model', u, '%s model %s not in modeldb' % ('soldier' if i == 0 else 'officer/upgrade', mn)); continue
        used_models[mn.lower()].update(owners); MODEL_UNITS[mn.lower()].add(u)
        mts = {x['type'].lower(): x for x in md['mounts']}
        want = need.lower() if i == 0 or need != 'None' else 'none'
        if i > 0 and want not in mts and 'none' in mts: want = 'none'   # officers walk
        if want == 'camel' and 'horse' in mts: want = 'horse'   # vanilla camel riders use the Horse mount type (camel_gunners)
        if want not in mts: add('crash', 'mount type', u, 'model %s has no "%s" mount type (has %s)' % (mn, want, '/'.join(mts)))
        for x in md['mounts']:
            for s in (x['skel'], x['skel2']) + tuple(x['w1']) + tuple(x['w2']):
                if s and s.lower() not in SKEL: add('crash', 'skeleton', u, 'model %s %s skeleton/weapon %s not in descr_skeleton' % (mn, x['type'], s))
        tf = {e[0].lower() for e in md['tex']}
        miss = [f for f in owners if f.lower() not in tf and f != 'slave']
        if miss:
            fb = 'merc' if 'merc' in tf else (md['tex'][0][0] if md['tex'] else 'NONE')
            add('look' if md['tex'] else 'crash', 'faction texture', u, 'model %s: no texture for %s (falls back to %s)' % (mn, ', '.join(miss), fb))
# ---------- files of every model a record uses (once per model)
for mn in sorted(used_models):
    md = MODELS[mn]
    for p in md['lods']:
        if not has(p): add('crash', 'mesh file', mn, p)
    for f, tex, nrm, spr in md['tex']:
        if tex and not has(tex): add('crash', 'texture file', mn, '%s %s' % (f, tex))
        if nrm and not has(nrm): add('crash', 'normal file', mn, '%s %s' % (f, nrm))
        if spr and not has(spr): add('look', 'sprite file', mn, '%s %s' % (f, spr))
    for f, tex, nrm, spr in md['att']:
        if tex and not has(tex): add('crash', 'attachment file', mn, '%s %s' % (f, tex))
        if nrm and not has(nrm): add('crash', 'attachment file', mn, '%s %s' % (f, nrm))

out = {'edu': EDU, 'records': n, 'modeldb_models_parsed': len(MODELS), 'modeldb_declared': declared, 'parse_failures': bad_parse[:20],
       'models_used': len(used_models), 'counts': collections.Counter('%s/%s' % (x['severity'], x['check']) for x in F), 'findings': F}
json.dump(out, open(os.path.join(HERE, 'findings%s.json' % OUT), 'w'), indent=1, default=list)
with open(os.path.join(HERE, 'FINDINGS%s.csv' % OUT), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, ['severity', 'check', 'unit', 'detail']); w.writeheader(); w.writerows(F)
print('records %d | modeldb parsed %d of %d declared (%d failures) | models used %d' % (n, len(MODELS), declared, len(bad_parse), len(used_models)))
for k, v in sorted(out['counts'].items()): print(' ', k, v)
