"""Build the DLVA building-art fill stage. Read-only on MOD/GAME; writes only under OUT.
Run: py -3.13 tools/build.py
"""
import os, re, json, shutil, glob, collections, sys
sys.path.insert(0, os.path.dirname(__file__))
import packreader

GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180')
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(OUT, 'stage', 'data', 'ui')
VEX = os.path.join(OUT, 'vanilla-extract')

CULTURES = ['northern_european', 'southern_european', 'eastern_european', 'greek', 'middle_eastern',
            'mesoamerican', 'nativeindian', 'steppe', 'african']
ANY = CULTURES
DONORS = {
    'african': ['middle_eastern'],
    'steppe': ['middle_eastern', 'eastern_european'],
    'nativeindian': ['mesoamerican'],
    'mesoamerican': ['nativeindian', 'southern_european'],
}
for c in ['northern_european', 'southern_european', 'eastern_european', 'greek', 'middle_eastern']:
    DONORS.setdefault(c, ['northern_european'])
DONORS['greek'] = ['eastern_european', 'northern_european']   # Orthodox art first
VANILLA_PREF = {
    'african': ['middle_eastern'], 'steppe': ['middle_eastern', 'eastern_european'],
    'mesoamerican': ['mesoamerican', 'nativeindian', 'southern_european'],
    'nativeindian': ['nativeindian', 'mesoamerican', 'southern_european'],
}

def order(target, pref, include_self):
    seq = ([target] if include_self else []) + pref + ANY
    out = []
    for c in seq:
        if c not in out and (include_self or c != target):
            out.append(c)
    return out

# ---------- factions -> culture
fac_cult = {}
cur = None
for line in open(os.path.join(MOD, 'data', 'descr_sm_factions.txt'), encoding='latin-1'):
    line = line.split(';')[0].split()
    if len(line) >= 2 and line[0] == 'faction':
        cur = line[1].rstrip(',')
    elif len(line) >= 2 and line[0] == 'culture' and cur:
        fac_cult[cur] = line[1]

# ---------- EDB levels
def tokens_to_cultures(toks, unknown):
    s = set()
    for t in toks:
        if t in CULTURES:
            s.add(t)
        elif t in fac_cult:
            if fac_cult[t] in CULTURES:
                s.add(fac_cult[t])
        else:
            unknown[t] += 1
    return s

levels = collections.OrderedDict()   # level -> (building, set(cultures))
unknown = collections.Counter()
text = [l.split(';')[0] for l in open(os.path.join(MOD, 'data', 'export_descr_buildings.txt'), encoding='latin-1')]
building = None; depth = 0; level_names = []
for raw in text:
    s = raw.strip()
    if depth == 0:
        m = re.match(r'building\s+(\S+)', s)
        if m:
            building = m.group(1); level_names = []
    if depth == 1 and s.startswith('levels'):
        level_names = s.split()[1:]
    if depth == 2 and level_names:
        w = s.split()
        if w and w[0] in level_names:
            lvl = w[0]
            fac_clauses = re.findall(r'(not\s+)?factions\s*\{([^}]*)\}', s)
            inc, exc = set(), set()
            for neg, body in fac_clauses:
                toks = [t.strip() for t in body.replace(',', ' ').split() if t.strip()]
                (exc if neg else inc).update(tokens_to_cultures(toks, unknown))
            cults = (inc if inc else set(CULTURES)) - exc
            if lvl in levels:
                levels[lvl] = (levels[lvl][0], levels[lvl][1] | cults)
            else:
                levels[lvl] = (building, cults)
    depth += raw.count('{') - raw.count('}')

# ---------- art indexes
def index_dir(d):
    """lowercase filename -> full path for files in d (non-recursive)."""
    r = {}
    if os.path.isdir(d):
        for f in os.listdir(d):
            p = os.path.join(d, f)
            if os.path.isfile(p):
                r[f.lower()] = p
    return r

