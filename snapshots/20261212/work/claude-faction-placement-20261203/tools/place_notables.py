"""Notable persons: rulers + heirs to the capital with dlva_ruler_/dlva_heir_ ancillaries; historical lords into the
settlement they held in 1180 with its dlva_title_<settlement>. Then fix_stacks.py restores one army per settlement
(leader keeps the capital; the heir stands on the nearest free tile beside it; lords keep their seat).
usage: place_notables.py LIVE_DATA TITLE_NAMES_CSV WORKDIR   -> WORKDIR/data/.../descr_strat.txt (pre-fix) + NOTABLES.json"""
import sys, os, re, json, csv, shutil
CRC = chr(13)
L, TN, WD = sys.argv[1:4]
C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
cen = json.load(open('census.json')); sn = json.load(open('region_settlement.json'))
anc = {r['ancillary'] for r in csv.DictReader(open(TN, encoding='utf-8'))}
sett2reg = {v: k for k, v in sn.items()}
# historical lords, 1180: (faction, character name in descr_strat, settlement internal name, why)
LORDS = [
 ('aragon', 'Ramon Berenguer', None, 'Count of Provence'),
 ('denmark', 'Absalon Hvide', None, 'Bishop of Roskilde'),
 ('ayyubids', 'al-Adil', None, "Saladin's governor of Egypt"),
 ('ayyubids', 'Turan-Shah', None, 'governor at Alexandria, d. 1180'),
 ('ayyubids', 'Taqi_ad-Din', None, 'lord of Hama from 1178'),
 ('ayyubids', 'Farrukh-Shah', None, 'lord of Baalbek, governor of Damascus'),
 ('jerusalem', 'Renaud of_Chatillon', None, 'lord of Oultrejordain at Kerak'),
 ('jerusalem', 'Joscelin of_Courtenay', None, 'seneschal, lands about Acre'),
 ('england', 'Ranulf de_Glanvill', None, 'justiciar of England from 1180'),
 ('england', 'Richard Plantagenet', None, 'Duke of Aquitaine at Poitiers'),
 ('holy_roman_empire', 'Otto von_Wittelsbach', None, 'Duke of Bavaria from 1180'),
 ('holy_roman_empire', 'Konrad von_Staufen', None, 'Count Palatine of the Rhine'),
 ('holy_roman_empire', 'Bernhard von_Anhalt', None, 'Duke of Saxony from 1180'),
 ('poland', 'Mieszko the_Old', None, 'Duke of Greater Poland'),
 ('castile', 'Diego Lopez_de_Haro', None, 'lord of Biscay, tenant of Najera'),
 ('bohemia', 'Konrad Ota', None, 'Moravian prince of Znojmo and Brno'),
 ('sicily', 'Margaritone of_Brindisi', None, 'admiral, count of Malta, of Brindisi'),
 ('hejaz', 'Qasim ibn_Muhanna', None, 'Emir of Medina'),
 ('sweden', 'Birger Brosa', None, 'Jarl, of Ostergotland'),
 ('chernihiv', 'Igor Svyatoslavich', None, 'Prince of Novgorod-Seversky'),
 ('chernihiv', 'Vsevolod Svyatoslavich', None, 'Prince of Trubchevsk and Kursk'),
 ('papal_states', 'Ubaldo Allucingoli', None, 'cardinal, later Lucius III'),
 ('france', 'Robert of_Dreux', None, 'Count of Dreux, brother of Louis VII'),
]
SEAT = {'Ramon Berenguer': 'Marseille', 'Absalon Hvide': 'Roskilde', 'al-Adil': 'Cairo', 'Turan-Shah': 'Alexandria',
        'Taqi_ad-Din': 'Hama', 'Farrukh-Shah': 'Baalbek', 'Renaud of_Chatillon': 'Kerak', 'Joscelin of_Courtenay': 'Acre',
        'Ranulf de_Glanvill': 'Winchester', 'Richard Plantagenet': 'Poitiers', 'Otto von_Wittelsbach': 'Regensburg',
        'Konrad von_Staufen': 'Worms', 'Bernhard von_Anhalt': 'Magdeburg', 'Mieszko the_Old': 'Poznan',
        'Diego Lopez_de_Haro': 'Najera', 'Konrad Ota': 'Brno', 'Margaritone of_Brindisi': 'Brindisi',
        'Qasim ibn_Muhanna': 'Medina', 'Birger Brosa': 'Linkoping', 'Igor Svyatoslavich': 'Novgorod-Seversky',
        'Vsevolod Svyatoslavich': 'Kursk', 'Ubaldo Allucingoli': 'Benevento', 'Robert of_Dreux': 'Chartres'}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notables_new as NN
