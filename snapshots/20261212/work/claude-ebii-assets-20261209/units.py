"""EBII units for DLVA minor peoples: definitions and the transform applied to live files (used by build_units.py and install.py).
Private use only: every EB art file needs the EB team's permission before a public release (CREDITS-EBII.md)."""
import os, re, sys, copy, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'roundtrip'))
from roundtrip import parse, rd
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
E = r'C:\Users\ian_c\Documents\DLVA\Sources\ebii\data'
HOLD = os.path.join(HERE, 'holding-needs-EB-permission')
TAG = 'DLVA EBII units 12-09'
ARAB = ['hejaz', 'uyunids', 'uyunids_qatif', 'nabhani', 'hamdanids', 'hadramawt']
YEMEN = ['hamdanids', 'hadramawt']
HABESHA = ['makuria', 'daju', 'zagwe', 'damot', 'shewa']
# name, EB model, DLVA donor unit (stats, voice, formation), owners, mount (None = donor's), EB texture faction, tweak, text
UNITS = [
 ('Bedouin Camel Archers', 'bedouin_camelry', 'Bedouin Camel Riders', ARAB, 'north arabian camel', 'f_nabatu', {'morale': 1},
  'Bedouin tribesmen shooting from the saddle of the north Arabian camel. Fast, hardy in the desert and frightening to horses, but lightly protected.',
  'Camel-mounted tribal archers of the Arabian deserts.'),
 ('Bedouin Horsemen', 'bedouin_cavalry', 'Granadine Jinetes', ARAB, 'pony', 'f_nabatu', {'morale': -1, 'cost': -60},
  'Tribal horsemen of the Arabian steppe who ride in close, throw their javelins and are gone before a charge can catch them.',
  'Light javelin cavalry of the Bedouin tribes.'),
 ('Bedouin Archers', 'bedouin_archer', 'Desert Archers', ARAB, None, 'f_nabatu', {'skill': 1},
  'Tribesmen with simple bows and little armour, raised from the camps and oases of Arabia. Cheap, quick and useful for wearing down a slower foe.',
  'Light tribal foot archers of Arabia.'),
 ('Bedouin Axemen', 'bedouin_axeman', 'Muslim Swordsmen', ['hejaz', 'nabhani', 'hadramawt'], None, 'f_nabatu', {'weapon': 'axe', 'chg': 1},
  'Tribal warriors armed with heavy axes, who rely on a fierce rush rather than armour or drill.',
  'Light axe-armed tribal infantry of Arabia.'),
 ('Yemeni Highlanders', 'sabaean_highlanders_early', 'Abbysini Tribesmen', YEMEN, None, 'f_saba', {'morale': 1, 'armour': 1},
  'Hill tribesmen of the Yemeni highlands, fighting with spear, sword and small shield in rough country they know well.',
  'Hardy tribal foot from the Yemeni mountains.'),
 ('Yemeni Archers', 'sabean_archer', 'Desert Archers', YEMEN, None, 'f_saba', {'range': 10, 'morale': 1},
  'Archers of the Yemeni towns and valleys, lightly equipped but trained to the bow from youth.',
  'Light foot archers of Yemen.'),
 ('Habesha Archers', 'ethiopian_archer', 'Nubian Archers', HABESHA, None, None, {'morale': 1},
  'The archers of Nubia and the Ethiopian highlands, heirs to a reputation that reaches back to the pharaohs. Their arrows fall thick and fast.',
  'Skilled foot archers of Nubia and Ethiopia.'),
 ('Habesha Spearmen', 'ethiopian_spearman', 'Nubian Spearmen', ['zagwe', 'damot', 'shewa', 'makuria'], None, None, {'armour': 1},
  'Highland spearmen with long spears and hide shields, the backbone of Ethiopian and Nubian levies.',
  'Spear infantry of the Ethiopian highlands.'),
 ('Highland Javelinmen', 'ethiopian_skirmisher', 'Sudanese Javelinmen', ['zagwe', 'damot', 'shewa'], None, None, {'ammo': 1, 'morale': 1},
  'Light skirmishers of the Ethiopian highlands who harass the enemy with javelins before closing with mace and shield.',
  'Javelin skirmishers of the Ethiopian highlands.'),
 ('Saharan Horsemen', 'garamantes_cavalry', 'Granadine Jinetes', ['fezzan', 'kanem'], None, 'f_numidia', {'chg': 1, 'cost': -40},
  'Riders from the oases of the Fezzan and the road to Kanem, armed with javelins and light spears for raid and skirmish.',
  'Light javelin horse of the Sahara.'),
 ('Saharan Javelinmen', 'garamantes_infantry', 'Sudanese Javelinmen', ['fezzan', 'kanem'], None, 'f_numidia', {'skill': 1},
  'Tribal foot of the Saharan oases who fight in loose order with javelins and spear.',
  'Javelin skirmishers of the Sahara.'),
 ('Zenata Horsemen', 'gaetulian_cavalry', 'Granadine Jinetes', ['berbers', 'fezzan'], None, 'f_numidia', {'morale': 1},
  'Berber horsemen of the Zenata and their kin, riding small hardy horses and fighting as they always have: with javelins, at speed.',
  'Berber light javelin cavalry.'),
 ('Berber Javelinmen', 'maures_infantry', 'Kurdish Javelinmen', ['berbers'], None, 'f_numidia', {'morale': 1},
  'Berber tribesmen who skirmish with javelins and close in with the sword when the enemy wavers.',
  'Berber javelin infantry.'),
 ('Alan Horse Archers', 'alan_riders', 'Cuman Horse Archers', ['alania'], None, 'f_sauromatae', {'morale': 1, 'armour': 1},
  'Horse archers of the Alans of the northern Caucasus, descendants of the old steppe peoples, still at home in the saddle.',
  'Alan horse archers.'),
 ('Kipchak Tribal Horse Archers', 'sarmatian_horse_archer', 'Cuman Horse Archers', ['cumans', 'volga_bulgaria'], None, 'f_sauromatae', {'cost': -50, 'morale': -1},
  'Ordinary tribesmen of the Kipchak steppe who follow their khans to war with bow and lasso.',
  'Light horse archers of the Kipchak steppe.'),
 ('Turkmen Tribesmen', 'turan_riders', 'Turkomans', ['cumans', 'alania', 'derbent'], None, 'f_saka', {'armour': -1, 'cost': -60},
  'Turkic tribal riders drawn to the Caucasus frontier by plunder and pay, fighting as horse archers.',
  'Turkic tribal horse archers.'),
 ('Circassian Foot', 'circassian', 'Kurdish Javelinmen', ['alania', 'derbent'], None, None, {'chg': 1, 'armour': 1},
  'Mountain warriors of Circassia and Zikhia who open with javelins and finish with mace and dagger.',
  'Javelin and mace infantry of the north Caucasus.'),
]
REPLACE_ART = [('DLVA hadramawt Yemani Javelinmen', 'sabaean_communal_levy', 'f_saba')]   # art only; stats and owners unchanged
CAMEL_MODEL = 'mount_n_arabiancamel'
SKEL = {'EB_HR_Bowma2_BQ': 'MTW2_CR_Bow', 'EB_HR_Bowma2': 'MTW2_HR_Bow', 'EB_Bowma2_RQ': 'MTW2_Bowman', 'EB_Bowma3_BQ': 'MTW2_Bowman',
        'EB_Fast_Short_Javelin_Prec': 'MTW2_Fast_Javelin', 'EB_Short_Javelin_Prec': 'MTW2_Javelin', 'EB_Overhand_Spear': 'MTW2_Spear',
        'EB_Mace_horizontal_grip_Fast_Mace': 'MTW2_Fast_Mace', 'EB_HR_Javelin': 'MTW2_HR_Javelin', 'EB_HR_Spear': 'MTW2_HR_Spear',
        'fs_camel_new': 'fs_camel'}
