"""Roster parity phase 3 (12-07): existing-unit grants for the African / east African / weak factions, and one signature
unit for each of the 69 factions that shared an identical roster. merge(DS) folds this into design.py's tables.
Signature tuples: faction -> (local name, donor EDU type from the faction's roster, tweak). Tweaks as in design.py."""

GRANTS3 = {
    # Sahel: camel lancers and Tuareg foot (shock cavalry was missing)
    'Tuareg Camel Spearmens': ['djenne', 'gao', 'ghana', 'kano', 'manden', 'soso', 'daju'],
    'Dismounted Tuareg': ['djenne', 'gao', 'ghana', 'kano', 'manden', 'soso', 'daju'],
    # Christian Nubia and Ethiopia: armoured guard horse and foot, horse archers
    'Christian Guard': ['makuria', 'zagwe'],
    'Dismounted Christian Guard': ['makuria', 'zagwe'],
    'Mamluk Archers': ['makuria', 'zagwe'],
    'Ironsmith Warriors': ['daju', 'damot'],
    'Desert Cavalry': ['damot', 'shewa'],
    'Mubarizun': ['shewa', 'kilwa'],
    # Swahili coast
    'Muslim Swordsmen': ['kilwa'],
    'Dismounted Arab Cavalry': ['kilwa'],
    'Arab Cavalry': ['kilwa'],
    # Igbo-Ukwu is West African forest, not Great Lakes: give it the forest set
    'Forest Shield Warriors': ['igbo_ukwu_communities'], 'Forest Archers': ['igbo_ukwu_communities'],
    'Forest Javelinmen': ['igbo_ukwu_communities'], 'Iron Spear Guard': ['igbo_ukwu_communities'],
    'Forest Swordsmen': ['igbo_ukwu_communities'],
    # Cumans: real foot and better horse archers (melee best was 11, peasants)
    'Mongol Infantry': ['cumans'], 'Dismounted Light Lancers': ['cumans'], 'Mongol Horse Archers': ['cumans'],
}

