"""Temple stage: every faction gets the temple of its own faith, new faiths get trees of their own.
usage: python build_temples.py OUT          (reads live, or BASE_DATA env)
Writes OUT/data/... (EDB, both export_buildings.txt, new icons) + OUT/BASE.json for install_faiths.py.

1. Removes the 129th-tree test (dlva_tree_test) and its text; its icons go on the delete list.
2. Main temple trees: level gates and priest lines get the list of every faction of the tree's faith
   (from live descr_sm_factions). Other lines (recruit pools etc.) are untouched.
3. temple_pagan (Mesoamerican pyramids) is retagged to sun and gated to sun factions.
4. New trees, cloned with a level-name suffix (text + icons copied, names prefixed with the faith):
   temple_shia (+castle) <- temple_muslim(+castle), temple_ibadi <- temple_muslim,
   temple_oriental (+castle) <- temple_orthodox(+castle), temple_african <- temple_velnias,
   temple_spirit <- temple_pagan.
"""
import sys, os, re, json, hashlib, shutil, collections
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
D = os.environ.get('BASE_DATA') or LIVE
OUT = sys.argv[1]
CR = chr(13) + chr(10)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
EDB_P = '/export_descr_buildings.txt'
TXT_P = ['/text/export_buildings.txt', '/text/english/export_buildings.txt']
edb = open(D + EDB_P, encoding='utf-8', errors='surrogateescape', newline='').read()
NL = CR if CR in edb else chr(10)

# ---- factions by religion
sm = open(D + '/descr_sm_factions.txt', encoding='utf-8', errors='surrogateescape').read()
fac = {}
for b in re.split(r'(?m)^(?=faction\s)', sm):
    m = re.match(r'faction\s+([^\s,]+)', b)
    if not m: continue
    c = re.search(r'(?m)^\s*culture\s+(\S+)', b); r = re.search(r'(?m)^\s*religion\s+(\S+)', b)
    fac[m.group(1)] = (c.group(1), r.group(1))
byrel = collections.defaultdict(list)
for f, (c, r) in fac.items():
    if f != 'slave': byrel[r].append(f)
def flist(rel): return 'factions { ' + ', '.join(sorted(byrel[rel])) + ', }'

# ---- tree blocks
def find_tree(t, name):
    m = re.search(r'(?m)^building\s+%s\s*$' % re.escape(name), t)
    if not m: raise KeyError(name)
    end = re.compile(r'(?m)^\}').search(t, re.compile(r'(?m)^    plugins').search(t, m.start()).end()).end()
    return m.start(), end
def get_tree(t, name): i, j = find_tree(t, name); return t[i:j]
def put_tree(t, name, block): i, j = find_tree(t, name); return t[:i] + block + t[j:]

report = {'trees_before': len(re.findall(r'(?m)^building\s', edb))}
# 1. drop the test tree
if re.search(r'(?m)^building\s+dlva_tree_test', edb):
    i, j = find_tree(edb, 'dlva_tree_test')
    edb = edb[:i].rstrip() + NL + edb[j:].lstrip(CR)
    if not edb.endswith(NL): edb += NL

LEVEL_RE = re.compile(r'(?m)^(        \S+\s+(?:(?:city|castle)\s+)?requires\s+)factions\s*\{[^}]*\}')
PRIEST_RE = re.compile(r'(?m)^(\s+agent\s+priest\s+\S+\s+requires\s+)factions\s*\{[^}]*\}')
def regate(block, rel):
    block = LEVEL_RE.sub(lambda m: m.group(1) + flist(rel), block)
    return PRIEST_RE.sub(lambda m: m.group(1) + flist(rel), block)
def levels(block): return re.search(r'(?m)^\s*levels\s+([^\r\n]+)', block).group(1).split()

# 2. main trees
MAIN = {'temple_catholic': 'catholic', 'temple_catholic_castle': 'catholic', 'temple_orthodox': 'orthodox',
        'temple_orthodox_castle': 'orthodox', 'temple_muslim': 'islam', 'temple_muslim_castle': 'islam',
        'temple_velnias': 'pagan', 'temple_velnias_mongols': 'tengriism'}
for name, rel in MAIN.items():
    edb = put_tree(edb, name, regate(get_tree(edb, name), rel))
# 3. temple_pagan -> sun (clone for spirit taken from the original first)
pagan_src = get_tree(edb, 'temple_pagan')
b = re.sub(r'(?m)^(\s*religion\s+)pagan', r'\1sun', pagan_src, count=1)
edb = put_tree(edb, 'temple_pagan', regate(b, 'sun'))

# 3b. other Mesoamerican faith buildings tagged pagan (ball court, sweat bath, skull rack, observatory) push Sun worship
for name in ('ball_court', 'temazcal', 'skull_rack', 'observatory'):
    try: blk = get_tree(edb, name)
    except KeyError: continue
    edb = put_tree(edb, name, re.sub(r'(?m)^(\s*religion\s+)pagan', r'\g<1>sun', blk, count=1))
