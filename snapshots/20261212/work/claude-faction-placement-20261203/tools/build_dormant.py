"""DORMANT variant of build_slots.py: breakaway slots from gazetteer/dormant-slots.txt, each a descr_strat section with
dead_until_resurrected, no settlements, no characters, listed nonplayable. usage: build_dormant.py BASE_DATA OUT_DATA
BASE_DATA is read for every file (live data dir, optionally overlaid: files found in $OVERLAY take precedence).
Touches: descr_sm_factions.txt, descr_character.txt, descr_model_strat.txt, descr_banners_new.xml, descr_sounds_accents.txt,
descr_names.txt, descr_ex.txt (max_factions), imperial_campaign descr_strat.txt / descr_win_conditions.txt / campaign_script.txt.
Rosters (EDU, EDB, modeldb, cards) and logos come from the rosters thread; families from the families thread."""
import sys, os, re, json, csv, hashlib, colorsys
B, O = sys.argv[1], sys.argv[2]
OVL = os.environ.get('OVERLAY')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = '/world/maps/campaign/imperial_campaign/'
TEMPLATE = {  # new id -> donor faction of the same culture (art, voices, banners, names, ai label, personality)
 'qara_khitai': 'cumans', 'ghurids': 'persians', 'volga_bulgaria': 'cumans', 'zagwe': 'makuria', 'kanem': 'makuria', 'halych': 'kyiv',
 'polotsk': 'kyiv', 'smolensk': 'kyiv', 'volhynia': 'kyiv', 'chernihiv': 'kyiv', 'ryazan': 'vladimir', 'salghurids': 'persians',
 'kerman_seljuks': 'persians', 'ahlatshahs': 'persians', 'bavandids': 'persians', 'shirvan': 'persians', 'kilwa': 'hejaz', 'ghana': 'makuria',
 'pomerania': 'poland', 'thomond': 'ireland', 'desmond': 'ireland', 'austria': 'holy_roman_empire',
 # batch 2 (Minor)
 'cenel_neogain': 'ireland', 'carinthia': 'holy_roman_empire', 'hainaut': 'flanders', 'sinjar': 'zengids_mosul', 'saltuqids': 'rum',
 'mengujekids': 'rum', 'inalids': 'zengids_mosul', 'derbent': 'persians', 'ahmadilis': 'persians', 'khuzestan': 'persians', 'yazd': 'persians',
 'kish': 'persians', 'hormuz': 'persians', 'nishapur': 'khwarezm', 'sultan_shah': 'khwarezm', 'uyunids': 'abbasids', 'uyunids_qatif': 'abbasids',
 'nabhani': 'hejaz', 'hadramawt': 'hejaz', 'hamdanids': 'hejaz', 'alania': 'georgia', 'turov_pinsk': 'kyiv', 'pereyaslavl': 'kyiv',
 'ancona': 'pisa', 'fezzan': 'ayyubids', 'gao': 'berbers', 'soso': 'makuria', 'kano': 'makuria', 'ife': 'makuria', 'benin': 'makuria',
 'daju': 'makuria', 'mixtec': 'tlaxcalans', 'tututepec': 'tlaxcalans', 'zapotecs': 'tlaxcalans', 'culhuacan': 'tlaxcalans', 'cholula': 'tlaxcalans',
 'mayapan': 'mayans', 'cihuatan': 'mayans', 'etowah': 'cahokia', 'moundville': 'cahokia', 'santarem': 'marajoara_chiefdoms', 'norse_greenland': 'iceland',
 # batch 3 (CK3 1178 reference, 2026-12-04)
 'duklja': 'serbia', 'estonians': 'lithuania', 'semigallians': 'lithuania', 'prussians': 'lithuania', 'perm': 'lithuania', 'mordvins': 'lithuania',
 'damot': 'makuria', 'shewa': 'hejaz', 'manden': 'makuria', 'djenne': 'berbers',
 # batch 4 (EU5 carve-outs + Andes, 2026-12-04)
 'champagne': 'france', 'savoy': 'sicily', 'montferrat': 'sicily', 'burgundy': 'france', 'brandenburg': 'holy_roman_empire',
 'wanka': 'cundiboyacense_communities', 'cajamarca': 'cundiboyacense_communities', 'chimor': 'cundiboyacense_communities',
}
def src(rel):
    p = os.path.join(OVL, rel.lstrip('/')) if OVL else None
    return p if p and os.path.exists(p) else os.path.join(B, rel.lstrip('/'))
