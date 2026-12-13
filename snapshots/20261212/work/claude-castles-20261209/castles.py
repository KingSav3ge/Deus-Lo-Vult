"""Convert historically fortified 1180 seats to castles on live descr_strat, with castle-valid starting buildings.
usage: castles.py STRAT_IN EDB STRAT_OUT REPORT.csv"""
import sys, re, csv
from edb_levels import parse
SIN, EDB, SOUT, REP = sys.argv[1:5]
# settlement -> (expected owner, why)
PICKS = {
 # Crusader states and military orders
 'Tartus': ('tripoli', 'Tortosa, Templar fortress (Templars held it from 1152)'),
 # British Isles marches
 'Chester': ('england', 'palatine earldom on the Welsh march'),
 'Carlisle': ('england', 'royal castle on the Scottish march'),
 'Lancaster': ('england', 'Norman castle, honour of Lancaster'),
 'Caen': ('england', "William's castle, ducal seat in lower Normandy"),
 'Edinburgh': ('scotland', 'castle rock, royal stronghold'),
 'Inverness': ('scotland', 'royal castle against Moray'),
 'Montgomery': ('wales', 'Welsh march fortress'),
 # France and the Low Countries
 'Clermont': ('france', 'Auvergne hill castles, royal campaigns 1160s-1210s'),
 'Le_Mans': ('brittany', 'Angevin-Breton march'),
 'Agde': ('toulouse', 'fortified see on the Languedoc coast'),
 # Empire and central Europe
 'Salzburg': ('holy_roman_empire', 'Hohensalzburg (1077)'),
 'Trent': ('holy_roman_empire', 'Alpine pass bishopric fortress'),
 'Nijmegen': ('holy_roman_empire', 'Valkhof imperial castle (Barbarossa, 1155)'),
 'Ostrava': ('bohemia', 'Silesian march'),
 'Konigsberg': ('poland', 'march against the Prussians'),
 'Trencin': ('hungary', 'Trencin castle on the northern march'),
 'Alba_Iulia': ('hungary', 'Transylvanian march'),
 'Kaunas': ('lithuania', 'Lithuanian hill fort (pilis) on the Nemunas'),
 # Scandinavia and Rus
 'Kalmar': ('sweden', 'Kalmar castle tower (1180s)'),
 'Hammershus': ('denmark', 'Bornholm stronghold'),
 'Kristiansand': ('norway', 'coastal stronghold'),
 'Pskov': ('novgorod', 'Pskov kremlin, western march'),
 # Iberia (Reconquista frontier)
 'Ciudad_Real': ('castile', 'Calatrava frontier, Order of Calatrava (1158)'),
 'Soria': ('castile', 'Extremadura march'),
 'Nemetobriga': ('leon', 'Leonese march against Portugal and the Almohads'),
 'Teruel': ('aragon', 'frontier town fortified 1171'),
 'Vitoria': ('navarre', 'fortified 1181 by Sancho VI'),
 'Evora': ('portugal', 'frontier seat of the knights of Evora (Avis)'),
 'Badajoz': ('almohads', 'alcazaba, western frontier'),
 'Jaen': ('almohads', 'alcazaba facing Castile'),
 # Italy
 'Cosenza': ('sicily', 'Norman castle in Calabria'),
 'Benevento': ('papal_states', 'papal rocca, frontier with Sicily'),
 # Byzantium, Balkans, Anatolia
 'Belgrade': ('byzantine_empire', 'Danube frontier fortress against Hungary'),
 'Eskisehir': ('byzantine_empire', 'Dorylaion, refortified by Manuel I in 1175'),
 'Silifke': ('byzantine_empire', 'Seleucia, Cilician frontier castle'),
 'Karaman': ('rum', 'Larende, Taurus mountain stronghold'),
 'Anazarbus': ('cilicia', 'Armenian Cilicia: a realm of castles (Anazarbus, Sis, Vahka)'),
 'Manzikert': ('ahlatshahs', 'border fortress'),
 # Caucasus and Iran
 'Telavi': ('georgia', 'Kakheti frontier'),
 'Yerevan': ('persians', 'Eldiguzid border fortress'),
 'Tikrit': ('abbasids', 'Tikrit fortress on the Tigris'),
 'Kirkuk': ('zengids_mosul', 'citadel'),
 # Ayyubids
 'Palmyra': ('ayyubids', 'desert fortress'),
 'Raithu': ('ayyubids', 'Sinai, Qal\'at al-Jundi and the Aqaba forts (1180s)'),
 # Flanders and the Rus frontiers
 'New_City13': ('flanders', 'Vermandois (Peronne), held by Philip of Flanders in 1180'),
 'Scythian_Camp': ('chernihiv', 'Kursk steppe frontier fort'),
 'Chaenides_Kome': ('ryazan', 'Murom, frontier against the Volga Bulgars'),
 'Gevini_Kome': ('vladimir', 'Moscow, Dolgoruky\'s wooden kremlin (1156)'),
 'Costobocum': ('halych', 'Dniester frontier fort'),
 'Stadt_269_settlement': ('polotsk', 'Kukenois, Daugava castle'),
 'Riga': ('volhynia', 'Brest-Drohiczyn march against Poland (region name is old)'),
 'Marvdasht': ('salghurids', 'Istakhr fortress'),
 # Mountain strongholds east
 'DLVA9_East_Ghor_Centre': ('ghurids', 'Firozkoh, Ghurid mountain capital'),
}
LEVELS = ['village', 'town', 'large_town', 'city', 'large_city', 'huge_city']
edb = parse(EDB)
def ok(tree, lv): return tree in edb and lv in edb[tree][0] and ('castle' in edb[tree][1][lv] or not edb[tree][1][lv])
def castle_core(lv): return ['motte_and_bailey', 'wooden_castle', 'castle', 'fortress', 'citadel', 'citadel'][LEVELS.index(lv)]
TEMPLE = {'temple_catholic': ('temple_catholic_castle', 'small_chapel', 'chapel'), 'temple_orthodox': ('temple_orthodox_castle', 'small_chapel_o', 'chapel_o'),
          'temple_oriental': ('temple_oriental_castle', 'small_chapel_o_or', 'chapel_o_or'), 'temple_muslim': ('temple_muslim_castle', 'c_small_masjid', 'c_masjid'),
          'temple_shia': ('temple_shia_castle', 'c_small_masjid_sh', 'c_masjid_sh'), 'temple_dievas': ('temple_dievas_castle', 'c_dievas_altar', 'c_dievas_altar'),
          'temple_giltine': ('temple_giltine_castle', 'c_giltine_altar', 'c_giltine_altar'), 'temple_perkunas': ('temple_perkunas_castle', 'c_perkunas_altar', 'c_perkunas_altar')}
