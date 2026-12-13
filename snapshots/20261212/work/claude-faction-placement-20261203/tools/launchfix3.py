"""Fixes from the 12-09 5-turn test log.
1) Komnenos tree: dead records all 'age 90' -> 'Children of Aleksios Komnenos: Isaakios (90) is supposed to be
   younger than Ioannis (90)' (world.cpp 1837), cutting Andronikos off. Ages now follow birth years (age = 1180 - birth,
   capped at campaign_db max_age 120).
2) 20 American community/chiefdom factions shared a copied Nahuatl name pool (every leader 'Acacitli', surnames
   'of Tenochtitlan'). Each gets attested personal names from its own language family (colonial-era records),
   surnames 'of <own settlement>', and its strat characters renamed. Tairona and Marajoara have no recorded
   personal names, so they use the community-council style already used by the Codex communities (<Seat>_Elder).
usage: launchfix3.py LIVE_DATA OUT_DATA"""
import re, sys, os
L, O = sys.argv[1:3]
C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
t = open(L + C, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
lines = t.split(nl); log = []

# ---- 1) Komnenos ages
AGES = {'Aleksios Komnenos, male, age 90, dead 62': 120,    # Alexios I, b. 1057 (cap 120)
        'Eirini Doukas, female, age 90, dead 47': 114,      # Irene Doukaina, b. 1066
        'Ioannis Komnenos, male, age 90, dead 37': 93,      # John II, b. 1087
        'Eirini, female, age 90, dead 46': 92,              # Piroska-Irene, b. 1088
        'Isaakios Komnenos, male, age 90, dead 28': 87,     # Isaac the sebastokrator, b. 1093
        'Eirini Bagrationi, female, age 90, dead 30': 80}   # Kata of Georgia, b. c.1100
a = next(i for i, l in enumerate(lines) if re.match(r'faction\s+byzantine_empire,', l))
b = next(i for i in range(a + 1, len(lines)) if lines[i].startswith('faction'))
for i in range(a, b):
    for k, v in AGES.items():
        if lines[i].startswith('character_record\t' + k):
            lines[i] = lines[i].replace('age 90', 'age %d' % v, 1); log.append('age %s -> %d' % (k.split(',')[0], v))
assert sum(1 for x in log if x.startswith('age ')) == 6, log

# ---- 2) American name pools
N = {
 'iroquoian_communities': 'Donnacona Domagaya Taignoagny Agona Atironta Ochasteguin Aenon Garakontie Kiotseaeton Tsondatsaa Ahatsistari Totiri',
 'mikmaq_communities': 'Membertou Messamouet Panounias Actaudin Ouagimou Chkoudun',
 'abenaki_communities': 'Bashaba Asticou Olmechin Madockawando Assacumbuit Nescambiouit Kancamagus Mogg',
 'ancestral_innu_communities': 'Anadabijou Batiscan Erouachy Begourat Capitanal Negabamat Pigarouich',
 'ottawa_valley_communities': 'Tessouat Iroquet Nibachis Pieskaret',
 'ancestral_anishinaabe_communities': 'Biauswah Mamongazida Wabojeeg Minweweh Keeshkemun Bugonaygeshig Noka Ozaawindib',
 'cree_communities': 'Maskepetoon Mistahimaskwa Pitikwahanapiwiyin Kapeyakwaskonam Wikaskokiseyin Minahikosis Kamiyistowesit',
 'caddo_communities': 'Tinhiouen Dehahuit Iesh Bintah Tarshar',
 'ancestral_wichita_communities': 'Quiscat Isadowa',
 'ancestral_pawnee_communities': 'Petalesharo Sharitarish Lachelesharo Tarecawawaho Pitaresaru',
 'ancestral_pueblo_communities': 'Popay Catiti Tupatu Jaca Malacate',
 'taino_chiefdoms': 'Guarionex Caonabo Hatuey Guacanagari Mayobanex Behechio Cotubanama Agueybana Guarocuya Urayoan Hayuya Guaybana',
 'timucua_communities': 'Saturiwa Athore Outina Emoloa Molona Onatheaqua Hostaqua',
 'cahokia': 'Pawhuska Gramon Washingasabba Ongpatonga Heckaton Sarasin',
 'upper_mississippi_communities': 'Mahaska Notchininga Hoowaneka Nawkaw Waukon',
 'northern_plains_communities': 'Sheheke Matotope Kakoakis Kagohhami Addihhiddisch',
 'cundiboyacense_communities': 'Saguamanchica Nemequene Tisquesusa Sagipa Michua Quemuenchatocha Aquiminzaque Hunzahua Goranchacha Tundama Sugamuxi',
 'sinu_san_jorge_chiefdoms': 'Finzenu Panzenu',
 'sierra_nevada_communities': None, 'marajoara_chiefdoms': None}
# settlement display names
bb = open(L + '/text/english/imperial_campaign_regions_and_settlement_names.txt', 'rb').read()
disp = dict(re.findall(r'\{([^}]+)\}([^\r\n]*)', bb[2:].decode('utf-16-le') if bb[:2] == b'\xff\xfe' else bb.decode('latin-1')))
R = [x.split(';')[0].strip() for x in open(L + '/world/maps/base/descr_regions.txt', encoding='latin-1').read().replace('\r', '').split('\n')]
R = [x for x in R if x]
city = {R[i]: R[i + 1] for i in range(len(R) - 2) if re.match(r'^\S+$', R[i]) and re.match(r'^\S+$', R[i + 1]) and re.match(r'^[a-z_]+$', R[i + 2]) and not R[i][0].isdigit()}
newkeys = {}
def key(display):       # names.txt key for a pool entry: spaces -> underscores
    return display.replace(' ', '_')
pools = {}
fac = None; own = {}
for l in lines:
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: fac = m.group(1)
    m = re.match(r'\s*region\s+(\S+)', l)
    if m and fac in N: own.setdefault(fac, []).append(disp[city[m.group(1)]].strip())
for f, s in N.items():
    seats = own[f]
    if s is None:
        seat = re.sub(r'[^A-Za-z]', '', seats[0])
        names = ['%s_Elder' % seat, '%s_Deputy' % seat]
        for n, word in zip(names, ('Elder', 'Deputy')): newkeys[n] = '%s of %s' % (word, seats[0])
    else:
        names = s.split()
        for n in names: newkeys[n] = n
    surn = ['of ' + x for x in seats]
    for x in surn: newkeys[key(x)] = x
    pools[f] = (names, surn)
# rename strat characters in these factions (leader first name, then distinct names for agents; captains may repeat)
fac = None; used = {}
for i, l in enumerate(lines):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: fac = m.group(1); used = {}; k = 0; continue
    if fac not in pools: continue
    m = re.match(r'character\t([^,]+), (named character|general|priest|merchant|spy|diplomat|assassin|princess|admiral|heretic|witch|inquisitor)', l)
    if m:
        names = pools[fac][0]
        if m.group(2) == 'named character' and ' leader' in l: new = names[0]
        elif m.group(2) == 'general': new = names[1 + (k % (len(names) - 1))] if len(names) > 1 else names[0]; k += 1
        else:
            free = [n for n in names if n not in used]
            new = free[0] if free else names[-1]
        if m.group(2) != 'general': used[new] = 1
        lines[i] = l.replace('character\t%s,' % m.group(1), 'character\t%s,' % new, 1)
        log.append('%s %s %s -> %s' % (fac, m.group(2), m.group(1), new))
os.makedirs(os.path.dirname(O + C), exist_ok=True)
open(O + C, 'w', encoding='latin-1', newline='').write(nl.join(lines))

# descr_names: replace characters + surnames sections of these factions (women kept)
dn = open(L + '/descr_names.txt', encoding='latin-1', newline='').read(); dnl = '\r\n' if '\r\n' in dn else '\n'
for f, (names, surn) in pools.items():
    s = dn.index('faction: %s' % f); e = dn.find('faction:', s + 10); e = len(dn) if e < 0 else e
    blk = dn[s:e]
    ci = re.search(r'(?m)^[ \t]*characters[ \t]*$', blk); si = re.search(r'(?m)^[ \t]*surnames[ \t]*$', blk); wi = re.search(r'(?m)^[ \t]*women[ \t]*$', blk)
    assert ci and si and wi and ci.start() < si.start() < wi.start(), f
    newblk = (blk[:ci.end()] + dnl + ''.join('\t\t%s%s' % (n, dnl) for n in names) + dnl + '\tsurnames' + dnl
              + ''.join('\t\t%s%s' % (x, dnl) for x in surn) + dnl + blk[wi.start():])
    dn = dn[:s] + newblk + dn[e:]
open(O + '/descr_names.txt', 'w', encoding='latin-1', newline='').write(dn)
# names.txt keys
nb = open(L + '/text/english/names.txt', 'rb').read(); assert nb[:2] == b'\xff\xfe'
nt = nb[2:].decode('utf-16-le'); have = set(re.findall(r'\{([^}]+)\}', nt))
add = [(k, v) for k, v in newkeys.items() if k not in have]
nt = nt.rstrip('\r\n') + '\r\n' + ''.join('{%s}%s\r\n' % kv for kv in add)
os.makedirs(O + '/text/english', exist_ok=True)
open(O + '/text/english/names.txt', 'wb').write(b'\xff\xfe' + nt.encode('utf-16-le'))
print('\n'.join(log)); print('names.txt keys added', len(add))