def rd(rel):
    b = open(src(rel), 'rb').read(); t = b.decode('latin-1')
    if t.count('\r\n') * 2 > t.count('\n'):  # CRLF file: normalise stray LF-only lines
        return t.replace('\r\n', '\n').replace('\n', '\r\n'), '\r\n', b
    return t, '\n', b
outs = {}
def wr(rel, t, base):
    data = t.encode('latin-1'); p = os.path.join(O, rel.lstrip('/')); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(data)
    outs[rel] = dict(base=hashlib.sha256(base).hexdigest(), stage=hashlib.sha256(data).hexdigest())
reg = []
for l in open(os.path.join(HERE, 'gazetteer', 'dormant-slots.txt'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        p = l.rstrip('\n').split('|')
        reg.append(dict(id=p[0], name=p[1], tier='Dormant', donor=p[3], culture=p[4], religion=p[5], note='breakaway slot (dead_until_resurrected)'))
ids = [r['id'] for r in reg]; T = {r['id']: r['donor'] for r in reg}
log = {'factions': ids}
# ---------- descr_sm_factions ----------
t, nl, b0 = rd('/descr_sm_factions.txt')
assert not any(re.search(r'^faction\s+%s\b' % i, t, re.M) for i in ids), 'already present'
blocks = {}
for m in re.finditer(r'^faction\s+(\w+)\b.*$', t, re.M):
    s = m.start(); e = t.find(nl + ';;;;', s); e = len(t) if e < 0 else e
    nx = re.search(r'^faction\s', t[m.end():], re.M); e = min(e, m.end() + nx.start() - 1) if nx else e
    blocks[m.group(1)] = t[s:e].rstrip()
def colour(k, n):
    h = (k * 0.618034) % 1.0; r, g, b = colorsys.hsv_to_rgb(h, 0.65, 0.75 if k % 2 else 0.55); return int(r * 255), int(g * 255), int(b * 255)
add = []
for k, r in enumerate(reg):
    blk = blocks[T[r['id']]].split(nl)
    out = []
    for l in blk:
        if re.match(r'^horde_', l): continue
        l = re.sub(r'^faction(\s+)\w+.*$', lambda m: 'faction' + m.group(1) + r['id'], l)
        l = re.sub(r'^(culture\s+)\w+', lambda m: m.group(1) + r['culture'], l)
        l = re.sub(r'^(religion\s+)\w+', lambda m: m.group(1) + r['religion'], l)
        l = re.sub(r'^(logo_index\s+)\S+', lambda m: m.group(1) + 'FACTION_LOGO_' + r['id'].upper(), l)
        l = re.sub(r'^(small_logo_index\s+)\S+', lambda m: m.group(1) + 'SMALL_FACTION_LOGO_' + r['id'].upper(), l)
        if l.startswith('primary_colour'): c = colour(k + 1, len(reg)); l = re.sub(r'red \d+, green \d+, blue \d+', 'red %d, green %d, blue %d' % c, l)
        if l.startswith('custom_battle_availability'): l = re.sub(r'yes', 'no', l)
        out.append(l)
    add.append('; DLVA 1180 %s faction from the gazetteer (template %s). %s' % (r['tier'], T[r['id']], r['note']) + nl + nl.join(out).rstrip() + nl + nl + ';' * 100)
# append before the slave block if present at end, else at end
t2 = t.rstrip() + nl + nl + (nl + nl).join(add) + nl
wr('/descr_sm_factions.txt', t2, b0)
# ---------- descr_character: clone every 'faction <tpl>' block inside each type ----------
t, nl, b0 = rd('/descr_character.txt'); L = t.split(nl); out = []; i = 0
while i < len(L):
    m = re.match(r'^faction\s+(\w+)\s*$', L[i])
    if m:
        j = i + 1
        while j < len(L) and L[j].strip() and not L[j].startswith(('faction', 'type', ';')): j += 1
        blk = L[i:j]; out += blk
        for nid, tp in T.items():
            if tp == m.group(1): out += [''] + ['faction\t\t\t' + nid] + blk[1:]
        i = j; continue
    out.append(L[i]); i += 1
wr('/descr_character.txt', nl.join(out), b0)
# ---------- descr_model_strat: texture lines ----------
t, nl, b0 = rd('/descr_model_strat.txt'); out = []
for l in t.split(nl):
    out.append(l); m = re.match(r'^(texture\s+)(\w+)(\s*,.*)$', l)
    if m:
        for nid, tp in T.items():
            if tp == m.group(2): out.append(m.group(1) + nid + m.group(3))
wr('/descr_model_strat.txt', nl.join(out), b0)
# ---------- banners ----------
t, nl, b0 = rd('/descr_banners_new.xml'); out = []
for l in t.split(nl):
    out.append(l); m = re.search(r'Faction="(\w+)"', l)
    if m:
        for nid, tp in T.items():
            if tp == m.group(1): out.append(l.replace('Faction="%s"' % tp, 'Faction="%s"' % nid))
wr('/descr_banners_new.xml', nl.join(out), b0)
# ---------- sound accents ----------
t, nl, b0 = rd('/descr_sounds_accents.txt'); out = []
for l in t.split(nl):
    m = re.match(r'^(\s*factions\s+)(.*)$', l)
    if m:
        fl = [x.strip() for x in m.group(2).split(',')]
        fl += [nid for nid, tp in T.items() if tp in fl and nid not in fl]; l = m.group(1) + ', '.join(fl)
    out.append(l)
wr('/descr_sounds_accents.txt', nl.join(out), b0)
# ---------- descr_names: clone template pool ----------
t, nl, b0 = rd('/descr_names.txt'); pools = {}
for m in re.finditer(r'^faction:\s*(\w+)\s*$', t, re.M):
    e = re.search(r'^faction:', t[m.end():], re.M); pools[m.group(1)] = t[m.end(): m.end() + e.start() if e else len(t)]
add = ''.join(nl + '; DLVA 1180 placeholder pool cloned from %s (rosters/families thread to replace)%sfaction: %s' % (tp, nl, nid) + pools[tp].rstrip() + nl for nid, tp in T.items() if not re.search(r'^faction:\s*%s\s*$' % nid, t, re.M))
wr('/descr_names.txt', t.rstrip() + nl + add, b0)
# ---------- descr_ex max_factions ----------
t, nl, b0 = rd('/descr_ex.txt'); n_sm = len(re.findall(r'^faction\s+\w+', open(os.path.join(O, 'descr_sm_factions.txt'), encoding='latin-1').read(), re.M))
t2 = re.sub(r'^max_factions\s+\d+', 'max_factions %d' % n_sm, t, flags=re.M); wr('/descr_ex.txt', t2, b0); log['max_factions'] = n_sm
# ---------- descr_strat: dormant sections after the last faction section (before diplomacy/regions), ids in nonplayable ----------
t, nl, b0 = rd(C + 'descr_strat.txt'); L = t.split(nl)
end = next(i for i, l in enumerate(L) if 'start of regions section' in l)
dip = next((i for i, l in enumerate(L) if 'start of diplomacy section' in l), None)
ins = dip if dip is not None and dip < end else (end - 1 if L[end - 1].startswith(';;;') else end)
lab = {}
for i, l in enumerate(L[:end]):
    m = re.match(r'^faction\s+(\w+)', l)
    if m:
        for k in range(i + 1, i + 4):
            if L[k].startswith('ai_label'): lab[m.group(1)] = L[k]
txt = []
for r in reg:
    assert not any(re.match(r'^faction\s+%s\b' % r['id'], l) for l in L), r['id']
    txt += ['; DLVA breakaway slot: no land until the colonial breakaway event hands it regions',
            'faction %s, balanced smith' % r['id'], lab.get(r['donor'], 'ai_label\t\tdefault'), 'dead_until_resurrected', 'denari 10000', '']
L[ins:ins] = txt
np = next(i for i, l in enumerate(L) if l.strip() == 'nonplayable')
ne = next(i for i in range(np + 1, len(L)) if L[i].strip() == 'end')
listed = {l.strip() for l in L[:ne]}
L[ne:ne] = ['\t' + r['id'] for r in reg if r['id'] not in listed]
wr(C + 'descr_strat.txt', nl.join(L), b0)
# ---------- campaign_script personalities ----------
t, nl, b0 = rd(C + 'campaign_script.txt'); pers = dict(re.findall(r'^set_ai_personality\s+(\w+)\s+(\w+)', t, re.M))
lines = t.split(nl); last = max(i for i, l in enumerate(lines) if l.startswith('set_ai_personality'))
lines[last + 1:last + 1] = ['set_ai_personality %s %s' % (r['id'], pers.get(r['donor'], 'steadfast')) for r in reg]
wr(C + 'campaign_script.txt', nl.join(lines), b0)
log['files'] = outs
json.dump(log, open(os.path.join(O, '..', 'SLOTS.json'), 'w'), indent=1)
print(len(ids), 'dormant factions; max_factions', n_sm)
for k, v in outs.items(): print(k, v['base'][:8], '->', v['stage'][:8])