BAR = {'town_watch': 'mustering_hall', 'town_guard': 'garrison_quarters', 'city_watch': 'drill_square', 'militia_drill_square': 'barracks', 'militia_barracks': 'armoury', 'army_barracks': 'armoury', 'royal_armoury': 'armoury'}
def convert(tree, lvname, setl):
    big = LEVELS.index(setl) >= 3
    if tree == 'core_building': return ('core_castle_building', castle_core(setl))
    if tree == 'barracks': return ('castle_barracks', BAR[lvname])
    if tree == 'hinterland_roads': return ('hinterland_castle_roads', 'c_paved_roads' if lvname != 'roads' and big else 'c_roads')
    if tree == 'smith': return ('castle_smith', 'c_' + lvname)
    if tree == 'port': return ('castle_port', 'c_shipwright' if lvname != 'port' and big else 'c_port')
    if tree == 'hinterland_mines': return ('hinterland_castle_mines', 'c_' + lvname)
    if tree == 'tower': return ('castle_tower', 'c_' + lvname)
    if tree == 'siege': return ('castle_siege', 'c_' + lvname)
    if tree == 'dlva_admin': return ('dlva_admin_castle', lvname + '_c')
    if tree in TEMPLE:
        t, small, big_ = TEMPLE[tree]; first = edb[tree][0][0]
        return (t, small if lvname == first else big_)
    if tree in ('joiner_shop', 'forging_shop'): return (tree + '_c', lvname + '_c')
    if ok(tree, lvname): return (tree, lvname)
    return None
st = open(SIN, encoding='latin-1', newline='').read()
NL = '\r\n' if '\r\n' in st else '\n'
# settlement name per region from the region list in descr_regions is not needed: match by region block's settlement via report csv
import os
names = {}
for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settlements.csv'), encoding='utf-8')):
    names[r['region']] = (r['settlement'], r['faction'])
rows = []; done = set()
fac = None; out = []; pos = 0
blk = re.compile(r'(?m)^faction\s+(\w+)|^settlement(?:[ \t]+castle)?[ \t]*\r?\n\{\r?\n(?:.*\r?\n)*?^\}', re.M)
for m in blk.finditer(st):
    if m.group(1): fac = m.group(1); continue
    b = m.group(0)
    lv = re.search(r'level\s+(\w+)', b).group(1); reg = re.search(r'region\s+(\w+)', b).group(1)
    name = names.get(reg, ('?', ''))[0]
    if name not in PICKS or b.startswith('settlement castle'): continue
    want, why = PICKS[name]
    assert fac == want, (name, fac, want)
    head, _, rest = b.partition('\tbuilding')
    blds = re.findall(r'building\s*\{\s*type\s+(\S+)\s+(\S+)\s*\}', b)
    new, dropped, seen = [], [], set()
    for t, l in blds:
        c = convert(t, l, lv)
        if c is None or not ok(*c): dropped.append(f'{t} {l}'); continue
        if c[0] in seen: continue
        seen.add(c[0]); new.append(c)
    if 'core_castle_building' not in seen: new.insert(0, ('core_castle_building', castle_core(lv)))
    if 'castle_barracks' not in seen: new.append(('castle_barracks', 'mustering_hall'))
    if 'equestrian' not in seen and LEVELS.index(lv) >= 1: new.append(('equestrian', 'stables'))
    body = ''.join(f'\tbuilding{NL}\t{{{NL}\t\ttype {t} {l}{NL}\t}}{NL}' for t, l in new)
    hb = head.replace('settlement', 'settlement castle', 1)
    nb = hb.rstrip('\t') + body + '}'
    out.append((m.start(), m.end(), nb)); done.add(name)
    rows.append([name, reg, fac, lv, why, '; '.join(f'{t} {l}' for t, l in new), '; '.join(dropped)])
for s, e, nb in sorted(out, reverse=True): st = st[:s] + nb + st[e:]
open(SOUT, 'w', encoding='latin-1', newline='').write(st)
missing = sorted(set(PICKS) - done)
w = csv.writer(open(REP, 'w', newline='', encoding='utf-8'))
w.writerow(['settlement', 'region', 'owner', 'level', 'why', 'castle_buildings', 'dropped_city_buildings']); w.writerows(rows)
print('converted', len(rows), 'missing', missing)