ATT = {'EB_Bowman_Primary': 'MTW2_Bowman_Primary', 'EB_Javelin_primary': 'MTW2_Javelin_primary'}
NOWEAP = {'MTW2_Fast_Mace': 'MTW2_Mace_Primary', 'MTW2_Mace': 'MTW2_Mace_Primary', 'MTW2_Spear': 'MTW2_Spear_primary', 'MTW2_Fast_Spear': 'MTW2_Spear_primary',
          'MTW2_HR_Spear': 'MTW2_HR_spear_Primary', 'MTW2_Fast_Swordsman': 'MTW2_Sword_Primary', 'MTW2_CR_Spear': 'MTW2_CR_spear_Primary',
          'MTW2_Fast_Knifeman': 'MTW2_Knife_Primary', 'MTW2_HR_Non_Shield': 'MTW2_Sword_Primary', 'MTW2_Fast_Javelin': 'MTW2_Javelin_primary'}
dictname = lambda n: re.sub(r'\W+', '_', n).strip('_')
mname = lambda m: 'ebii_' + m

def ebmodels():
    return {m['name'].lower(): m for m in parse(rd(os.path.join(E, 'unit_models', 'battle_models.modeldb')))[1]}

def convert(md, owners, texfac):
    """EB model -> DLVA model: renamed, skeletons remapped, one texture/attachment entry per owner + slave + merc"""
    m = copy.deepcopy(md); m['name'] = mname(md['name'])
    pick = lambda rows: next((r for r in rows if r[0] == texfac), rows[0]) if rows else None
    t, a = pick(md['tex']), pick(md['att'])
    facs = list(dict.fromkeys(list(owners) + ['slave', 'merc']))
    m['tex'] = [[f] + t[1:] for f in facs]; m['att'] = [[f] + a[1:] for f in facs] if a else []
    mounts = []
    for ty, s1, s2, w1, w2 in md['mounts']:
        ty = 'Horse' if ty == 'Camel' else ty
        s1, s2 = SKEL.get(s1, s1), SKEL.get(s2, s2)
        fix = lambda w, sk: [ATT.get(x, NOWEAP.get(sk, 'MTW2_Knife_Primary') if x == 'EB_no_weapon' else x) for x in w]
        mounts.append((ty, s1, s2, fix(w1, s1), fix(w2, s2 or s1)))
    m['mounts'] = mounts
    return m, t, a

