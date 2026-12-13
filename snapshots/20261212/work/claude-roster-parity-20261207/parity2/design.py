"""Parity2 design tables: regions, ownership grants, regional units, faction signature units, placements.
Tweaks: elite (+1 armour, +2 morale, +15% cost), missile (+20 range, +5 ammo), shock (+3 charge, +1 attack),
wall (+2 defence, +1 morale), raider (+1 attack, +1 morale, -10% cost), levy (+1 morale, -15% cost)."""

REGION = {
    'nahua': ['mexica', 'tarascans', 'tlaxcalans', 'culhuacan', 'cholula', 'tututepec', 'mixtec', 'zapotecs'],
    'maya': ['mayans', 'mayapan', 'cihuatan'],
    'chichimec': ['chichimeca'],
    'caribbean': ['taino_chiefdoms', 'miskito'],
    'isthmo': ['guayabo_communities', 'cundiboyacense_communities', 'sierra_nevada_communities', 'sinu_san_jorge_chiefdoms'],
    'andean': ['chimor', 'wanka', 'cajamarca'],
    'amazon': ['marajoara_chiefdoms', 'santarem', 'upper_xingu_communities'],
    'mississippian': ['cahokia', 'etowah', 'moundville', 'aztalan_communities', 'upper_mississippi_communities', 'caddo_communities'],
    'plains': ['apachean', 'utes', 'northern_plains_communities', 'ancestral_wichita_communities', 'ancestral_pawnee_communities'],
    'southwest': ['ancestral_pueblo_communities'],
    'woodlands': ['iroquoian_communities', 'mikmaq_communities', 'abenaki_communities', 'ottawa_valley_communities',
                  'ancestral_anishinaabe_communities', 'cree_communities', 'ancestral_innu_communities', 'timucua_communities'],
    'pacific_nw': ['mowachaht_yuquot', 'haida_communities', 'musqueam_communities'],
    'west_african_forest': ['ife', 'benin'],
    'bantu_communities': ['upemba_communities', 'igbo_ukwu_communities', 'ntusi_communities'],
    'baltic': ['estonians', 'semigallians', 'prussians'],
    'finnic': ['perm', 'mordvins'],
    'steppe_west': ['cumans', 'volga_bulgaria'],
}
NORTH_AM = REGION['mississippian'] + REGION['plains'] + REGION['southwest'] + REGION['woodlands'] + REGION['pacific_nw']
MESO_SOUTH = REGION['maya'] + REGION['chichimec'] + REGION['caribbean'] + REGION['isthmo'] + REGION['andean'] + REGION['amazon']
AMERICAS = NORTH_AM + MESO_SOUTH + REGION['nahua']
AM_GENERIC = ['Americas Village Levy', 'Americas Spear Warriors', 'Americas Bowmen', 'Americas Dart Throwers',
              'Americas Club Warriors', 'Americas Veteran Warriors']

# unit -> factions that get ownership + recruit lines (via the lines a culture-mate already uses)
GRANTS = {}
def grant(units, facs):
    for u in units: GRANTS.setdefault(u, []).extend(f for f in facs if f not in GRANTS.get(u, []))
grant(AM_GENERIC, NORTH_AM + MESO_SOUTH)
grant(['War Chief Guard'], NORTH_AM + MESO_SOUTH)                 # elite infantry: cavalry compensation
grant(['Sinew-Backed Archers', 'Woodland Stalkers'], NORTH_AM)     # North American bows and skirmishers
grant(['Heavy Atlatl Warriors'], REGION['maya'] + REGION['isthmo'] + REGION['caribbean'] + REGION['andean'] + REGION['chichimec'])
grant(['Bronze Axe Nobles'], REGION['andean'])
grant(['Native Archers', 'Native Levy Archers'], REGION['caribbean'] + REGION['amazon'])
grant(['Americas Bowmen', 'Americas Dart Throwers'], REGION['nahua'])
grant(['Nubian Spearmen', 'Nubian Archers', 'Sudanese Javelinmen', 'ME Peasants', 'ME Town Militia', 'ME Peasant Archers'],
      REGION['bantu_communities'])