LORDS = [x for x in LORDS if x[1] not in NN.DROP_SEATS]
for (f_, n_), (seat_, why_) in NN.EXTRA_SEATS.items(): LORDS.append((f_, n_, None, why_)); SEAT[n_] = seat_
SKIP_CAPITAL = {'tripoli'}   # first-listed settlement is not the historical seat; leader stays where he is
B = r'C:/Users/ian_c/Documents/DLVA/work/claude-faction-placement-20261203'
disp = {}
b = open(L + '/text/english/imperial_campaign_regions_and_settlement_names.txt', 'rb').read().decode('utf-16')
for m in re.finditer(r'(?m)^\{([^}]+)\}([^\r\n]*)', b): disp[m.group(1)] = m.group(2).strip()
d2s = {}
for r, s in sn.items(): d2s.setdefault(disp.get(s, s), []).append((r, s))
tile = {}
for f, x in cen.items():
    for r in x['regions']: pass
# settlement tiles: reuse census (cap_tile only) -> recompute via strat_census mapping
sys.path.insert(0, B + '/tools')
txt = open(L + C, encoding='latin-1', newline='').read(); lines = txt.split('\n')
import numpy as np, collections
def rd(p):
    bb = open(p, 'rb').read(); w = bb[12] | bb[13] << 8; h = bb[14] | bb[15] << 8
    a = np.frombuffer(bb, np.uint8, offset=18 + bb[0], count=w * h * 3).reshape(h, w, 3)
    a = (a[..., 2].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 0]
    return a if not (bb[17] & 0x20) else a[::-1]
k = rd(L + '/world/maps/base/map_regions.tga'); H, W = k.shape
ln = [l.split(';')[0].strip() for l in open(L + '/world/maps/base/descr_regions.txt', encoding='latin-1').read().replace(CRC, '').split('\n')]; ln = [l for l in ln if l]
col = {}
for i, l in enumerate(ln):
    m = re.fullmatch(r'(\d+)\s+(\d+)\s+(\d+)', l)
    if m and i >= 4: r_, g_, b_ = map(int, m.groups()); col[(r_ << 16) | (g_ << 8) | b_] = ln[i - 5] if ln[i - 4].startswith('legion:') else ln[i - 4]
for y, x in zip(*np.nonzero(k == 0)):
    c = collections.Counter(int(k[yy, xx]) for yy in range(max(0, y - 1), min(H, y + 2)) for xx in range(max(0, x - 1), min(W, x + 2)) if int(k[yy, xx]) in col)
    if c: tile[col[c.most_common(1)[0][0]]] = (int(x), int(y))
# index character lines per faction
fac = None; idx = {}
for i, l in enumerate(lines):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: fac = m.group(1)
    m = re.match(r'character\s+([^,]+),\s*named character,\s*(?:male|female)\s*,([^\r\n]*)', l)
    if m: idx[(fac, m.group(1).strip())] = (i, 'leader' if re.search(r'\bleader\b', m.group(2)) else 'heir' if re.search(r'\bheir\b', m.group(2)) else '')
plan = []
CRC = chr(13)
STILES = None
LEFT = []
def faction_bounds(i):
    a = i
    while a > 0 and not re.match(r'faction\s', lines[a]): a -= 1
    b = i + 1
    while b < len(lines) and not re.match(r'faction\s', lines[b]): b += 1
    return a, b
def captain_name(a, b):
    for j in range(a, b):
        m = re.match(r'character\s+([^,]+),\s*general\s*,', lines[j])
        if m: return m.group(1).strip()
    return None
def move(i, xy):
    global STILES
    if STILES is None: STILES = set(tile.values())
    m = re.search(r'x\s+(\d+),\s*y\s+(\d+)', lines[i]); old = (int(m.group(1)), int(m.group(2)))
    if old == tuple(xy): return
    a, b = faction_bounds(i)
    others = [j for j in range(a, b) if j != i and re.match(r'character\s', lines[j]) and re.search(r'x\s+%d,\s*y\s+%d' % old, lines[j])]
    if old in STILES and not others:
        j = i + 1
        while not lines[j].startswith('army'): j += 1
        u0 = j + 1; u1 = u0
        while u1 < len(lines) and lines[u1].startswith('unit'): u1 += 1
        units = lines[u0:u1]
        nm = captain_name(a, b)
        if len(units) > 3 and nm:
            keep, leave = units[:3], units[3:]
            cr = CRC if lines[i].endswith(CRC) else ''
            block = ['character	%s, general, male, age 35, x %d, y %d%s' % (nm, old[0], old[1], cr), 'traits LoyaltyStarter 1 , ReligionStarter 1' + cr, 'army' + cr] + leave + [cr]
            lines[u0:u1] = keep
            lines[u0 + len(keep):u0 + len(keep)] = block
            LEFT.append((old, nm, len(leave)))
        else:
            LEFT.append((old, None, 0))
    lines[i] = re.sub(r'x\s+\d+,\s*y\s+\d+', 'x %d, y %d' % tuple(xy), lines[i])