def files_of(m):
    return sorted({p.replace(chr(92), '/') for p in [f for f, _ in m['lods']] + [x for r in m['tex'] + m['att'] for x in r[1:3]] + [r[3] for r in m['tex']] if p})

def w_str(s): return '%d %s' % (len(s), s) if s else '0'
def write_model(m):
    """one later-model entry in DLVA's modeldb text form"""
    L = ['%s %s %d' % (w_str(m['name']), m['scale'], len(m['lods']))]
    L += ['%s %s' % (w_str(f), d) for f, d in m['lods']]
    L.append(str(len(m['tex']))); L += ['%s\n%s\n%s\n%s' % tuple(w_str(x) for x in r) for r in m['tex']]
    L.append(str(len(m['att']))); L += ['%s\n%s\n%s\n%s' % tuple(w_str(x) for x in r) for r in m['att']]
    L.append(str(len(m['mounts'])))
    for ty, s1, s2, w1, w2 in m['mounts']:
        L.append('%s %s %s' % (w_str(ty), w_str(s1), w_str(s2)))
        L.append(' '.join([str(len(w1))] + [w_str(x) for x in w1])); L.append(' '.join([str(len(w2))] + [w_str(x) for x in w2]))
    L.append(' '.join(m.get('torch') or ['-1', '0', '0', '0', '0', '0', '0']) + ' ')
    return '\n'.join(L)

def edu_block(t, name):
    m = re.search(r'(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)' % re.escape(name), t)
    if not m: raise SystemExit('donor %s not in EDU' % name)
    return m

def field_set(b, key, val):
    b2, n = re.subn(r'(?m)^(%s[ \t]+)[^\r\n]*' % re.escape(key), lambda mm: mm.group(1) + val, b, count=1)
    if not n: raise SystemExit('no %s line' % key)
    return b2