grant(['ME Town Militia'], REGION['west_african_forest'])
grant(['Lithuanian Noble Sons', 'Lithuanian Regular Spearmans', 'Lithuanian Regular Crossbowmans'], REGION['baltic'])
grant(['Lithuanian Regular Spearmans', 'Lithuanian Regular Crossbowmans'], REGION['finnic'])
grant(['EE Ballista', 'EE Catapult', 'EE Mangonel', 'EE Trebuchet', 'EE Bombard'], REGION['baltic'] + REGION['finnic'])  # owned; textures in builds-audit modeldb

# units with no recruit line anywhere: (unit, donor unit whose lines are copied, factions)
PLACE = [('Native Archers', 'Americas Bowmen', REGION['maya'] + REGION['caribbean'] + REGION['amazon']),
         ('Native Levy Archers', 'Americas Village Levy', REGION['maya'] + REGION['caribbean'] + REGION['amazon']),
         ('Aztec Peasants', 'Americas Spear Warriors', REGION['nahua']),
         ('Innu Levy Archers', 'Americas Village Levy', ['ancestral_innu_communities'])]

# regional units (new EDU records): (type, donor, owners, tweak, short local note)
REGIONAL = [
    ('Otomi Warriors', 'Jaguar Warriors', REGION['nahua'], 'elite', 'Otomi shock troops of the central highlands, sworn never to retreat'),
    ('Purepecha Copper Axemen', 'Bronze Axe Nobles', ['tarascans'], 'shock', 'Purepecha warriors armed with copper and bronze axes from Michoacan smiths'),
    ('Holkan Spearmen', 'Americas Spear Warriors', REGION['maya'], 'wall', 'Holkan, the professional spear warriors of the Maya city lords'),
    ('Maya Cotton-Armour Guard', 'War Chief Guard', REGION['maya'], 'elite', 'Nobles in quilted cotton armour who guard the halach uinic'),
    ('Chichimec Raiders', 'Woodland Stalkers', ['chichimeca'], 'raider', 'Fast bands of northern hunters who strike settled valleys and vanish'),
    ('Macana Warriors', 'Americas Club Warriors', REGION['caribbean'], 'shock', 'Island warriors with the heavy hardwood macana club'),
    ('Canoe Raiders', 'Woodland Stalkers', REGION['caribbean'] + REGION['pacific_nw'], 'raider', 'Raiders who travel by great dugout canoes and land without warning'),
    ('Guecha Warriors', 'War Chief Guard', ['cundiboyacense_communities', 'sierra_nevada_communities', 'sinu_san_jorge_chiefdoms'], 'elite',
     'Guecha, the picked frontier warriors of the northern Andes chiefdoms'),
    ('Poison Dart Hunters', 'Americas Dart Throwers', REGION['isthmo'] + REGION['amazon'], 'missile', 'Forest hunters whose darts carry plant poisons'),
    ('Andean Slingers', 'Americas Dart Throwers', REGION['andean'], 'missile', 'Highland slingers with the woven waraka sling'),
    ('Chimu Mace Guard', 'Bronze Axe Nobles', ['chimor'], 'elite', 'Guards of Chan Chan armed with star-headed bronze maces'),
    ('Blowgun Hunters', 'Woodland Stalkers', REGION['amazon'], 'missile', 'River hunters who strike from cover with blowguns'),
    ('Marajoara Shield Warriors', 'Americas Spear Warriors', REGION['amazon'], 'wall', 'Mound-builders of Marajo who fight behind large shields'),
    ('Mound Temple Guard', 'War Chief Guard', REGION['mississippian'], 'elite', 'Warriors who guard the temple mounds and the great chiefs'),
    ('Mississippian Shieldbearers', 'Americas Spear Warriors', REGION['mississippian'], 'wall', 'Spearmen with hide shields who hold the palisade gates'),
    ('Plains War Party', 'Americas Club Warriors', REGION['plains'], 'raider', 'A war party on foot that ranges far across the grasslands'),
    ('Plains Bowmen', 'Sinew-Backed Archers', REGION['plains'], 'missile', 'Hunters with sinew-backed bows, used to long shots at bison'),
    ('Pueblo Defenders', 'Americas Spear Warriors', REGION['southwest'], 'wall', 'Townsmen who defend the stone pueblos from the roofs and ladders'),
    ('Mesa Archers', 'Sinew-Backed Archers', REGION['southwest'], 'missile', 'Archers who shoot from the mesa tops and walled towns'),
    ('Palisade Defenders', 'Americas Spear Warriors', REGION['woodlands'], 'wall', 'Villagers who hold the double palisades of the eastern woodlands'),
    ('Mourning War Party', 'Americas Club Warriors', REGION['woodlands'], 'shock', 'Raiders sent to take captives in the mourning wars'),
    ('Slat Armour Warriors', 'War Chief Guard', REGION['pacific_nw'], 'elite', 'Warriors in wooden slat and rod armour with carved helmets'),
    ('Whalebone Clubmen', 'Americas Club Warriors', REGION['pacific_nw'], 'shock', 'Coast warriors with clubs of whalebone and stone'),
    ('Forest Shield Warriors', 'Nubian Spearmen', REGION['west_african_forest'], 'wall', 'Forest-kingdom spearmen with tall hide shields'),
    ('Forest Archers', 'Nubian Archers', REGION['west_african_forest'], 'missile', 'Archers of the forest belt who shoot from cover'),
    ('Lake Hunters', 'Sudanese Javelinmen', REGION['bantu_communities'], 'missile', 'Hunters of the lakes and rivers who fight with throwing spears'),
    ('Cuman Lancers', 'Mongol Light Lancers', REGION['steppe_west'], 'raider', 'Kipchak riders with lance and bow who raid deep into settled lands'),
]