# 4. clones
CLONES = [  # new tree, source, faith, level suffix, name prefix, castle twin (new, source) or None
    ('temple_shia', 'temple_muslim', 'shia', '_sh', 'Shia', ('temple_shia_castle', 'temple_muslim_castle')),
    ('temple_ibadi', 'temple_muslim', 'ibadi', '_ib', 'Ibadi', None),
    ('temple_oriental', 'temple_orthodox', 'oriental', '_or', 'Oriental', ('temple_oriental_castle', 'temple_orthodox_castle')),
    ('temple_african', 'temple_velnias', 'african', '_af', 'Ancestral', None),
    ('temple_spirit', 'temple_pagan', 'spirit', '_sp', 'Spirit', None),
]

MOSQUE_D = '{f} mosque{s}. It spreads {faith} among the people of the province and trains its preachers.'
NAMES = {}
for suf, faith, word in (('_sh', 'Shia Islam', 'Shia'), ('_ib', 'Ibadi Islam', 'Ibadi')):
    for lvl, nm in (('small_masjid', 'Small Masjid'), ('masjid', 'Masjid'), ('minareted_masjid', 'Minareted Masjid'), ('jama', 'Jama'),
                    ('great_jama', 'Great Jama'), ('c_small_masjid', 'Small Garrison Masjid'), ('c_masjid', 'Garrison Masjid')):
        NAMES[lvl + suf] = ('%s %s' % (word, nm), 'A %s %s. It spreads %s among the people of the province and trains its preachers.' % (word, nm.lower(), faith))
for lvl, nm in (('small_church_o', 'Small Church'), ('church_o', 'Church'), ('abbey_o', 'Monastery'), ('cathedral_o', 'Cathedral'),
                ('huge_cathedral_o', 'Great Cathedral'), ('small_chapel_o', 'Small Chapel'), ('chapel_o', 'Chapel')):
    NAMES[lvl + '_or'] = ('Oriental ' + nm, 'A %s of the Oriental Churches (Armenian, Coptic, Ethiopian and Syriac). It spreads their faith in the province and trains its priests.' % nm.lower())
NAMES.update({
    'temple_velnias_af': ('Ancestral Shrine', 'A shrine to the ancestors and the spirits of the land. It spreads the traditional faith of the region and keeps order.'),
    'm_temple_velnias_af': ('House of the Orisha', 'A temple house where priests keep the rites of the gods and ancestors. It spreads the traditional faith and keeps order.'),
    'gm_temple_velnias_af': ('Great Sacred Grove', 'A great sacred grove and temple, seat of a powerful priesthood. It spreads the traditional faith and keeps order.'),
    'pyramid_sp': ('Medicine Lodge', 'A lodge where healers and elders keep the sacred bundles and rites. It spreads the local spirit traditions.'),
    'great_pyramid_sp': ('Sacred Mound', 'A raised mound where the community gathers for the great ceremonies. It spreads the local spirit traditions.'),
    'high_temple_sp': ('Great Council House', 'A great ceremonial house on a high mound, centre of the spiritual life of the people. It spreads the local spirit traditions.'),
})
renames = {}   # old level -> (new level, prefix)
new_blocks = []
def clone(new, src, rel, suf, prefix, convert_to):
    block = pagan_src if src == 'temple_pagan' else get_tree(edb, src)
    lv = levels(block)
    for l in lv: renames[l + suf] = (l, prefix)
    block = re.sub(r'(?m)^building\s+%s\s*$' % src, 'building ' + new, block, count=1)
    block = re.sub(r'(?m)^(\s*religion\s+)\S+', lambda m: m.group(1) + rel, block, count=1)
    # rename level ids (levels line, level headers, upgrades entries)
    for l in sorted(lv, key=len, reverse=True):
        block = re.sub(r'(?m)(?<![\w])%s(?![\w])' % re.escape(l), l + suf, block)
    block = re.sub(r'(?m)^(\s*)convert_to\s+[A-Za-z_]\w*', (lambda m: m.group(1) + 'convert_to ' + convert_to) if convert_to else '', block)
    if not convert_to:
        block = re.sub(r'(?m)^[ \t]*convert_to\s+[A-Za-z_]\w*[^\n]*\n', '', block)
    return regate(block, rel)
for new, src, rel, suf, prefix, twin in CLONES:
    new_blocks.append(clone(new, src, rel, suf, prefix, twin[0] if twin else None))
    if twin:
        new_blocks.append(clone(twin[0], twin[1], rel, suf, prefix, new))
edb = edb.rstrip() + NL + NL + (NL + NL).join(b.replace(CR, chr(10)).replace(chr(10), NL).rstrip() for b in new_blocks) + NL
report['trees_after'] = len(re.findall(r'(?m)^building\s', edb))
report['factions_by_faith'] = {r: len(v) for r, v in sorted(byrel.items())}