def make_edu(t, spec):
    name, model, donor, owners, mount, texfac, tw, _, _ = spec
    b = edu_block(t, donor).group(0).rstrip() + '\r\n'
    b = re.sub(r'(?m)^type[ \t]+[^\r\n]*', 'type             ' + name, b, count=1)
    b = field_set(b, 'dictionary', '%s      ; %s (EBII art, private use)' % (dictname(name), name))
    b = re.sub(r'(?m)^soldier([ \t]+)[^,]+', lambda mm: 'soldier' + mm.group(1) + mname(model), b, count=1)
    b = re.sub(r'(?m)^officer[^\r\n]*\r?\n', '', b)
    if mount: b = field_set(b, 'mount', mount)
    b = re.sub(r'(?m)^armour_ug_levels[^\r\n]*', 'armour_ug_levels 0', b); b = re.sub(r'(?m)^armour_ug_models[^\r\n]*', 'armour_ug_models ' + mname(model), b)
    att = re.search(r'(?m)^attributes[ \t]+([^\r\n;]*)', b).group(1)
    att2 = ', '.join(x.strip() for x in att.split(',') if x.strip() and x.strip() != 'mercenary_unit')
    b = field_set(b, 'attributes', att2)
    b = field_set(b, 'ownership', ', '.join(owners + ['slave']))
    b = re.sub(r'(?m)^era \d[^\r\n]*\r?\n', '', b)
    # small identity tweaks so no two records share a stat signature
    def num_edit(key, idx, d, lo=0):
        nonlocal b
        m = re.search(r'(?m)^(%s[ \t]+)([^\r\n;]*)' % key, b)
        if not m: return
        parts = [x.strip() for x in m.group(2).split(',')]
        if idx < len(parts) and re.match(r'^-?\d+$', parts[idx]):
            parts[idx] = str(max(lo, int(parts[idx]) + d)); b = b[:m.start(2)] + ', '.join(parts) + b[m.end(2):]
    missile = re.search(r'(?m)^stat_pri[ \t]+[^,]+,[^,]+,\s*(\w+)', b).group(1) != 'no'
    for k, d in tw.items():
        if k == 'morale': num_edit('stat_mental', 0, d, 1)
        elif k == 'armour': num_edit('stat_pri_armour', 0, d)
        elif k == 'skill': num_edit('stat_pri_armour', 1, d)
        elif k == 'chg': num_edit('stat_sec' if missile else 'stat_pri', 1, d)
        elif k == 'range' and missile: num_edit('stat_pri', 3, d)
        elif k == 'ammo' and missile: num_edit('stat_pri', 4, d)
        elif k == 'cost': num_edit('stat_cost', 1, d, 100)
        elif k == 'weapon':
            key = 'stat_sec' if missile else 'stat_pri'
            m = re.search(r'(?m)^(%s[ \t]+)([^\r\n;]*)' % key, b); parts = [x.strip() for x in m.group(2).split(',')]
            parts[8] = 'axe'; b = b[:m.start(2)] + ', '.join(parts) + b[m.end(2):]
    return b

def apply_edu(t):
    out = t.rstrip() + '\r\n\r\n'
    for spec in UNITS:
        if re.search(r'(?m)^type\s+%s\s*$' % re.escape(spec[0]), t): raise SystemExit('REFUSED: %s already in EDU' % spec[0])
        out += make_edu(t, spec) + '\r\n'
    for name, model, _ in REPLACE_ART:
        m = edu_block(out, name); b = m.group(0)
        b = re.sub(r'(?m)^soldier([ \t]+)[^,]+', lambda mm: 'soldier' + mm.group(1) + mname(model), b, count=1)
        b = re.sub(r'(?m)^armour_ug_models[^\r\n]*', 'armour_ug_models ' + mname(model), b)
        b = re.sub(r'(?m)^armour_ug_levels[^\r\n]*', 'armour_ug_levels 0', b)
        out = out[:m.start()] + b + out[m.end():]
    return out

PLACE = {'infantry': [('barracks', 'town_watch'), ('castle_barracks', 'mustering_hall')],
         'cavalry': [('equestrian', 'stables'), ('urban_equestrian', 'racing_track')]}

def apply_edb(t, edu_text):
    """each new unit gets one faction-gated pool at the FIRST level of the standard chains for its category, city and castle alike:
    foot at barracks/town_watch (city) and castle_barracks/mustering_hall (castle); horse at equestrian/stables and
    urban_equestrian/racing_track (both castle chains, as DLV keeps cavalry in castles). Pool 1 0.4 3 (camel archers 1 0.2 2)."""
    cat = {}
    for mm in re.finditer(r'(?ms)^type\s+([^\r\n]+?)\s*$.*?(?=^type\s|\Z)', edu_text):
        c = re.search(r'(?m)^category\s+(\S+)', mm.group(0)); cat[mm.group(1).strip()] = c.group(1) if c else ''
    lines = t.split('\n'); where = {}; target = {}
    for name, model, donor, owners, *_ in UNITS:
        for key in PLACE[cat[name]]: target.setdefault(key, []).append((name, owners))
    idx = {}; chain = None; cur = None; depth = 0
    for i, l in enumerate(lines):
        s = l.split(';')[0].strip()
        m = re.match(r'^building\s+(\S+)$', s)
        if m: chain = m.group(1); continue
        m = re.match(r'^(\S+)\s+(city|castle)\b', s)
        if m and cur is None and (chain, m.group(1)) in target:
            cur = (chain, m.group(1)); depth = 0; lastp = None; capo = None; continue
        if cur:
            if s.startswith('recruit_pool'): lastp = i
            if s == 'capability': capo = i + 1
            depth += s.count('{') - s.count('}')
            if depth == 0 and '}' in s: idx[cur] = lastp if lastp is not None else capo; cur = None
    miss = [k for k in target if idx.get(k) is None]
    if miss: raise SystemExit('REFUSED: no insertion point for %s' % miss)
    crlf = t.count('\r\n') * 2 > t.count('\n')
    for key in sorted(target, key=lambda k: -idx[k]):
        new = []
        for name, owners in target[key]:
            pool = '1   0.2   2' if 'camel' in name.lower() else '1   0.4   3'
            new += ['                ; %s' % TAG, '                recruit_pool "%s"  %s  0  requires factions { %s, }' % (name, pool, ', '.join(owners))]
            where.setdefault(name, []).append('%s/%s' % key)
        lines[idx[key] + 1:idx[key] + 1] = [x + ('\r' if crlf else '') for x in new]
    return '\n'.join(lines), where