def culture_dirs(root):
    """root has ui/<culture>/buildings; returns {culture: (bld_index, construction_index)}"""
    res = {}
    for c in CULTURES:
        b = None
        for cand in os.listdir(root) if os.path.isdir(root) else []:
            if cand.lower() == c:
                b = os.path.join(root, cand)
        if not b:
            continue
        bd = next((os.path.join(b, x) for x in os.listdir(b) if x.lower() == 'buildings'), None)
        if not bd:
            continue
        cd = next((os.path.join(bd, x) for x in os.listdir(bd) if x.lower() == 'construction'), None)
        res[c] = (index_dir(bd), index_dir(cd) if cd else {})
    return res

mod_art = culture_dirs(os.path.join(MOD, 'data', 'ui'))
SRC = r'C:\Users\ian_c\Documents\DLVA\Sources'
dlv_art = [(n, culture_dirs(os.path.join(SRC, n, 'data', 'UI')))
           for n in [r'DLVBB4.36\DLVBB4.6', r'DLVBB4.35\DLVBB4.35', r'DLV 6.0\DLV 6.0']]
king_roots = [('GAME data', os.path.join(GAME, 'data', 'ui'))] + \
    [('mods/' + k, os.path.join(GAME, 'mods', k, 'data', 'ui')) for k in ['americas', 'crusades', 'british_isles', 'teutonic']]
king_art = [(n, culture_dirs(r)) for n, r in king_roots]

packs = []
for p in sorted(glob.glob(os.path.join(GAME, 'packs', 'data_*.pack'))):
    pk = packreader.Pack(p)
    keys = {k for k in pk.entries if k.startswith('data/ui/') and '/buildings/' in k}
    if keys:
        packs.append((pk, keys))
pack_index = {}  # (culture, sub, lowername) -> (pack, key)
for pk, keys in packs:
    for k in keys:
        parts = k.split('/')  # data ui culture buildings [construction] file
        c = parts[2]; sub = 'construction' if len(parts) == 6 and parts[4] == 'construction' else 'b'
        pack_index.setdefault((c, sub, parts[-1]), (pk, k))

KINDS = [('icon', 'b', '#{c}_{l}.tga'), ('card', 'b', '#{c}_{l}_constructed.tga'), ('construction', 'construction', '#{c}_{l}.tga')]

def mod_has(c, sub, name):
    """True if the game already finds this file: loose in MOD, or the same culture's file in the vanilla packs."""
    if c in mod_art and name.lower() in mod_art[c][0 if sub == 'b' else 1]:
        return True
    if (c, sub, name.lower()) in pack_index:
        PACK_PROVIDED[c] += 1
        return True
    return False
PACK_PROVIDED = collections.Counter()

def pack_extract(hit):
    pk, key = hit
    dst = os.path.join(VEX, *key.split('/')[1:])
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'wb') as f:
            f.write(pk.read(key))
    return 'packs:' + os.path.basename(pk.path), dst

def find_source(target, l, kind, sub, pat):
    # a. what the game shows for another culture in this mod (its loose MOD file, else its vanilla pack file)
    for d in order(target, DONORS[target], False):
        nm = pat.format(c=d, l=l).lower()
        if d in mod_art:
            p = mod_art[d][0 if sub == 'b' else 1].get(nm)
            if p:
                return 'mod', d, p
        hit = pack_index.get((d, sub, nm))
        if hit:
            tier, dst = pack_extract(hit)
            return tier, d, dst
    # a2. original DLV source art (target culture itself first)
    for d in order(target, DONORS[target], True):
        for n, art in dlv_art:
            if d in art:
                nm = pat.format(c=d, l=l).lower()
                p = art[d][0 if sub == 'b' else 1].get(nm)
                if p:
                    return 'dlv:' + n.split(chr(92))[0], d, p
    # b. kingdoms / loose game files (target culture itself first)
    for d in order(target, DONORS[target], True):
        for n, art in king_art:
            if d in art:
                nm = pat.format(c=d, l=l).lower()
                p = art[d][0 if sub == 'b' else 1].get(nm)
                if p:
                    return 'kingdoms:' + n, d, p
    # c. vanilla packs
    for d in order(target, VANILLA_PREF.get(target, DONORS[target]), True):
        hit = pack_index.get((d, sub, pat.format(c=d, l=l).lower()))
        if hit:
            tier, dst = pack_extract(hit)
            return tier, d, dst
    return None