def add_anc(i, a):
    assert a in anc, a
    j = i + 1
    while j < len(lines) and lines[j].startswith('traits'): j += 1
    if lines[j].startswith('ancillaries'):
        have = [x.strip() for x in lines[j][len('ancillaries'):].split(',') if x.strip()]
        if a in have: return
        if len(have) >= 8: plan.append(('SKIP_ANC_FULL', lines[i][:60], a)); return
        lines[j] = lines[j].rstrip(CRC) + ', ' + a + (CRC if lines[j].endswith(CRC) else '')
    else:
        lines.insert(j, 'ancillaries ' + a + (CRC if lines[i].endswith(CRC) else ''))
# lords first (line indices shift on insert, so resolve by name each time)
def find(f, n):
    cur = None
    for i, l in enumerate(lines):
        m = re.match(r'faction\s+([^\s,]+)', l)
        if m: cur = m.group(1)
        if cur == f and re.match(r'character\s+%s\s*,\s*named character' % re.escape(n), l): return i
    raise KeyError((f, n))
# ---- new characters for 1180 lords who had none ----
DN = open(L + '/descr_names.txt', encoding='latin-1', newline='').read(); dnl = chr(13) + chr(10) if chr(13) + chr(10) in DN else chr(10)
NT = open(L + '/text/english/names.txt', 'rb').read().decode('utf-16')
ntkeys = set(re.findall(r'\{([^}]+)\}', NT)); NT_ADD = []
def pool_add(f, sec, nm):
    global DN
    m = re.search(r'(?m)^faction:\s*' + re.escape(f) + r'\s*$', DN); assert m, f
    e = re.search(r'(?m)^faction:', DN[m.end():]); end = m.end() + (e.start() if e else len(DN) - m.end())
    body = DN[m.end():end]; sm = re.search(r'(?m)^\s*' + sec + r'\s*$', body); assert sm, (f, sec)
    if nm in {x.strip() for x in body.split(dnl)}: return
    q = m.end() + sm.end() + len(dnl); DN = DN[:q] + '\t\t' + nm + dnl + DN[q:]
    if nm not in ntkeys: ntkeys.add(nm); NT_ADD.append(nm)
def fbounds(f):
    a = next(i for i, l in enumerate(lines) if re.match(r'faction\s+%s\s*,' % re.escape(f), l))
    b = a + 1
    while b < len(lines) and not re.match(r'faction\s', lines[b]) and not lines[b].startswith(';;;;'): b += 1
    return a, b
def leader_units(a, b):
    for j in range(a, b):
        if re.match(r'character\s+[^,]+,\s*named character,.*\bleader\b', lines[j]):
            k = j + 1
            while not lines[k].startswith('army'): k += 1
            u = []; k += 1
            while k < len(lines) and lines[k].startswith('unit'): u.append(lines[k]); k += 1
            return u
    return []
def xyline(l):
    m = re.search(r'x\s+(\d+),\s*y\s+(\d+)', l); return (int(m.group(1)), int(m.group(2))) if m else None