os.makedirs(OUT + '/data/text/english', exist_ok=True)
open(OUT + '/data' + EDB_P, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(edb)
base = {EDB_P: sha(D + EDB_P)}

# ---- text (both copies)
cultures = sorted(d for d in os.listdir(D + '/ui') if os.path.isdir(os.path.join(D, 'ui', d, 'buildings')))
TEST_KEYS = re.compile(r'\r?\n\{dlva_tree_test[^}]*\}[^\r\n]*')
for p in TXT_P:
    raw = open(D + p, 'rb').read(); assert raw[:2] == b'\xff\xfe', p
    t = raw[2:].decode('utf-16-le')
    t = TEST_KEYS.sub('', t)
    add = []
    for nl_ in sorted(renames):
        name, desc = NAMES[nl_]
        for c in [''] + ['_' + c for c in cultures]:
            add += ['{%s%s}%s' % (nl_, c, name), '{%s%s_desc}%s' % (nl_, c, desc), '{%s%s_desc_short}%s' % (nl_, c, desc.split('. ')[0] + '.')]
    t = t.rstrip(CR) + CR + CR.join(add) + CR
    open(OUT + '/data' + p, 'wb').write(b'\xff\xfe' + t.encode('utf-16-le'))
    base[p] = sha(D + p)
    report['text_lines_' + p] = len(add)
assert set(renames) <= set(NAMES), set(renames) - set(NAMES)

# ---- icons
new_files, missing = [], []
for nl_, (ol, prefix) in sorted(renames.items()):
    for c in cultures:
        d = os.path.join(D, 'ui', c, 'buildings')
        names = {fn.lower(): fn for fn in os.listdir(d)}
        for suf in ('', '_constructed'):
            want = ('#%s_%s%s.tga' % (c, nl_, suf))
            src = names.get(('#%s_%s%s.tga' % (c, ol, suf)).lower())
            srcpath = os.path.join(d, src) if src else None
            if not srcpath:   # borrow from another culture
                for c2 in cultures:
                    d2 = os.path.join(D, 'ui', c2, 'buildings')
                    p2 = os.path.join(d2, '#%s_%s%s.tga' % (c2, ol, suf))
                    if os.path.exists(p2): srcpath = p2; break
            if not srcpath: missing.append(want); continue
            rel = '/ui/%s/buildings/%s' % (c, want)
            if os.path.exists(D + rel): continue
            os.makedirs(os.path.dirname(OUT + '/data' + rel), exist_ok=True)
            shutil.copy2(srcpath, OUT + '/data' + rel); new_files.append(rel)
delete = ['/ui/%s/buildings/#%s_dlva_tree_test%s.tga' % (c, c, s) for c in cultures for s in ('', '_constructed')]
delete = [f for f in delete if os.path.exists(D + f)]
report.update({'new_icons': len(new_files), 'missing_icons': missing[:20], 'n_missing_icons': len(missing),
               'new_levels': sorted(renames)})
json.dump({'base': base, 'new_files': new_files, 'delete_files': delete, 'report': report},
          open(OUT + '/BASE.json', 'w'), indent=1)
print(json.dumps(report, indent=1))

# ---- descr_strat: starting temples of factions whose faith moved to a new tree
STRAT_P = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
RETYPE = {'shia': ('temple_muslim', 'temple_shia', '_sh'), 'ibadi': ('temple_muslim', 'temple_ibadi', '_ib'),
          'oriental': ('temple_orthodox', 'temple_oriental', '_or'), 'spirit': ('temple_pagan', 'temple_spirit', '_sp')}
CASTLE = {'temple_muslim_castle': {'shia': ('temple_shia_castle', '_sh')}, 'temple_orthodox_castle': {'oriental': ('temple_oriental_castle', '_or')}}
st = open(D + STRAT_P, encoding='utf-8', errors='surrogateescape', newline='').read()
out, cur, changed = [], None, []
for line in st.splitlines(True):
    m = re.match(r'\s*faction\s+([^\s,]+)', line)
    if m: cur = m.group(1)
    m = re.match(r'(\s*type\s+)(\w+)\s+(\w+)(.*)$', line, re.S)
    if m and cur in fac:
        rel = fac[cur][1]; tree, lvl = m.group(2), m.group(3)
        hit = None
        if rel in RETYPE and RETYPE[rel][0] == tree: hit = (RETYPE[rel][1], RETYPE[rel][2])
        elif tree in CASTLE and rel in CASTLE[tree]: hit = CASTLE[tree][rel]
        if hit and (lvl + hit[1]) in renames:
            line = m.group(1) + hit[0] + ' ' + lvl + hit[1] + m.group(4); changed.append('%s: %s %s -> %s' % (cur, tree, lvl, hit[0]))
    out.append(line)
if changed:
    os.makedirs(os.path.dirname(OUT + '/data' + STRAT_P), exist_ok=True)
    open(OUT + '/data' + STRAT_P, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(''.join(out))
    B = json.load(open(OUT + '/BASE.json')); B['base'][STRAT_P] = sha(D + STRAT_P); B['report']['strat_retyped'] = changed
    json.dump(B, open(OUT + '/BASE.json', 'w'), indent=1)
print('strat retyped', len(changed)); print('\n'.join(changed))
