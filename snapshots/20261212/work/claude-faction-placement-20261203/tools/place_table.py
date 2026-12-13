"""Join gazetteer assignments with the live audit -> gazetteer/placement-1180.csv + summary."""
import csv, collections
A = {}
for l in open('gazetteer/assign-1180.txt', encoding='utf-8'):
    if l.strip() and not l.startswith('#'):
        s, pol, tr, tg, rt = [x.strip() for x in l.rstrip('\n').split('|')]; A[s] = (pol, tr, tg, rt)
AM = {  # Americas named gazetteer centres
 'Culhuacan': ('Culhuacan', 'LORD', 'Culhuacan', 'Mexican_Rebels'), 'Tilantongo': ('Tilantongo and highland Mixtec kingdoms', 'NEW', 'Mixtec kingdoms', 'Mexican_Rebels'),
 'Tututepec': ('Tututepec (Yucu Dzaa)', 'NEW', 'Mixtec kingdoms', 'Mexican_Rebels'), 'Ixtlan Zapoteca': ('Zapotec centres', 'LORD', 'Zapotec centres', 'Mexican_Rebels'),
 'Tlaxcallan': ('Cholula and Puebla-Tlaxcala basin', 'LORD', 'Cholula', 'Mexican_Rebels'), 'Cantona': ('Cantona (abandoned before 1180)', 'EMPTY', '', 'Mexican_Rebels'),
 'Moundville': ('Moundville (developing centre)', 'LORD', 'Moundville', 'Native_Rebels'), 'Etowah': ('Etowah', 'LORD', 'Etowah', 'Native_Rebels'),
 'Snaketown': ('Ancestral Sonoran or Hohokam communities', 'COMM', 'Hohokam', 'Native_Rebels'), 'Cuarenta Casas': ('Casas Grandes communities', 'COMM', 'Casas Grandes', 'Native_Rebels'),
 'Cuitzeo': ('Palacio and the Zacapu basin', 'COMM', 'Zacapu basin', 'Mexican_Rebels'), 'Uruapan': ('Western Mexican communities', 'COMM', 'Purepecha sierra', 'Mexican_Rebels'),
 'Mani': ('Mayapan (emerging centre)', 'LORD', 'Mayapan', 'Mexican_Rebels'), 'Zaculeu': ('Guatemalan highland communities', 'COMM', 'Highland Maya', 'Mexican_Rebels'),
 'Cuscatlan': ('Cihuatan (survival held)', 'LORD', 'Cihuatan', 'Mexican_Rebels'), 'Yarumela': ('Naco valley communities', 'COMM', 'Naco valley', 'Mexican_Rebels'),
 'Guaynia': ('Tibes and Boriken communities', 'COMM', 'Tibes', 'Native_Rebels'), 'Samana': ('El Cabo, eastern Hispaniola', 'COMM', 'El Cabo', 'Native_Rebels'),
 'Pueblito': ('Teyuna and Tairona centres', 'COMM', 'Tairona', 'Native_Rebels'), 'Bacata': ('Early Muisca communities', 'OWN', 'cundiboyacense_communities', 'Native_Rebels'),
 'Narihuala': ('Tallan coast (Lambayeque neighbour)', 'COMM', 'Tallan', 'Native_Rebels'), 'Kuelap': ('Chachapoya communities', 'COMM', 'Chachapoya', 'Native_Rebels'),
 'Tomebamba': ('Canari societies', 'COMM', 'Canari', 'Native_Rebels'), 'Quito': ('Highland Ecuador societies', 'COMM', 'Quitu', 'Native_Rebels'),
 'Monte Alegre': ('Santarem and Porto core', 'LORD', 'Santarem', 'Native_Rebels'), 'Tapajo': ('Santarem and Porto core', 'LORD', 'Santarem', 'Native_Rebels'),
 'Brattahlid': ('Norse Greenland Eastern Settlement', 'LORD', 'Norse Greenland', 'Norse_Rebels'), 'Herjolfsnes': ('Norse Greenland Eastern Settlement', 'LORD', 'Norse Greenland', 'Norse_Rebels'),
 'Ivittuut': ('Norse Greenland (Middle/Western Settlement)', 'LORD', 'Norse Greenland', 'Norse_Rebels'),
 'Santa Cruz': ('Galapagos (uninhabited)', 'EMPTY', '', 'Native_Rebels'), 'Isabela': ('Galapagos (uninhabited)', 'EMPTY', '', 'Native_Rebels'), 'San Cristobal': ('Galapagos (uninhabited)', 'EMPTY', '', 'Native_Rebels'),
}
A.update({k: v for k, v in AM.items() if k not in A})
rows = list(csv.DictReader(open('settlements-live-named.csv', encoding='utf-8')))
trim = {l.split('|')[1]: l.split('|')[0] for l in open('trimmed.txt', encoding='utf-8').read().split('\n') if l}
out = []
for r in rows:
    if r['owner'] != 'slave': continue
    lo, la = float(r['lon']), float(r['lat'])
    if r['sname'] in A: pol, tr, tg, rt = A[r['sname']]
    else:  # default community pools by zone
        if lo < -30:
            meso = -118 < lo < -77 and 7 < la < 23 and not (lo > -84 and la > 20)
            pol, tr, tg, rt = ('Local American communities', 'COMM', 'Mesoamerican communities' if meso else 'Native communities', 'Mexican_Rebels' if meso else 'Native_Rebels')
        elif la > 58 or lo > 60: pol, tr, tg, rt = ('Arctic, Finnic and Siberian communities', 'COMM', 'Northern communities', 'Native_Rebels')
        elif la < 18: pol, tr, tg, rt = ('African local communities', 'COMM', 'African communities', 'Saharan_Rebels')
        else: pol, tr, tg, rt = ('UNASSIGNED', 'CHECK', '', r['rebels'])
    if r['sname'] in trim and tr != 'TRIM': tr, tg = 'TRIM', trim[r['sname']]
    out.append(dict(settlement=r['sname'], region=r['rname'], lon=r['lon'], lat=r['lat'], polity=pol, treatment=tr, target=tg,
                    rebel_type_now=r['rebels'], rebel_type_new=rt, region_id=r['region']))
w = csv.DictWriter(open('gazetteer/placement-1180.csv', 'w', newline='', encoding='utf-8'), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
c = collections.Counter(o['treatment'] for o in out); print(len(out), dict(c))
print('rebel type changes:', sum(o['rebel_type_now'] != o['rebel_type_new'] for o in out))
for t in ('OWN', 'NEW', 'CHECK', 'EMPTY'):
    g = collections.defaultdict(list)
    for o in out:
        if o['treatment'] == t: g[o['target']].append(o['settlement'])
    print('\n' + t); [print(' ', k, len(v), ', '.join(v)) for k, v in sorted(g.items(), key=lambda kv: -len(kv[1]))]
lords = collections.Counter(o['target'] for o in out if o['treatment'] == 'LORD'); print('\nLORD', len(lords), 'named lordships:', ', '.join(lords))