for f, first, sur, age, seat, why, cleric in NN.NEW + NN.NOSEAT:
    if seat:
        cands = [(r, s) for r, s in d2s.get(seat, []) if r in cen[f]['regions']]
        assert cands, (f, first, sur, seat)
        r, s = cands[0]
    else:
        r, s = cen[f]['regions'][0], None
    xy = tile[r]; nm = first + ' ' + sur
    pool_add(f, 'characters', first); pool_add(f, 'surnames', sur)
    a, b = fbounds(f); cr = CRC if lines[a].endswith(CRC) else ''
    lu = leader_units(a, b); assert lu, f
    bg = re.sub(r'exp\s+\d+', 'exp 1', lu[0].rstrip(CRC)) + cr
    traits = ('traits PublicFaith 3 , GoodCommander 1 , LoyaltyStarter 1 , ReligionStarter 1' if cleric else
              'traits GoodCommander %d , LoyaltyStarter 1 , ReligionStarter 1' % (2 if age >= 30 else 1)) + cr
    head = 'character\t%s, named character, male, age %d, x %d, y %d%s' % (nm, age, xy[0], xy[1], cr)
    here = [j for j in range(a, b) if lines[j].startswith('character') and xyline(lines[j]) == tuple(xy)]
    capt = [j for j in here if re.match(r'character\s+[^,]+,\s*general\s*,', lines[j])] if seat else []
    if capt:
        j = capt[0]; lines[j] = head; k = j + 1
        while lines[k].startswith('traits') or lines[k].startswith('ancillaries'): del lines[k]
        lines.insert(k, traits); k += 1
        while not lines[k].startswith('army'): k += 1
        n_u = 0; u = k + 1
        while u < len(lines) and lines[u].startswith('unit'): n_u += 1; u += 1
        if n_u >= 20: del lines[u - 1]
        lines.insert(k + 1, bg); how = 'took the garrison'
    else:
        fill = [x for x in lu[1:2]]
        ins = next((j for j in range(a, b) if re.match(r'(character_record|relative)\s', lines[j])), b)
        while ins > a and lines[ins - 1].strip() == '': ins -= 1
        block = [cr, head, traits, 'army' + cr, bg] + [re.sub(r'exp\s+\d+', 'exp 0', x.rstrip(CRC)) + cr for x in fill]
        lines[ins:ins] = block; how = 'new retinue' + (' (shares tile)' if here else '')
    i = find(f, nm)
    if s: add_anc(i, 'dlva_title_' + s)
    plan.append(('NEW_LORD' if s else 'NEW_OFFICER', f, nm, seat or 'beside the capital', why, age, how))
anc |= {r['ancillary'] for r in csv.DictReader(open(NN.OFFICE_CSV, encoding='utf-8'))}
offrow = {(r['faction'], r['office']): r for r in csv.DictReader(open(NN.OFFICE_CSV, encoding='utf-8'))}
for (f, nm), office in NN.OFFICES.items():
    row = offrow[(f, office)]; i = find(f, nm)
    assert not re.search(r'(leader|heir)', lines[i]), nm
    add_anc(i, row['ancillary']); plan.append(('OFFICE', f, nm, row['shown_as'], row['ancillary']))
for f, n, _, why in LORDS:
    seat = SEAT[n]; cands = [(r, s) for r, s in d2s.get(seat, []) if r in cen[f]['regions']]
    assert cands, (f, n, seat)
    r, s = cands[0]; i = find(f, n); move(i, tile[r]); add_anc(i, 'dlva_title_' + s); plan.append(('LORD', f, n, seat, why))
for f, x in cen.items():
    if not x['regions']: continue
    cap = x['regions'][0]
    for c in x['chars']:
        if c['role'] not in ('leader', 'heir'): continue
        i = find(f, c['name'])
        if c['role'] == 'leader' and f in SKIP_CAPITAL:
            add_anc(i, 'dlva_ruler_' + f); plan.append(('RULER_STAYS', f, c['name'])); continue
        if cap in tile: move(i, tile[cap])
        add_anc(i, ('dlva_ruler_' if c['role'] == 'leader' else 'dlva_heir_') + f)
        plan.append((c['role'].upper(), f, c['name'], disp.get(sn.get(cap, ''), cap)))
O = WD + '/data'; os.makedirs(O + '/world/maps/campaign/imperial_campaign', exist_ok=True); os.makedirs(O + '/world/maps/base', exist_ok=True)
for fn in ('map_regions.tga', 'map_features.tga', 'map_ground_types.tga', 'map_heights.hgt', 'descr_regions.txt'):
    dst = O + '/world/maps/base/' + fn
    if not os.path.exists(dst): shutil.copy2(L + '/world/maps/base/' + fn, dst)
open(O + C, 'w', encoding='latin-1', newline='').write('\n'.join(lines))
open(O + '/descr_names.txt', 'w', encoding='latin-1', newline='').write(DN)
os.makedirs(O + '/text/english', exist_ok=True)
nl2 = chr(13) + chr(10); NT2 = NT.rstrip(nl2) + nl2 + ''.join('{%s}%s%s' % (k, k.replace('_', ' '), nl2) for k in NT_ADD)
open(O + '/text/english/names.txt', 'wb').write(bytes([255, 254]) + NT2.lstrip(chr(0xfeff)).encode('utf-16-le'))
print('names.txt keys added', NT_ADD)
json.dump(plan + [('LEFT_GARRISON',) + tuple(map(str, l)) for l in LEFT], open(WD + '/NOTABLES.json', 'w'), indent=0)
print('garrisons left behind', sum(1 for l in LEFT if l[1]), 'left empty', sum(1 for l in LEFT if not l[1]))
import collections as cc; print(cc.Counter(p[0] for p in plan))