SIG3 = {
    # Persian / Iranian dynasties (13, one shared roster)
    'ahmadilis': ('Maragha Ghulams', 'Ghulams', 'shock'),
    'bavandids': ('Tabari Daylamites', 'Tabardariyya', 'wall'),
    'derbent': ('Derbent Gate Guard', 'Saracen Militia', 'wall'),
    'ghurids': ('Karwah Shield Foot', 'Saracen Militia', 'elite'),
    'kerman_seljuks': ('Kermani Ghulams', 'Dismounted Ghulams', 'elite'),
    'khuzestan': ('Khuzi Lancers', 'Hasham', 'raider'),
    'khwarezm': ('Qangli Horse Archers', 'Sipahis', 'missile'),
    'nishapur': ('Nishapuri Heavy Horse', 'Hasham', 'elite'),
    'persians': ('Eldiguzid Mamluks', 'Hasham', 'shock'),
    'salghurids': ('Shirazi Archers', 'Turkish Archers', 'missile'),
    'shirvan': ('Shirvanshah Guard', 'Tabardariyya', 'elite'),
    'sultan_shah': ("Sultan Shah's Turkmen", 'Turkomans', 'raider'),
    'yazd': ('Yazdi Desert Guard', 'Dismounted Hasham', 'wall'),
    # Caucasus
    'alania': ('Alan Lancers', 'Tadzreuli', 'shock'),
    'georgia': ('Kipchak Royal Guard', 'Kypchaks', 'elite'),
    # colonies
    'brazil': ('Bandeirantes', 'Musketeers', 'raider'),
    'brazil_colony': ('Captaincy Militia', 'Town Militia', 'levy'),
    'central_america': ('Guatemalan Lancers', 'Conquistadores', 'shock'),
    'gran_colombia': ('Llaneros', 'Mounted Crossbowmen', 'raider'),
    'mexico': ('Mexican Tercio', 'Pike Militia', 'wall'),
    'new_granada': ('Granadine Arquebusiers', 'Arquebusiers', 'missile'),
    'new_spain': ('Viceroyal Guard', 'Chivalric Knights', 'elite'),
    'peru': ('Peruvian Musketeers', 'Musketeers', 'missile'),
    'west_indies_colony': ('Island Buccaneers', 'Hand Gunners', 'raider'),
    'north_america_colony': ('Colonial Rangers', 'Dismounted Longbowmen', 'raider'),
    'usa': ('Continental Line', 'Musketeers', 'wall'),
    # France / Low Countries / Italy
    'burgundy': ('Burgundian Ordonnance', 'Gendarmes', 'elite'),
    'champagne': ('Champagne Fair Guard', 'Crossbowmen', 'missile'),
    'flanders': ('Goedendag Militia', 'Flemish Pikemen', 'wall'),
    'hainaut': ('Hainaut Knights', 'Mailed Knights', 'shock'),
    'montferrat': ('Aleramici Lancers', 'Chivalric Knights', 'shock'),
    'savoy': ('Savoyard Pikemen', 'Italian Spear Militia', 'wall'),
    # Ireland
    'cenel_neogain': ('Gallowglass of Tir Eogain', 'Irish Hammermen', 'elite'),
    'desmond': ('Desmond Kerns', 'Irish Kerns', 'raider'),
    'thomond': ('Dal gCais Axemen', 'Irish Hammermen', 'shock'),
    # Rus
    'chernihiv': ('Chernigov Druzhina', 'Druzhina', 'shock'),
    'halych': ('Galician Boyars', 'Boyar Sons', 'elite'),
    'pereyaslavl': ('Steppe Frontier Riders', 'Kazaks', 'raider'),
    'polotsk': ('Polotsk Axemen', 'Berdiche Axemen', 'elite'),
    'ryazan': ('Ryazan Bowmen', 'Dismounted Dvor', 'missile'),
    'smolensk': ('Smolensk Town Spearmen', 'EE Spearmen', 'wall'),
    'turov_pinsk': ('Turov Lancers', 'EE Cavalry Militia', 'shock'),
    'volhynia': ('Volhynian Heavy Horse', 'Druzhina', 'elite'),
    'moscow': ('Moskva Druzhina', 'Druzhina', 'raider'),
    'russia': ('Streltsy', 'Cossack Musketeers', 'missile'),
    'vladimir': ('Vladimir-Suzdal Retinue', 'Dismounted Druchima', 'elite'),
    # Sahel
    'djenne': ('Djenne River Guard', 'Lamtuna Spearmen', 'wall'),
    'gao': ('Songhai Lancers', 'Arab Cavalry', 'shock'),
    'ghana': ('Wagadu Horse', 'Arab Cavalry', 'elite'),
    'kano': ('Kano Archers', 'Desert Archers', 'missile'),
    'manden': ('Donso Hunters', 'Desert Archers', 'elite'),
    'soso': ('Sosso Smith Warriors', 'Muslim Swordsmen', 'elite'),
    # Arabia and the Gulf
    'hadramawt': ('Hadrami Highlanders', 'Yemani Javelinmen', 'raider'),
    'hamdanids': ('Hamdani Tribal Guard', 'Arabguard', 'elite'),
    'hejaz': ('Sharifian Camel Riders', 'Afarrr Camel Spearmens', 'raider'),
    'nabhani': ('Omani Lancers', 'Bhevyhr', 'shock'),
    'hormuz': ('Hormuz Marines', 'Kurdish Javelinmen', 'raider'),
    'kish': ('Kish Pearl Guard', 'Tabardariyya', 'elite'),
    # Norse Atlantic
    'iceland': ('Godi Retinue', 'Dismounted Huscarls', 'elite'),
    'norse_greenland': ('Walrus Hunters', 'Norse Archers', 'missile'),
    # Mongol successors, Turks of Anatolia and Jazira
    'ilkhanate': ('Ilkhanid Keshig', "Khan's Guard", 'elite'),
    'timurids': ('Chagatai Horse Archers', 'Mongol Horse Archers', 'missile'),
    'inalids': ('Diyarbakir Guard', 'Dismounted Sipahi Lancers', 'wall'),
    'sinjar': ('Sinjar Turkmen', 'Turkomans', 'raider'),
    'mengujekids': ('Mengujekid Akhis', 'Muslim Swordsmen', 'elite'),
    'rum': ('Rum Seljuk Ghulams', 'Quapukulu', 'shock'),
    'saltuqids': ('Erzurum Horse Archers', 'Sipahis', 'missile'),
    'zengids_aleppo': ('Aleppo Askari', 'Dismounted Hasham', 'elite'),
    'zengids_mosul': ('Mosul Turkmen Lancers', 'Sipahi Lancers', 'shock'),
}


def merge(DS):
    reg = {r[0]: r for r in DS.REGIONAL}
    for u, fs in GRANTS3.items():
        if u in reg:   # a parity2 regional unit (new record): extend its owners instead of granting
            for f in fs:
                if f not in reg[u][2]: reg[u][2].append(f)
            continue
        DS.GRANTS.setdefault(u, [])
        DS.GRANTS[u] += [f for f in fs if f not in DS.GRANTS[u]]
    for f, v in SIG3.items():
        assert f not in DS.SIG, f
        DS.SIG[f] = v