def apply_modeldb(t, eb):
    hdr = re.match(r'(22 serialization::archive 3 0 0 0 0 )(\d+)( 0 0)', t)
    n = int(hdr.group(2)); have = {m['name'].lower() for m in parse(t)[1]}
    new = []
    specs = [(s[1], s[3], s[5]) for s in UNITS] + [(m, ['hadramawt'], f) for _, m, f in REPLACE_ART] + [(CAMEL_MODEL, sorted({f for s in UNITS for f in s[3]}), 'f_nabatu')]
    files = set()
    for model, owners, texfac in specs:
        if mname(model) in have: raise SystemExit('REFUSED: model %s already in modeldb' % mname(model))
        m, _, _ = convert(eb[model.lower()], owners, texfac); new.append(write_model(m)); files |= set(files_of(m))
    body = t[:hdr.start(2)] + str(n + len(new)) + t[hdr.end(2):]
    body = body.rstrip() + ' \r\n' + ' \r\n'.join(x.replace('\n', '\r\n') for x in new) + ' \r\n'
    return body, sorted(files)

def apply_mount(t):
    if re.search(r'(?m)^type\s+north arabian camel\s*$', t): raise SystemExit('REFUSED: mount exists')
    m = re.search(r'(?ms)^type\s+camel\s*$.*?(?=^type\s|\Z)', t)
    rows = m.group(0).replace(chr(13), '').rstrip().split(chr(10))
    b = chr(10).join(x for x in rows if not x.startswith(';;') and x.strip() != ';').rstrip()
    b = re.sub(r'(?m)^type(\s+)camel', r'type\1north arabian camel', b, count=1)
    b = re.sub(r'(?m)^model(\s+)\S+', lambda mm: 'model' + mm.group(1) + mname(CAMEL_MODEL), b, count=1)
    return t.rstrip() + '\r\n\r\n; %s: EBII north Arabian camel (fs_camel skeleton, DLVA camel offsets)\r\n' % TAG + b.replace('\r\n', '\n').replace('\n', '\r\n') + '\r\n'

def apply_text(t):
    add = ''
    for name, *_rest in UNITS:
        d = dictname(name); long_, short = _rest[-2], _rest[-1]
        if '{%s}' % d in t: raise SystemExit('REFUSED: text key %s exists' % d)
        add += '{%s}%s\r\n{%s_descr}%s\r\n{%s_descr_short}%s\r\n' % (d, name, d, long_, d, short)
    return t.rstrip('\r\n') + '\r\n' + add

def ebdict():
    edu = rd(os.path.join(E, 'export_descr_unit.txt')); out = {}
    for m in re.finditer(r'(?ms)^type\s+([^\r\n]+?)\s*$.*?(?=^type\s|\Z)', edu):
        s = re.search(r'(?m)^soldier\s+([^,\r\n]+)', m.group(0)); d = re.search(r'(?m)^dictionary\s+(\S+)', m.group(0))
        if s and d: out.setdefault(s.group(1).strip().lower(), d.group(1))
    return out

def ui_files():
    """[(source in holding, target relative to data)] cards + info pictures per owner faction"""
    import glob
    out, dd = [], ebdict()
    for name, model, donor, owners, *_ in UNITS:
        d = dd.get(model.lower())
        c = glob.glob(os.path.join(HOLD, 'ui', 'units', '*', '#%s.tga' % d)); i = glob.glob(os.path.join(HOLD, 'ui', 'unit_info', '*', '%s_info.tga' % d))
        for f in owners + ['mercs']:
            if c: out.append((c[0], 'ui/units/%s/#%s.tga' % (f, dictname(name))))
            if i: out.append((i[0], 'ui/unit_info/%s/%s_info.tga' % (f, dictname(name))))
    return out
