"""Regional cultures for 1180: every settled region gets one regional culture (rc_*), folded from EU5's 1337 cultures
with 1180 corrections, gaps filled from the nearest tagged region (centroids from map_regions.tga).
usage: py -3.13 regional_cultures.py OUT.csv
Writes OUT.csv (region, settlement, owner, rc, source) and prints counts per regional culture."""
import csv, re, sys, os, collections
import numpy as np
from PIL import Image
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
REF = r'C:\Users\ian_c\Documents\DLVA\work\eu5-reference'
OUT = sys.argv[1]

RC = {  # key: display name
    'english': 'English', 'celtic': 'Gaelic and Brythonic', 'norse': 'Norse', 'sami': 'Sami', 'finnic': 'Finnic',
    'baltic': 'Baltic', 'high_german': 'High German', 'low_german': 'Low German and Dutch', 'french': 'French',
    'occitan': 'Occitan', 'castilian': 'Castilian', 'leonese': 'Leonese', 'galician_portuguese': 'Galician-Portuguese',
    'catalan': 'Catalan', 'aragonese': 'Aragonese and Navarrese', 'basque': 'Basque', 'andalusi': 'Andalusi',
    'north_italian': 'Northern Italian', 'south_italian': 'Southern Italian and Island', 'west_slavic': 'West Slavic',
    'czech': 'Czech and Moravian', 'south_slavic': 'South Slavic', 'bulgarian': 'Bulgarian', 'rus_north': 'Northern Rus',
    'rus_south': 'Southern Rus', 'magyar': 'Magyar', 'vlach': 'Vlach', 'greek': 'Greek',
    'armenian': 'Armenian', 'georgian': 'Georgian', 'north_caucasian': 'North Caucasian', 'levantine': 'Levantine Arab',
    'syriac': 'Syriac', 'iraqi': 'Iraqi Arab', 'egyptian': 'Egyptian', 'bedouin': 'Bedouin Arab', 'south_arabian': 'South Arabian',
    'maghrebi_arab': 'Ifriqiyan Arab', 'persian': 'Persian', 'kurdish': 'Kurdish', 'khwarazmian': 'Khwarazmian',
    'turkmen': 'Turkmen', 'kipchak': 'Kipchak', 'volga_bulgar': 'Volga Bulgar', 'volga_finnic': 'Volga Finnic',
    'ugric': 'Ugric', 'samoyed': 'Samoyedic and Siberian', 'amazigh': 'Amazigh', 'tuareg': 'Saharan Amazigh',
    'nubian': 'Nubian', 'habesha': 'Habesha', 'cushitic': 'Cushitic', 'nilo_saharan': 'Nilo-Saharan', 'mande': 'Mande and Songhai',
    'hausa_kanuri': 'Hausa and Kanuri', 'voltaic': 'Volta and Guinea Coast', 'yoruba_edo': 'Yoruba and Edo', 'atlantic': 'Atlantic West African',
    'nilotic': 'Nilotic', 'central_african': 'Central African', 'bantu': 'Central Bantu', 'swahili': 'East African Bantu',
    'nahua': 'Nahua', 'maya': 'Maya', 'oaxacan': 'Oaxacan and Tarascan', 'southwest': 'Southwestern', 'mississippian': 'Mississippian',
    'eastern_woodlands': 'Eastern Woodlands', 'plains': 'Plains', 'subarctic': 'Subarctic', 'pacific_nw': 'Pacific Northwest',
    'arctic': 'Arctic', 'caribbean': 'Caribbean', 'chibchan': 'Chibchan', 'andean': 'Andean', 'amazonian': 'Amazonian',
    'polynesian': 'Polynesian',
}
BY_NAME = {  # EU5 culture display name -> rc (beats the group rule)
    **{n: 'occitan' for n in ('Languedocien', 'Provençal', 'Limousin', 'Auvergnat', 'Arpitan', 'Gascon')},
    **{n: 'low_german' for n in ('Saxon', 'Lower Saxon', 'Westphalian', 'Holsatian', 'Angrian', 'Markish', 'Western Pomeranian', 'Low Franconian', 'Frisian')},
    **{n: 'south_italian' for n in ('Sicilian', 'Neapolitan', 'Maltese', 'Sardinian', 'Corsican')},
    'Castilian': 'castilian', 'Asturleonese': 'leonese', 'Galician': 'galician_portuguese', 'Portuguese': 'galician_portuguese',
    'Catalan': 'catalan', 'Aragonese': 'aragonese', 'Andalusi': 'andalusi', 'Basque': 'basque',
    'Scots': 'english', 'Northumbrian': 'english', 'Albanian': 'greek', 'Nubian': 'nubian', 'Sámi': 'sami', 'Mari': 'volga_finnic',
    'Levantine': 'levantine', 'Alawite': 'levantine', 'Syriac': 'syriac', 'Iraqi': 'iraqi', 'Lower Egyptian': 'egyptian',
    'Upper Egyptian': 'egyptian', 'Libyan': 'maghrebi_arab', 'Tunisian': 'maghrebi_arab', 'Bedouin': 'bedouin',
    **{n: 'south_arabian' for n in ('Yemeni', 'Hadhrami', 'Dhofari', 'Soqotri', 'Omani')},
    **{n: 'bedouin' for n in ('Najdi', 'Hijazi', 'Bahrani', 'Khaliji')},
    'Kurdish': 'kurdish', 'Lur': 'kurdish',
    **{n: 'turkmen' for n in ('Turkish', 'Turkmen', 'Turkoman', 'Yerle Qalıq')},
    'Khorezmian': 'khwarazmian', 'Uzbek': 'kipchak', 'Bashkir': 'kipchak', 'Bolghar': 'volga_bulgar', 'Kazani': 'volga_bulgar', 'Mishar': 'volga_bulgar',
    'Bulgarian': 'bulgarian', 'Polabian': 'west_slavic',
    'Armenian': 'armenian', 'Georgian': 'georgian', 'Abkhazian': 'georgian', 'Circassian': 'north_caucasian', 'Lezgin': 'north_caucasian',
    **{n: 'rus_north' for n in ('Novgorodian', 'Pomor', 'Polatskian', 'Smolenskian', 'Muscovite', 'Ryazanian')},
    **{n: 'tuareg' for n in ('Tuareg', 'Messufa', 'Godala', 'Lamtuna')},
    'Agaw': 'habesha',
    **{n: 'hausa_kanuri' for n in ('Hausa', 'Kanembu', 'Bilala', 'Baguirmi')},
    **{n: 'voltaic' for n in ('Mossi', 'Dagbani', 'Mamprusi')},
    **{n: 'central_african' for n in ('Adamawa', 'Gbaya', 'Banda', 'Ngbandi', 'Mà\'dí', 'Zande')},
    **{n: 'swahili' for n in ('Swahili', 'Matuumbi', 'Nyamwezi', 'Rukwa', 'Bena', 'Baganda', 'Rwanda', 'Rutara')},
    'Diné': 'southwest', 'Tlingit': 'pacific_nw', 'Marajo': 'amazonian', 'Wapishana': 'amazonian', 'Wayuu': 'chibchan',
    'Waimiri Atroari': 'amazonian',
}
BY_GROUP = {
    'British': 'english', 'Celtic': 'celtic', 'Scottish': 'english', 'Scandinavian': 'norse', 'Finnic': 'finnic',
    'Lithuanian': 'baltic', 'Baltic': 'baltic', 'German': 'high_german', 'Netherlandish': 'low_german', 'French': 'french',
    'Pyrenean': 'occitan', 'Iberian': 'castilian', 'Italian': 'north_italian', 'Polish': 'west_slavic', 'Bohemian': 'czech',
    'Carpathian': 'czech', 'Slavic': 'south_slavic', 'East Slavic': 'rus_south', 'Magyar': 'magyar', 'Romanian': 'vlach',
    'Roman': 'greek', 'Caucasian': 'armenian', 'Arabic': 'levantine', 'Arabian': 'bedouin', 'Iranian': 'persian',
    'Turkic': 'turkmen', 'Tatar': 'kipchak', 'Mordvinic': 'volga_finnic', 'Permic': 'volga_finnic', 'Ob-Ugric': 'ugric',
    'Samoyedic': 'samoyed', 'Amazigh': 'amazigh', 'Nilo-Saharan': 'nilo_saharan', 'Cushitic': 'cushitic', 'Ethiopian': 'habesha',
    'Nilotic': 'nilotic', 'West African': 'mande', 'Kwa': 'voltaic', 'Kru': 'voltaic', 'Atlantic': 'atlantic',
    'Volta-Niger': 'yoruba_edo', 'Central African': 'central_african', 'Bantu': 'bantu',
    'Nahua': 'nahua', 'Maya': 'maya', 'Eastern Otomanguean': 'oaxacan', 'Otopamean': 'oaxacan', 'Purepecha': 'oaxacan',
    'Totozoquean': 'oaxacan', 'Misumalpan': 'chibchan',
    **{g: 'southwest' for g in ('Yutonahua', 'Pueblo', 'Coahuilteco', 'Hokan', 'Chumashan', 'Takic', 'Nuuchi Nuwu', 'Shoshoni')},
    **{g: 'mississippian' for g in ('Muskogee', 'Chickasaw Choctaw', 'Natchez', 'Cherokee', 'Timucua', 'Atakapa', 'Tutelo',
                                    'Chitimacha', 'Caddoan', 'Dhegiha', 'Chiwere')},
    **{g: 'eastern_woodlands' for g in ('Iroquoian', 'Haudenosaunee', 'Wendat', 'Skarureh', 'Abenakian', 'Massachusett',
                                        'Lenape', 'Powhatan', 'Shawnee', 'Anishinabe')},
    **{g: 'plains' for g in ('Dakota', 'Siksika', 'Tsehesenestsestotse', 'Apsaalooke Hiraaca', 'Ktunaxa')},
    'Cree': 'subarctic', 'Nadene': 'subarctic',
    **{g: 'pacific_nw' for g in ('Salishan', 'Wakashan', 'Tsimshian', 'Penutian')},
    'Inuit': 'arctic', 'Yupik': 'arctic', 'Ta Arawakan': 'caribbean', 'Caribe': 'caribbean', 'Warao': 'caribbean',
    **{g: 'chibchan' for g in ('Chibchan', 'Malibu', 'Sinu', 'Tayrona', 'Pijao', 'Cuicas', 'Barbakoan')},
    **{g: 'andean' for g in ('Quechuan', 'Quingnam', 'Chicham')},
    **{g: 'amazonian' for g in ('Tupi', 'Macro Je', 'Pano', 'Guahibo', 'Tucanoan', 'Bora Huitoto', 'Txapakura', 'Mura',
                                'Napuruna', 'Pume')},
}
IBER = ('castilian', 'catalan', 'aragonese', 'leonese', 'galician_portuguese')
OWNER = {'almohads': (IBER, 'andalusi'), 'berbers': (IBER, 'andalusi'), 'norse_greenland': (None, 'norse')}   # owner -> (only when rc is X or any, set to Y)
POLY = {'Wailua', 'Hana', 'Hilo', 'Atuona', 'Kiritimati'}

