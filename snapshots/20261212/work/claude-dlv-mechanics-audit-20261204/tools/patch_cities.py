"""Batch 2: point trait and ancillary triggers at cities that exist on the DLVA map (Claude, 2026-12-04).
DLV triggers name settlements by internal name (SettlementName X). The region merge and renames left
81 of those names off the map, and 4 now belong to a different city (Oslo is Kokemaki in Finland,
Riga is Drohiczyn, Minsk is Turku, Tripoli is Tarabulus in Libya). Rebuilds from live:
  python patch_cities.py <live data dir> <out dir>
Uses lost_cities.json (tools/lost_cities.py) for the automatic merges and display-name matches,
then the hand-picked stand-ins below. Only `SettlementName X` tokens on uncommented lines change."""
import sys, os, re, json
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Hand-picked: the nearest city that stands for the same place in 1180.
MANUAL = {
    'Abydus': 'Gallipoli',            # Kallipolis, across the Hellespont
    'Al-Mansurya': 'Kairouan',        # al-Mansuriya (Sabra) beside Kairouan
    'Aqaba': 'Karak',                 # Ayla belonged to Oultrejordain
    'Arguin': 'Malachath',            # Chinguetti, Adrar
    'Atil': 'Oudae',                  # Achtuba, lower Volga
    'Azov': 'Tanais',                 # Azak
    'Belo-Ozero': 'Salium',           # Beloozero
    'Bisleda': 'Gepidae_Kome',        # Tvangste, Sambia (Prussians)
    'Bran': 'Alba_Iulia',             # Transylvania
    'Budapest': 'Buda', 'Pest': 'Buda',
    'Buraidah': 'Inapha',             # Hajr, al-Yamama (Najd)
    'Caribbean': 'Habana_settlement', # Camaguey, Cuba
    'Chersonesos': 'Kalos_Limen',     # Kalamita, western Crimea
    'Cholula': 'Tlalnepantlan_Altepetl_settlement',  # Cantona, Llanos de Puebla
    'Donegal': 'Cheruscium',          # Armagh, Tir Eoghain
    'Fortaleza': 'DLVA8_Serra_Ibiapaba_Centre',      # Tabajara, Ceara
    'Helsinki': 'Minsk',              # Turku (its internal name is Minsk)
    'Hohenstauffen': 'Stuttgart',     # Esslingen, Swabia
    'Igaliko': 'DLVA8_Eiriksfjord_District_Centre',  # Brattahlid (Gardar's fjord)
    'Kozelsk': 'Gerrhos',             # Chernigov principality
    'Lagzdine': 'Stadt_316_settlement',   # Tervete, Semigallia (Curonian neighbours)
    'Magas': 'Isondae',               # Samandar, Terek (Alania's plain)
    'Miccosukee': 'Bejucal_settlement',   # Apalachicola
    'Negeste': 'Stadt_269_settlement',    # Koknese, Latgale
    'Nicosia': 'Soloi',               # Kyrenia, northern Cyprus
    'Nuremburg': 'Durovigutum',       # Nuremberg
    'Peremyshl': 'Arsonium',          # Przemysl
    'Reggio_Calabria': 'Cosenza',
    'Siauliai': 'Kaunas',             # Samogitia
    'Sis': 'Anazarbus',               # Armenian Cilicia
    'Stockholm': 'Uppsala',           # founded 1252; Uppsala was the seat
    'Tallinn': 'Tartu',               # Tarbatu, Ugandi
    'Tenochtitlan': 'Matlat_Altepetl_settlement',    # Culhuacan, Valley of Mexico
    'Theodosia': 'Panticapaeum',      # Kerch (no Kaffa on the map)
    'Tlaxcala': 'Pipillola_settlement',   # Tlaxcallan
    'Tyrus': 'Sidon',
    'Tzernigov': 'Gerrhos',           # Chernigov
    'Viatka': 'DLVA8_EA_Eastern_Highland_Fringe_02_Centre',  # Khlynov
    'Visby': 'Kalmar',                # no Gotland; Kalmar faces it
    # names now on the map as a different city
    'Oslo': 'Bergen',                 # Norway's crown, seat and Hansa triggers (Bergen was the royal seat)
    'Riga': 'Stadt_269_settlement',   # Riga not founded until 1201; Koknese on the Daugava
    'Minsk': 'Acibi_Kome',            # the real Minsk
    'Tripoli': 'Tripolis',            # County of Tripoli, Levant (true cross shard)
    # wrong automatic display-name matches
    'Santiago': 'Corunna',            # Santiago de Compostela, not Cape Verde
    'Southampton': 'Winchester',      # not the Hudson Bay islands
}

def build_map(live):
    lost = json.load(open(os.path.join(HERE, 'lost_cities.json')))['lost']
    m = {k: v['auto'][1] for k, v in lost.items() if v['auto']}
    m.update(MANUAL)
    return m

def patch(text, m, live_setts):
    out, n = [], {}
    for line in text.split('\n'):
        code, sep, com = line.partition(';')
        def rep(mo):
            k = mo.group(2)
            if k in m:
                n[k] = n.get(k, 0) + 1
                return mo.group(1) + m[k]
            return mo.group(0)
        code = re.sub(r'((?:SettlementName|I_SettlementOwner)\s+)([\w-]+)(?=\s|$)', rep, code)
        out.append(code + sep + com)
    return '\n'.join(out), n

def main(live, outd):
    m = build_map(live)
    setts = {l.split('\t')[2] for l in open(os.path.join(HERE, 'live_settlements.tsv'), encoding='utf-8')}
    bad = {k: v for k, v in m.items() if v not in setts}
    if bad: sys.exit('targets not on live map: %s' % bad)
    tot = {}
    for f in ('export_descr_character_traits.txt', 'export_descr_ancillaries.txt'):
        t = open(os.path.join(live, f), 'rb').read().decode('latin-1')
        t2, n = patch(t, m, setts)
        for k, v in n.items(): tot[k] = tot.get(k, 0) + v
        os.makedirs(outd, exist_ok=True)
        open(os.path.join(outd, f), 'wb').write(t2.encode('latin-1'))
    print('remapped %d names, %d references' % (len(tot), sum(tot.values())))
    unused = sorted(set(m) - set(tot))
    if unused: print('map entries with no reference:', unused)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
