"""Build new-faction slot skeletons on the LIVE install (or on a base stage) by cloning a template faction of the same culture.
usage: build_slots.py BASE_DATA OUT_DATA TIERS            e.g. TIERS="Major,Strong Minor"
BASE_DATA is read for every file (live data dir, optionally overlaid: files found in $OVERLAY take precedence).
Touches: descr_sm_factions.txt, descr_character.txt, descr_model_strat.txt, descr_banners_new.xml, descr_sounds_accents.txt,
descr_names.txt, descr_ex.txt (max_factions), imperial_campaign descr_strat.txt / descr_win_conditions.txt / campaign_script.txt.
Rosters (EDU, EDB, modeldb, cards) and logos come from the rosters thread; families from the families thread."""
import sys, os, re, json, csv, hashlib, colorsys
B, O, TIERS = sys.argv[1], sys.argv[2], [t.strip() for t in sys.argv[3].split(',')]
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
for l in open(os.path.join(HERE, 'gazetteer', 'new-factions-1180.txt'), encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        p = l.rstrip('\n').split('|')
        if p[2] in TIERS: reg.append(dict(id=p[0], name=p[1], tier=p[2], sets=p[3].split(';'), culture=p[4], religion=p[5], note=p[7]))
ids = [r['id'] for r in reg]; T = {r['id']: TEMPLATE[r['id']] for r in reg}
rows = {r['sname']: r for r in csv.DictReader(open(os.path.join(HERE, 'settlements-live-named.csv'), encoding='utf-8'))}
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
# ---------- descr_strat ----------
t, nl, b0 = rd(C + 'descr_strat.txt'); L = t.split(nl)
def sections():
    sec = {}; cur = None; end = None
    for i, l in enumerate(L):
        m = re.match(r'^faction\s+(\w+)', l)
        if m: cur = m.group(1); sec[cur] = [i, None]
        if 'start of regions section' in l: end = i; break
    k = list(sec)
    for a, b in zip(k, k[1:]): sec[a][1] = sec[b][0]
    sec[k[-1]][1] = end; return sec, end
def settlement_block(a, b, region):
    i = a
    while i < b:
        if L[i].startswith('settlement'):
            j = i; d = 0; seen = False; rg = None
            while True:
                j += 1; d += L[j].count('{') - L[j].count('}'); seen |= '{' in L[j]
                m = re.match(r'^\s*region\s+(\S+)', L[j]); rg = rg or (m and m.group(1))
                if seen and d == 0: break
            if rg == region: return i, j + 1
            i = j
        i += 1
def char_spans(a, b, x, y):
    out = []; i = a
    while i < b:
        m = re.match(r'^character\s+(.*?),.*\bx\s+(\d+),\s*y\s+(\d+)', L[i])
        if m and (m.group(2), m.group(3)) == (x, y):
            j = i + 1
            while j < b and re.match(r'^\s*(army|unit)\b', L[j]): j += 1
            out.append((i, j))
            i = j; continue
        i += 1
    return out
tpl_head = {}
sec, _ = sections()
for f, (a, b) in sec.items():
    tpl_head[f] = [l for l in L[a + 1:a + 4] if l.startswith(('ai_label', 'denari'))]
moves = []
newsec = {r['id']: [] for r in reg}; newchars = {r['id']: [] for r in reg}
for r in reg:
    for s in r['sets']:
        row = rows[s]; sec, _ = sections(); own = row['owner']; a, b = sec[own]
        bl = settlement_block(a, b, row['region']); assert bl, (s, own)
        blk = L[bl[0]:bl[1]]; del L[bl[0]:bl[1]]
        sec, _ = sections(); a, b = sec[own]; spans = char_spans(a, b, row['x'], row['y']); moved = []
        for i, j in reversed(spans):
            line = L[i]
            if own == 'slave' or ' general,' in line and 'named character' not in line:
                if own == 'slave': moved.append('removed rebel: ' + line.strip()[:70]); del L[i:j]
                else: moved.append('to %s: %s' % (r['id'], line.strip()[:70])); newchars[r['id']].append(L[i:j]); del L[i:j]
            else:  # named family member: send home to own capital tile
                capm = None
                for k in range(a, b):
                    mm = re.match(r'^\s*region\s+(\S+)', L[k])
                    if mm: capm = mm.group(1); break
                HOME = {'ireland': 'Sligo'}  # Connacht's own seat; Armagh is Cenel nEogain in the gazetteer
                cap = rows[HOME[own]] if own in HOME else next(v for v in rows.values() if v['region'] == capm)
                L[i] = re.sub(r'x\s+\d+,\s*y\s+\d+', 'x %s, y %s' % (cap['x'], cap['y']), line); moved.append('sent home to %s: %s' % (cap['sname'], line.strip()[:70]))
            sec, _ = sections(); a, b = sec[own]
        newsec[r['id']].append(blk); moves.append(dict(settlement=s, frm=own, to=r['id'], chars=moved))
sec, end = sections()
ins = end - 1 if L[end - 1].startswith(';;;') else end
txt = []
for r in reg:
    tp = T[r['id']]; head = tpl_head.get(tp, ['ai_label\t\tdefault', 'denari 5000'])
    den = {'Major': 8000, 'Strong Minor': 5000}.get(r['tier'], 3000)
    txt += ['faction %s, %s' % (r['id'], L[sec[tp][0]].split(',', 1)[1].strip()), [h for h in head if h.startswith('ai_label')][0], 'denari %d' % den, '']
    for blk in newsec[r['id']]: txt += blk + ['']
    for ch in newchars[r['id']]: txt += ch + ['']
L[ins:ins] = txt
# every faction must be in playable/unlockable/nonplayable: append new ids to nonplayable (before its 'end')
np = next(i for i, l in enumerate(L) if l.strip() == 'nonplayable')
ne = next(i for i in range(np + 1, len(L)) if L[i].strip() == 'end')
listed = {l.strip() for l in L[:ne]}
L[ne:ne] = ['\t' + r['id'] for r in reg if r['id'] not in listed]
wr(C + 'descr_strat.txt', nl.join(L), b0)
# ---------- win conditions ----------
t, nl, b0 = rd(C + 'descr_win_conditions.txt')
add = ''
for r in reg:
    capreg = rows[r['sets'][0]]['region']; tk = {'Major': 25, 'Strong Minor': 18}.get(r['tier'], 12)
    add += nl + '%s%shold_regions %s%stake_regions %d%sshort_campaign hold_regions %s%stake_regions %d%s' % (r['id'], nl, capreg, nl, tk, nl, capreg, nl, max(5, tk // 2), nl)
wr(C + 'descr_win_conditions.txt', t.rstrip() + nl + add, b0)
# ---------- campaign_script personalities ----------
t, nl, b0 = rd(C + 'campaign_script.txt'); pers = dict(re.findall(r'^set_ai_personality\s+(\w+)\s+(\w+)', t, re.M))
lines = t.split(nl); last = max(i for i, l in enumerate(lines) if l.startswith('set_ai_personality'))
lines[last + 1:last + 1] = ['set_ai_personality %s %s' % (r['id'], pers.get(T[r['id']], 'neutral')) for r in reg]
wr(C + 'campaign_script.txt', nl.join(lines), b0)
log['moves'] = moves; log['files'] = outs
json.dump(log, open(os.path.join(O, '..', 'SLOTS.json'), 'w'), indent=1)
json.dump({'base': {k: v['base'] for k, v in outs.items()}, 'stage': {k: v['stage'] for k, v in outs.items()}}, open(os.path.join(O, '..', 'BASE.json'), 'w'), indent=1)
print(len(ids), 'factions; max_factions', n_sm)
for m in moves: print(m['settlement'], m['frm'], '->', m['to'], '|', '; '.join(m['chars']) or '-')
for k, v in outs.items(): print(k, v['base'][:8], '->', v['stage'][:8])