cult = {r['culture']: r for r in csv.DictReader(open(os.path.join(REF, 'eu5_cultures.csv'), encoding='utf-8'))}
regs = [r for r in csv.DictReader(open(os.path.join(REF, 'dlva_regions_vs_eu5.csv'), encoding='utf-8')) if r['settled'] == 'yes']
rows = {}
for r in regs:
    c = cult.get(r['culture_1337'], {}); name = c.get('name', ''); grp = c.get('culture_group_names', '').split(';')[0].strip()
    rc = BY_NAME.get(name) or BY_GROUP.get(grp); src = 'eu5:' + (name or '-')
    if r['settlement_name'] in POLY: rc, src = 'polynesian', 'name'
    rows[r['region']] = [r['region'], r['settlement_name'], r['owner'], rc, src]
# live regions (descr_regions is the authority: the map changes), centroids for gap filling
txt = open(os.path.join(LIVE, 'world/maps/base/descr_regions.txt'), encoding='utf-8', errors='replace').read().splitlines()
col, live = {}, {}
i = 0
while i < len(txt):
    l = txt[i].strip()
    if l and not l.startswith(';') and not txt[i].startswith((' ', chr(9))):
        body = [x.strip() for x in txt[i + 1:i + 9]]
        k = 1 if body and body[0].startswith('legion') else 0
        for j in range(i + 1, i + 9):
            m = re.match(r'^\s*(\d+)\s+(\d+)\s+(\d+)\s*$', txt[j])
            if m:
                col[tuple(map(int, m.groups()))] = l; live[l] = (body[k], body[k + 1]); break
    i += 1
