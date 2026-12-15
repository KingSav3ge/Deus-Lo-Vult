"""Military offices by culture group (Claude, 2026-12-07). Shared by build_offices.py.
group -> (supreme commander, field commander, admiral). One holder per faction per office, kept by
script/modules/dlva_offices.nut. Group rules match dlva_titles.nut."""
OFFICES = ['commander', 'marshal', 'admiral']
G = {
    'latin':      ('Constable', 'Marshal', 'Admiral'),
    'nordic':     ('Stallare', 'Marshal', 'Admiral of the Leidang'),
    'central':    ('Palatine', 'Marshal', 'Admiral'),
    'south_slav': ('Grand Voivode', 'Voivode', 'Admiral'),
    'rus':        ('Great Voivode', 'Tysyatsky', 'Admiral of the River Fleet'),
    'greek':      ('Megas Domestikos', 'Protostrator', 'Megas Doux'),
    'caucasus':   ('Amirspasalar', 'Spasalar', 'Admiral'),
    'armenian':   ('Sparapet', 'Marshal', 'Admiral'),
    'nubian':     ('Domestikos', 'Captain of the Host', 'Master of the River Boats'),
    'ethiopian':  ('Commander of the Host', 'Captain of the Host', 'Master of the Boats'),
    'muslim':     ('Amir al-Jaysh', 'Isfahsalar', 'Amir al-Bahr'),
    'maghreb':    ('Amir al-Jaysh', 'Qaid', 'Qaid al-Asatil'),
    'turkic':     ('Atabeg al-Asakir', 'Subashi', 'Amir al-Bahr'),
    'steppe':     ('Orlok', 'Noyan', 'Master of the Boats'),
    'baltic':     ('War Chief', 'Captain', 'Sea Chief'),
    'sahel':      ('Commander of the Host', 'War Chief', 'Master of the Canoes'),
    'african':    ('Commander of the Host', 'War Chief', 'Master of the Canoes'),
    'mexica':     ('Tlacochcalcatl', 'Tlacatecatl', 'Master of the Canoes'),
    'maya':       ('Nacom', 'Holcan Captain', 'Master of the Canoes'),
    'andes':      ('Apusquipay', 'Hatun Apu', 'Master of the Balsas'),
    'cacique':    ('War Chief', 'Captain', 'Master of the Canoes'),
    'native':     ('War Chief', 'War Leader', 'Master of the Canoes'),
    'mound':      ('War Chief', 'War Leader', 'Master of the Canoes'),
}
EFFECTS = {'commander': [('Command', 1), ('TroopMorale', 1)], 'marshal': [('Command', 1)], 'admiral': [('Command', 1), ('LocalPopularity', 1)]}
EFF_TEXT = {'commander': '+1 Command, +1 Troop Morale', 'marshal': '+1 Command', 'admiral': '+1 Command, +1 Popularity'}
DESC = {'commander': 'The highest military office of the realm: command of the host in the ruler\'s name.',
        'marshal': 'Second in the host, keeper of its order on the march and in the field.',
        'admiral': 'Master of the realm\'s ships and of all who sail in them.'}
BY_FACTION = {
    'denmark': 'nordic', 'norway': 'nordic', 'sweden': 'nordic', 'iceland': 'nordic', 'kalmar_union': 'nordic',
    'serbia': 'south_slav', 'duklja': 'south_slav', 'bosnia': 'south_slav',
    'georgia': 'caucasus', 'alania': 'caucasus', 'cilicia': 'armenian', 'makuria': 'nubian', 'zagwe': 'ethiopian',
    'mayans': 'maya', 'mayapan': 'maya', 'cihuatan': 'maya', 'wanka': 'andes', 'cajamarca': 'andes', 'chimor': 'andes',
    'cahokia': 'mound', 'caddo_communities': 'mound',
    'rum': 'turkic',
    'karaman': 'turkic',
    'khwarezm': 'turkic',
    'saltuqids': 'turkic',
    'mengujekids': 'turkic',
    'inalids': 'turkic',
    'kerman_seljuks': 'turkic',
    'persians': 'turkic',
    'ahmadilis': 'turkic',
    'salghurids': 'turkic',
    'zengids_aleppo': 'turkic',
    'zengids_mosul': 'turkic',
    'sinjar': 'turkic',
    'ahlatshahs': 'turkic',
    'bulgaria': 'south_slav',
    'cundiboyacense_communities': 'cacique',
    'guayabo_communities': 'cacique',
    'ife': 'african',
    'benin': 'african',
    'igbo_ukwu_communities': 'african',
    'upemba_communities': 'african',
    'ntusi_communities': 'african',
}

def group(faction, c, r):
    if faction in BY_FACTION: return BY_FACTION[faction]
    if r in ('islam', 'shia', 'ibadi'):
        return {'steppe': 'turkic', 'north_african': 'maghreb', 'african': 'sahel'}.get(c, 'muslim')
    if c == 'steppe': return 'steppe'
    if c == 'african': return 'sahel'
    if c == 'east_african': return 'ethiopian' if r == 'oriental' else 'african'
    if c == 'greek': return 'greek' if r == 'orthodox' else ('armenian' if r == 'oriental' else 'latin')
    if c == 'eastern_european': return 'rus' if r == 'orthodox' else ('baltic' if r == 'pagan' else 'central')
    if c == 'middle_eastern': return 'armenian' if r in ('orthodox', 'oriental', 'nestorian') else 'latin'
    if c == 'mesoamerican': return 'cacique' if r == 'spirit' else 'mexica'
    if c == 'nativeindian': return 'native'
    return 'latin'