# faction signature units: faction -> (local name, donor, tweak)
SIG = {
    'abenaki_communities': ('Wabanaki War Party', 'Americas Club Warriors', 'raider'),
    'ancestral_anishinaabe_communities': ('Ogichidaa Warriors', 'War Chief Guard', 'elite'),
    'ancestral_innu_communities': ('Innu Caribou Hunters', 'Sinew-Backed Archers', 'missile'),
    'ancestral_pawnee_communities': ('Earth-Lodge Guard', 'Americas Spear Warriors', 'wall'),
    'ancestral_pueblo_communities': ('Kiva Guard', 'War Chief Guard', 'wall'),
    'ancestral_wichita_communities': ('Grass-House Bowmen', 'Americas Bowmen', 'missile'),
    'apachean': ('Apachean Raiders', 'Woodland Stalkers', 'raider'),
    'aztalan_communities': ('Aztalan Stockade Guard', 'Americas Spear Warriors', 'wall'),
    'caddo_communities': ("Bois d'Arc Bowmen", 'Sinew-Backed Archers', 'missile'),
    'cahokia': ('Falcon Warriors of Cahokia', 'War Chief Guard', 'elite'),
    'cajamarca': ('Cajamarca Mountain Clubmen', 'Americas Club Warriors', 'shock'),
    'chichimeca': ('Teochichimeca Bowmen', 'Americas Bowmen', 'missile'),
    'chimor': ('Chimu Royal Guard', 'Bronze Axe Nobles', 'elite'),
    'cihuatan': ('Pipil Cotton-Armour Spearmen', 'Americas Spear Warriors', 'wall'),
    'cree_communities': ('Cree Forest Hunters', 'Woodland Stalkers', 'missile'),
    'cundiboyacense_communities': ("Zaque's Guard", 'War Chief Guard', 'elite'),
    'etowah': ('Etowah Mound Guard', 'War Chief Guard', 'wall'),
    'guayabo_communities': ('Guayabo Causeway Guard', 'Americas Spear Warriors', 'wall'),
    'haida_communities': ('Haida Sea Raiders', 'Americas Club Warriors', 'raider'),
    'iroquoian_communities': ('Longhouse Warriors', 'Americas Veteran Warriors', 'wall'),
    'marajoara_chiefdoms': ('Marajoara Mound Warriors', 'Americas Club Warriors', 'shock'),
    'mayapan': ('Cocom Guard', 'War Chief Guard', 'elite'),
    'mikmaq_communities': ("Mi'kmaq Coast Raiders", 'Woodland Stalkers', 'raider'),
    'miskito': ('Coast Spearmen', 'Americas Spear Warriors', 'raider'),
    'moundville': ('Moundville Shield Guard', 'Americas Spear Warriors', 'wall'),
    'mowachaht_yuquot': ('Nuu-chah-nulth Whalers', 'Americas Spear Warriors', 'shock'),
    'musqueam_communities': ('Musqueam River Warriors', 'Americas Club Warriors', 'raider'),
    'northern_plains_communities': ('Bison Hunters', 'Sinew-Backed Archers', 'missile'),
    'ottawa_valley_communities': ("Traders' Guard", 'Americas Veteran Warriors', 'elite'),
    'santarem': ('Tapajo Poison Archers', 'Americas Bowmen', 'missile'),
    'sierra_nevada_communities': ('Tairona Terrace Guard', 'Americas Spear Warriors', 'wall'),
    'sinu_san_jorge_chiefdoms': ("Zenu Gold Lords' Guard", 'War Chief Guard', 'elite'),
    'taino_chiefdoms': ("Cacique's Guard", 'Americas Veteran Warriors', 'elite'),
    'timucua_communities': ('Timucua Painted Warriors', 'Americas Club Warriors', 'shock'),
    'upper_mississippi_communities': ('Oneota Raiders', 'Americas Club Warriors', 'raider'),
    'upper_xingu_communities': ('Xingu Plaza Guard', 'Americas Spear Warriors', 'wall'),
    'utes': ('Ute Mountain Bowmen', 'Sinew-Backed Archers', 'missile'),
    'wanka': ('Wanka Hill-Fort Slingers', 'Americas Dart Throwers', 'missile'),
    'mexica': ('Tenochca Warriors', 'Aztec Warriors', 'shock'),
    'tlaxcalans': ('Tlaxcalan Shieldbearers', 'Aztec Spearmen', 'wall'),
    'culhuacan': ('Culhua Toltec Guard', 'Cuahchiqueh', 'elite'),
    'cholula': ('Cholula Temple Guard', 'Coyote Priests', 'wall'),
    'tututepec': ("Tututepec Lords' Guard", 'Cuahchiqueh', 'elite'),
    'mixtec': ('Nuu Savi Warriors', 'Jaguar Warriors', 'shock'),
    'zapotecs': ('Zapotec Mountain Archers', 'Aztec Archers', 'missile'),
    'ife': ('Ife Court Guard', 'Muslim Swordsmen', 'elite'),
    'benin': ('Benin Palace Guard', 'Muslim Swordsmen', 'elite'),
    'upemba_communities': ('Luba Iron-Axe Warriors', 'Muslim Swordsmen', 'shock'),
    'igbo_ukwu_communities': ('Nri Bronze Guard', 'Muslim Swordsmen', 'elite'),
    'ntusi_communities': ('Ntusi Cattle Guard', 'Nubian Spearmen', 'wall'),
    'estonians': ('Oeselian Sea Raiders', 'Baltic Raiders', 'raider'),
    'semigallians': ('Semigallian Hillfort Guard', 'Baltic Spearmen', 'wall'),
    'prussians': ('Sambian Nobles', 'Lithuanian Cavalry', 'elite'),
    'perm': ('Permian Elk Hunters', 'Baltic Hunters', 'missile'),
    'mordvins': ('Erzya Forest Warriors', 'Lithuanian Axemen', 'shock'),
    'cumans': ("Khan's Kipchak Lancers", 'Mongol Heavy Lancers', 'elite'),
    'volga_bulgaria': ('Bulgar Lancers', 'Mongol Light Lancers', 'shock'),
}