if os.path.isdir(os.path.join(OUT, 'stage')):
    shutil.rmtree(os.path.join(OUT, 'stage'))
manifest = []
stats = collections.defaultdict(collections.Counter)
still_missing = collections.defaultdict(list)   # level -> [(culture, kind)]
needed_levels = collections.defaultdict(set)

def base_levels(l):
    out = []
    for suf in ('_sh', '_ib', '_or'):
        if l.endswith(suf):
            out.append(l[:-len(suf)])
    if l.startswith('h_'):
        out.append(l[2:])
    return out

for l, (bld, cults) in levels.items():
    for c in CULTURES:
        if c not in cults:
            continue
        have = {k: mod_has(c, sub, pat.format(c=c, l=l)) for k, sub, pat in KINDS}
        if have['icon'] and have['card'] and have['construction']:
            continue
        filled_icon = None
        for kind, sub, pat in KINDS:
            if have[kind]:
                continue
            name = pat.format(c=c, l=l)
            src = find_source(c, l, kind, sub, pat)
            tier = None
            if src is None:
                # d. faith variant -> base level's picture (own culture first, then the normal donor search)
                for base in base_levels(l):
                    bn = pat.format(c=c, l=base)
                    own = (mod_art.get(c, ({}, {}))[0 if sub == 'b' else 1].get(bn.lower()))
                    if not own and (c, sub, bn.lower()) in pack_index:
                        own = pack_extract(pack_index[(c, sub, bn.lower())])[1]
                    if own:
                        src = ('base-level:' + base, c, own); break
                    s2 = find_source(c, base, kind, sub, pat)
                    if s2:
                        src = ('base-level:' + base + '/' + s2[0], s2[1], s2[2]); break
            if src is None and kind == 'construction':
                # construction picture from the icon (target's own, or the one just filled)
                own = mod_art.get(c, ({}, {}))[0].get(('#%s_%s.tga' % (c, l)).lower())
                if own:
                    src = ('from-icon', c, own)
                elif filled_icon:
                    src = ('from-icon', filled_icon[1], filled_icon[2])
            if src is None:
                stats[c]['missing_' + kind] += 1
                still_missing[l].append((c, kind))
                continue
            tier, donor, path = src
            rel = os.path.join(c, 'buildings', *(['construction'] if sub == 'construction' else []), name)
            dst = os.path.join(STAGE, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(path, dst)
            if kind == 'icon':
                filled_icon = src
            t = tier.split(':')[0]
            stats[c][t + '_' + kind] += 1
            manifest.append({'file': 'data/ui/' + rel.replace(os.sep, '/'), 'level': l, 'building': bld,
                             'kind': kind, 'tier': tier, 'donor_culture': donor, 'source': path})

json.dump({'levels': len(levels), 'files': manifest}, open(os.path.join(OUT, 'stage-manifest.json'), 'w'), indent=1)
json.dump({'pack_provided': PACK_PROVIDED, 'stats': stats, 'still_missing': still_missing, 'unknown_tokens': unknown,
           'levels': {l: [b, sorted(c)] for l, (b, c) in levels.items()},
           'packs_with_building_art': [os.path.basename(pk.path) for pk, _ in packs]},
          open(os.path.join(OUT, 'build-data.json'), 'w'), indent=1)
print('levels', len(levels), 'files staged', len(manifest))
for c in CULTURES:
    print(c, dict(stats[c]))
print('pack provided', dict(PACK_PROVIDED)); print('levels with any still-missing', len(still_missing))
print('unknown tokens', unknown.most_common(10))