for reg in list(rows):
    if reg not in live: del rows[reg]
for reg, (sett, owner) in live.items():
    if reg not in rows:
        rows[reg] = [reg, sett, owner, None, 'new region']
    else:
        o = OWNER.get(rows[reg][2])
        if o and (o[0] is None or rows[reg][3] in o[0]): rows[reg][3], rows[reg][4] = o[1], 'owner 1180'
img = np.array(Image.open(os.path.join(LIVE, 'world/maps/base/map_regions.tga')).convert('RGB'))
key = (img[:, :, 0].astype(np.int64) << 16) | (img[:, :, 1].astype(np.int64) << 8) | img[:, :, 2]
cen = {}
for rgb, reg in col.items():
    k = (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]
    ys, xs = np.nonzero(key == k)
    if len(xs): cen[reg] = (xs.mean(), ys.mean())
known = [(reg, cen[reg]) for reg, r in rows.items() if r[3] and reg in cen]
for reg, r in rows.items():
    if r[3] or reg not in cen: continue
    x, y = cen[reg]
    best = min(known, key=lambda k: (k[1][0] - x) ** 2 + (k[1][1] - y) ** 2)
    r[3], r[4] = rows[best[0]][3], 'nearest:' + rows[best[0]][1]
FIX = {'Badajoz': 'andalusi', 'Gurganj': 'khwarazmian', 'Kath': 'khwarazmian', 'Malatya': 'syriac', 'Philomelion': 'greek', 'Tokat': 'greek', 'Isker': 'kipchak', 'Uy': 'kipchak', 'Jurjan': 'persian', 'Merv': 'persian', 'Caernarvon': 'celtic', 'Lancaster': 'english', 'Mahon': 'andalusi', 'Palma': 'andalusi', 'Aberffraw': 'celtic', 'Trebizond': 'greek', 'Qikiqtarjuaq': 'arctic', 'Independence West': 'arctic', 'Matochkin': 'samoyed', 'Hanover': 'low_german', 'Timisoara': 'magyar', 'Copper Inuit': 'arctic'}
for r in rows.values():
    if r[1] in FIX: r[3], r[4] = FIX[r[1]], 'fix 1180'
miss = [r for r in rows.values() if not r[3]]
for r in miss: r[4] = 'not on map (orphan entry)'
with open(OUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['region', 'settlement', 'owner', 'rc', 'source']); w.writerows(rows.values())
cnt = collections.Counter(r[3] for r in rows.values())
print(len(rows), 'regions;', len(cnt), 'regional cultures used of', len(RC), '; missing', len(miss), [m[1] for m in miss][:10])
unused = [k for k in RC if k not in cnt]; print('unused:', unused)
bad = [k for k in cnt if k and k not in RC]; print('unknown keys:', bad)
print(' '.join('%s %d' % kv for kv in cnt.most_common()))