# colonies/republics: parent faction whose mid+late open roster they inherit (capped)
COLONY_PARENT = {'usa': 'england', 'north_america_colony': 'england', 'haiti': 'france', 'mexico': 'spain', 'new_spain': 'spain',
                 'central_america': 'spain', 'peru': 'spain', 'new_granada': 'spain', 'gran_colombia': 'spain',
                 'west_indies_colony': 'spain', 'brazil': 'portugal', 'brazil_colony': 'portugal'}
COLONY_CAP = 18

# second wave: tier depth per region (Americas infantry compensation, African depth, Cuman elite)
_W2 = {
    'maya': [('Maya Noble Warriors', 'Americas Veteran Warriors', 'elite'), ('Maya Flint-Spear Guard', 'Americas Spear Warriors', 'shock')],
    'chichimec': [('Chichimec Hunters', 'Americas Dart Throwers', 'missile'), ('Chichimec War Chiefs', 'War Chief Guard', 'elite'), ('Chichimec Spearmen', 'Americas Spear Warriors', 'raider')],
    'caribbean': [('Island Bowmen', 'Americas Bowmen', 'missile'), ('Cacique Spearmen', 'Americas Spear Warriors', 'wall'), ('Island Veteran Warriors', 'Americas Veteran Warriors', 'elite')],
    'isthmo': [("Gold Lords' Spearmen", 'Americas Spear Warriors', 'wall'), ('Highland Bowmen', 'Americas Bowmen', 'missile'), ('Chieftain Warriors', 'Americas Veteran Warriors', 'elite')],
    'andean': [('Andean Spear Levy', 'Americas Spear Warriors', 'levy'), ('Bolas Hunters', 'Americas Dart Throwers', 'raider'), ('Andean Veteran Warriors', 'Americas Veteran Warriors', 'elite')],
    'amazon': [('River Bowmen', 'Americas Bowmen', 'missile'), ('Chiefdom Club Warriors', 'Americas Club Warriors', 'shock'), ('Plaza Veterans', 'Americas Veteran Warriors', 'elite')],
    'mississippian': [('Mississippian Bowmen', 'Americas Bowmen', 'missile'), ('Chunkey Champions', 'Americas Veteran Warriors', 'shock'), ('Mound Levy', 'Americas Village Levy', 'levy')],
    'plains': [('Plains Spearmen', 'Americas Spear Warriors', 'wall'), ('Plains Veteran Raiders', 'Americas Veteran Warriors', 'raider'), ('Grassland Scouts', 'Americas Dart Throwers', 'raider')],
    'southwest': [('Pueblo Clubmen', 'Americas Club Warriors', 'wall'), ('Pueblo Veteran Warriors', 'Americas Veteran Warriors', 'elite'), ('Desert Hunters', 'Americas Dart Throwers', 'missile')],
    'woodlands': [('Woodland Bowmen', 'Americas Bowmen', 'missile'), ('Longhouse Veterans', 'Americas Veteran Warriors', 'elite'), ('Forest Spearmen', 'Americas Spear Warriors', 'raider')],
    'pacific_nw': [('Coast Bowmen', 'Americas Bowmen', 'missile'), ('Cedar Shield Spearmen', 'Americas Spear Warriors', 'wall'), ("Chieftain's Warriors", 'Americas Veteran Warriors', 'elite')],
    'nahua': [('Tequihua Veterans', 'Jaguar Warriors', 'elite'), ('Aztec Slingers', 'Aztec Spear Throwers', 'missile')],
    'west_african_forest': [('Forest Javelinmen', 'Sudanese Javelinmen', 'missile'), ('Iron Spear Guard', 'Nubian Spearmen', 'elite'), ('Forest Swordsmen', 'Muslim Swordsmen', 'shock')],
    'bantu_communities': [('Ironsmith Warriors', 'Muslim Swordsmen', 'shock'), ('Great Lakes Spearmen', 'Nubian Spearmen', 'wall'), ('Copperbelt Archers', 'Nubian Archers', 'missile')],
    'steppe_west': [('Kipchak Noble Horse Archers', 'Turkish Horse Archers', 'elite')],
}
_NOTE = {'elite': 'Picked veterans of the %s', 'missile': 'Missile troops of the %s', 'shock': 'Hard-hitting warriors of the %s',
         'wall': 'Steady defensive troops of the %s', 'raider': 'Fast raiding warriors of the %s', 'levy': 'Cheap mass levies of the %s'}
_RN = {'maya': 'Maya city-states', 'chichimec': 'northern Chichimec peoples', 'caribbean': 'Caribbean chiefdoms', 'isthmo': 'Isthmo-Colombian chiefdoms',
       'andean': 'Andean highlands and coast', 'amazon': 'Amazon river chiefdoms', 'mississippian': 'Mississippian chiefdoms', 'plains': 'Great Plains peoples',
       'southwest': 'Pueblo peoples of the Southwest', 'woodlands': 'Eastern Woodlands peoples', 'pacific_nw': 'Northwest Coast peoples',
       'nahua': 'Nahua and Oaxacan states', 'west_african_forest': 'West African forest kingdoms', 'bantu_communities': 'Central African communities',
       'steppe_west': 'western steppe'}
for _r, _lst in _W2.items():
    for _t, _d, _k in _lst:
        REGIONAL.append((_t, _d, REGION[_r], _k, _NOTE[_k] % _RN[_r]))
