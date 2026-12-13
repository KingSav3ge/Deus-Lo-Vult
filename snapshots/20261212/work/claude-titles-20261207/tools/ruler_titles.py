"""Ruler and heir titles per faction (Claude, 2026-12-07). Imported by build_titles.py.
RULER[faction] = (ruler title, heir title); anything missing falls back to its culture/faith default.
Heir None means "Heir of <realm>"."""
R = {
    # Latin Europe and the crusader east
    'england': ('King of England', None), 'france': ('King of France', None), 'scotland': ('King of Scots', None),
    'holy_roman_empire': ('Holy Roman Emperor', 'King of the Romans'), 'castile': ('King of Castile', 'Infante of Castile'),
    'leon': ('King of Leon', 'Infante of Leon'), 'aragon': ('King of Aragon', 'Infante of Aragon'),
    'portugal': ('King of Portugal', 'Infante of Portugal'), 'navarre': ('King of Navarre', 'Infante of Navarre'),
    'spain': ('King of Spain', 'Prince of Asturias'), 'sicily': ('King of Sicily', 'Duke of Apulia'),
    'venice': ('Doge of Venice', 'Procurator of Saint Mark'), 'genoa': ('Consul of Genoa', None), 'pisa': ('Consul of Pisa', None),
    'florence': ('Consul of Florence', None), 'siena': ('Consul of Siena', None), 'ancona': ('Consul of Ancona', None),
    'lombard_league': ('Rector of the Lombard League', None), 'papal_states': ('Pope', 'Cardinal Camerlengo'),
    'teutonic_order': ('Grand Master of the Teutonic Order', 'Grand Commander of the Order'),
    'jerusalem': ('King of Jerusalem', None), 'antioch': ('Prince of Antioch', None), 'tripoli': ('Count of Tripoli', None),
    'barons_alliance': ('Captain of the Barons', None), 'flanders': ('Count of Flanders', None), 'toulouse': ('Count of Toulouse', None),
    'champagne': ('Count of Champagne', None), 'hainaut': ('Count of Hainaut', None), 'brittany': ('Duke of Brittany', None),
    'burgundy': ('Duke of Burgundy', None), 'austria': ('Duke of Austria', None), 'carinthia': ('Duke of Carinthia', None),
    'savoy': ('Count of Savoy', None), 'montferrat': ('Marquis of Montferrat', None), 'brandenburg': ('Margrave of Brandenburg', None),
    'pomerania': ('Duke of Pomerania', None), 'denmark': ('King of Denmark', None), 'norway': ('King of Norway', None),
    'sweden': ('King of Sweden', None), 'kalmar_union': ('King of the Kalmar Union', None), 'iceland': ('Lawspeaker of Iceland', 'Chieftain of the Althing'),
    'norse_greenland': ('Lawspeaker of Greenland', None), 'ireland': ('High King of Ireland', 'Tanist of Ireland'),
    'thomond': ('King of Thomond', 'Tanist of Thomond'), 'desmond': ('King of Desmond', 'Tanist of Desmond'),
    'cenel_neogain': ('King of Cenel nEogain', 'Tanist of Cenel nEogain'), 'wales': ('Prince of Wales', 'Edling of Wales'),
    'hungary': ('King of Hungary', None), 'poland': ('High Duke of Poland', None), 'bohemia': ('Duke of Bohemia', None),
    'bosnia': ('Ban of Bosnia', None), 'duklja': ('Prince of Duklja', None),
    # Orthodox and eastern Christian
    'byzantine_empire': ('Emperor of the Romans', 'Co-Emperor of the Romans'), 'bulgaria': ('Tsar of the Bulgarians', None),
    'serbia': ('Grand Zupan of Serbia', None), 'georgia': ('King of Georgia', 'Co-Ruler of Georgia'), 'alania': ('King of Alania', None),
    'cilicia': ('Prince of Armenian Cilicia', None), 'kyiv': ('Grand Prince of Kyiv', None), 'vladimir': ('Grand Prince of Vladimir', None),
    'novgorod': ('Prince of Novgorod', None), 'russia': ('Tsar of Russia', 'Tsarevich'), 'moscow': ('Prince of Moscow', None),
    'makuria': ('King of Makuria', None), 'zagwe': ('Negus of Ethiopia', None),
    # Islam
    'ayyubids': ('Sultan of Egypt and Syria', None), 'rum': ('Sultan of Rum', None), 'abbasids': ('Caliph of the Abbasids', 'Heir to the Caliphate'),
    'almohads': ('Caliph of the Almohads', 'Sayyid of the Almohads'), 'zengids_aleppo': ('Atabeg of Aleppo', None),
    'zengids_mosul': ('Atabeg of Mosul', None), 'sinjar': ('Atabeg of Sinjar', None), 'persians': ('Atabeg of Azerbaijan', None),
    'salghurids': ('Atabeg of Fars', None), 'ahmadilis': ('Atabeg of Maragha', None), 'khwarezm': ('Khwarazmshah', None),
    'ghurids': ('Sultan of Ghor', None), 'kerman_seljuks': ('Sultan of Kerman', None), 'shirvan': ('Shirvanshah', None),
    'ahlatshahs': ('Shah-Armen of Ahlat', None), 'bavandids': ('Ispahbad of Tabaristan', None), 'hejaz': ('Sharif of Mecca', None),
    'karaman': ('Bey of Karaman', None), 'saltuqids': ('Emir of Erzurum', None), 'mengujekids': ('Emir of Erzincan', None),
    'inalids': ('Emir of Amid', None), 'kilwa': ('Sultan of Kilwa', None), 'shewa': ('Sultan of Shewa', None),
    'ilkhanate': ('Ilkhan', None), 'timurids': ('Emir of the Timurids', None), 'nabhani': ('Imam of Oman', None),
    'volga_bulgaria': ('Emir of Volga Bulgaria', None), 'sultan_shah': ('Sultan of Khorasan', None),
    'kanem': ('Mai of Kanem', None), 'ghana': ('Tunka of Ghana', None), 'gao': ('Dia of Gao', None),
    # Steppe
    'mongols': ('Khan of the Mongols', None), 'cumans': ('Khan of the Cumans', None), 'qara_khitai': ('Gurkhan of Qara-Khitai', None),
    # Pagan Europe
    'lithuania': ('Grand Duke of Lithuania', None), 'perm': ('Prince of Great Perm', None),
    # Africa
    'manden': ('Mansa of Manden', None), 'soso': ('King of Soso', None), 'kano': ('Sarki of Kano', None), 'ife': ('Ooni of Ife', None),
    'benin': ('Oba of Benin', None), 'daju': ('King of the Daju', None), 'damot': ('King of Damot', None),
    # Americas
    'mexica': ('Tlatoani of the Mexica', None), 'tlaxcalans': ('Tlatoani of Tlaxcala', None), 'culhuacan': ('Tlatoani of Culhuacan', None),
    'cholula': ('Tlatoani of Cholula', None), 'tarascans': ('Cazonci of the Tarascans', None), 'mixtec': ('Lord of Tilantongo', None),
    'tututepec': ('Lord of Tututepec', None), 'zapotecs': ('Coqui of the Zapotecs', None), 'mayans': ('Halach Uinic of the Maya', None),
    'mayapan': ('Halach Uinic of Mayapan', None), 'cihuatan': ('Lord of the Pipil', None), 'chimor': ('Ciquic of Chimor', None),
    'wanka': ('Curaca of the Wanka', None), 'cajamarca': ('Curaca of Cajamarca', None), 'cundiboyacense_communities': ('Zipa of the Muisca', None),
    'taino_chiefdoms': ('Cacique of the Taino', None), 'cahokia': ('Great Sun of Cahokia', None), 'etowah': ('Great Sun of Etowah', None),
    'moundville': ('Great Sun of Moundville', None),
    # later campaigns
    'usa': ('President of the United States', 'Vice President'), 'mexico': ('President of Mexico', None), 'brazil': ('Emperor of Brazil', 'Prince Imperial'),
    'gran_colombia': ('President of Gran Colombia', None), 'central_america': ('President of Central America', None), 'haiti': ('President of Haiti', None),
    'new_spain': ('Viceroy of New Spain', None), 'peru': ('Viceroy of Peru', None), 'new_granada': ('Viceroy of New Granada', None),
    'north_america_colony': ('Governor of Colonial America', None), 'west_indies_colony': ('Governor of the West Indies', None),
    'brazil_colony': ('Governor-General of Brazil', None),
}
# culture/faith defaults: realm display name goes after the word
DEFAULT = [
    (lambda c, r: r in ('islam', 'shia', 'ibadi') and c == 'steppe', 'Bey'),
    (lambda c, r: r in ('islam', 'shia', 'ibadi'), 'Emir'),
    (lambda c, r: c == 'steppe', 'Khan'),
    (lambda c, r: c == 'eastern_european' and r == 'orthodox', 'Prince'),
    (lambda c, r: r == 'pagan', 'Chieftain'),
    (lambda c, r: c == 'nativeindian' or r == 'spirit', 'Chief'),
    (lambda c, r: c == 'mesoamerican', 'Tlatoani'),
    (lambda c, r: c in ('african', 'east_african'), 'King'),
    (lambda c, r: True, 'King'),
]

def ruler_titles(faction, culture, religion, realm):
    if faction in R:
        r, h = R[faction]
    else:
        w = next(word for test, word in DEFAULT if test(culture, religion))
        r, h = '%s of %s' % (w, ('the ' + realm) if w in ('Chief', 'Chieftain', 'Khan') else realm), None
    return r, h or 'Heir of %s' % realm
