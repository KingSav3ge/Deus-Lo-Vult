"""Province administration (idea from Europa Barbarorum II's government buildings, rebuilt in DLVA data).

Every settlement carries one form of rule, chosen when it changes hands:
  Native rule      - the local lords keep their place: +1 law, +1 happiness, and extra local levies
                     (the region's own regional units, from DLVA's existing rcg/rcs-gated pools).
  Settlers         - colonists from the homeland: +1 growth, +1 farming; the script turns 2% of the
                     people to the ruler's faith each quarter.
  Royal governor   - a crown official: +2 law, +1 trade.
Two chains (dlva_admin for cities, dlva_admin_castle for castles) whose levels can't be built by hand
(event_counter dlva_admin_by_script is never set); script/modules/dlva_province.nut creates them.
No EB file is copied: pools come from DLVA's own core buildings, pictures from the base game.

Reads live, writes stage/ + BASE.json.
"""
import os, re, json, hashlib, shutil
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
EDB = D + r'\export_descr_buildings.txt'
TXT = D + r'\text\english\export_buildings.txt'
NUT = r'script\modules\dlva_province.nut'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
def sha(b): return hashlib.sha256(b).hexdigest()
CULTURES = ['southern_european', 'northern_european', 'mesoamerican', 'greek', 'eastern_european', 'middle_eastern',
            'nativeindian', 'african', 'steppe', 'east_african', 'north_african']
BASEPIC = {'southern_european': 'southern_european', 'northern_european': 'northern_european', 'greek': 'eastern_european',
           'eastern_european': 'eastern_european', 'middle_eastern': 'middle_eastern', 'mesoamerican': 'southern_european',
           'nativeindian': 'northern_european', 'african': 'middle_eastern', 'steppe': 'middle_eastern',
           'east_african': 'middle_eastern', 'north_african': 'middle_eastern'}
LEVELS = [  # level, picture in base game, name, short, long
    ('admin_native', 'council_chambers', 'Native Rule',
     'The local lords keep their seats and answer to us.',
     'We rule through the province\'s own lords and customs. They keep the peace and raise their own men for us, '
     'but the people keep their old ways and faith.\n\n+1 law, +1 happiness, extra local levies of the region\'s own troops.'),
    ('admin_settlers', 'farms+1', 'Settlers',
     'Colonists from the homeland till the land and bring our faith.',
     'Settlers from our heartland are given land here. They clear new fields and build churches, mosques or shrines of our faith, '
     'and the province slowly becomes ours. The local lords lose their place, and with them their extra levies.\n\n'
     '+1 growth, +1 farming; each season some of the people turn to our faith.'),
    ('admin_governor', 'mayors_palace', 'Royal Governor',
     'A crown official keeps order and collects the dues.',
     'An official of the crown governs the province directly: courts, tolls and garrisons answer to him alone. '
     'Order is firm and the dues are paid.\n\n+2 law, +1 trade.'),
]
EFFECTS = {
    'admin_native':   ['law_bonus bonus 1', 'happiness_bonus bonus 1'],
    'admin_settlers': ['population_growth_bonus bonus 1', 'farming_level 1'],
    'admin_governor': ['law_bonus bonus 2', 'trade_base_income_bonus bonus 1'],
}

raw = open(os.path.join(GAME, EDB), 'rb').read(); s = raw.decode('latin-1')
assert 'building dlva_admin' not in s, 'already installed'
nl = '\r\n' if '\r\n' in s else '\n'
def chain(name):
    m = re.search(r'^building\s+' + name + r'\s*$(.*?)(?=^building\s|\Z)', s, re.M | re.S); assert m, name; return m.group(1)
def levies(core):
    seen, out = set(), []
    for m in re.finditer(r'^\s*recruit_pool\s+("[^"]+")\s+[\d.]+\s+[\d.]+\s+[\d.]+\s+(\d+)\s+(requires\b[^\n]*hidden_resource[^\n]*)$', chain(core), re.M):
        line = 'recruit_pool %s 0 0.05 1 %s %s' % (m.group(1), m.group(2), m.group(3).strip())
        if line not in seen: seen.add(line); out.append(line)
    return out
LEV = {'city': levies('core_building'), 'castle': levies('core_castle_building')}
REQ = 'requires factions { %s, } and event_counter dlva_admin_by_script 1' % ', '.join(CULTURES)
def block(cname, kind, suffix):
    out = ['building ' + cname, '{', '    levels ' + ' '.join(l[0] + suffix for l in LEVELS), '    {']
    for lv, *_ in LEVELS:
        caps = EFFECTS[lv] + (LEV[kind] if lv == 'admin_native' else [])
        out += ['        %s%s %s %s' % (lv, suffix, kind, REQ), '        {', '            capability', '            {']
        out += ['                ' + c for c in caps]
        out += ['            }', '            material wooden', '            construction 1', '            cost 0',
                '            settlement_min village', '            upgrades', '            {', '            }', '        }']
    out += ['    }', '    plugins', '    {', '    }', '}']
    return nl.join(out) + nl
add = nl + '; DLVA province administration (claude-province-admin-20261209; idea from Europa Barbarorum II, no EB data copied)' + nl
add += block('dlva_admin', 'city', '') + block('dlva_admin_castle', 'castle', '_c')
edb = (s.rstrip() + nl + add).encode('latin-1')

traw = open(os.path.join(GAME, TXT), 'rb').read(); assert traw[:2] == b'\xff\xfe'
t = traw.decode('utf-16')
assert '{admin_native}' not in t
tnl = '\r\n' if '\r\n' in t else '\n'
entries = []
for lv, pic, name, short, long in LEVELS:
    for suf in ('', '_c'):
        entries += ['{%s%s}%s' % (lv, suf, name), '{%s%s_desc}%s' % (lv, suf, long.replace('\n', '\\n')), '{%s%s_desc_short}%s' % (lv, suf, short)]
txt = (t.rstrip() + tnl + tnl + tnl.join(entries) + tnl).encode('utf-16')

if os.path.isdir(ST): shutil.rmtree(ST)
def put(rel, b, base):
    p = os.path.join(ST, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b); BASE[rel] = base
BASE = {}
put(EDB, edb, sha(raw)); put(TXT, txt, sha(traw))
put(NUT, open(os.path.join(HERE, 'src', 'dlva_province.nut'), 'rb').read(), None)
assert not os.path.exists(os.path.join(GAME, NUT))
pics = 0
for c in CULTURES:
    for lv, pic, *_ in LEVELS:
        for suf in ('', '_c'):
            for tail in ('', '_constructed'):
                src = os.path.join(GAME, 'data', 'ui', BASEPIC[c], 'buildings', '#%s_%s%s.tga' % (BASEPIC[c], pic, tail))
                rel = os.path.join(D, 'ui', c, 'buildings', '#%s_%s%s%s.tga' % (c, lv, suf, tail))
                if os.path.exists(os.path.join(GAME, rel)): continue
                put(rel, open(src, 'rb').read(), None); pics += 1
json.dump(BASE, open(os.path.join(ST, 'BASE.json'), 'w'), indent=1)
print('EDB', sha(raw)[:8], '->', sha(edb)[:8], '; levies city', len(LEV['city']), 'castle', len(LEV['castle']))
print('text', sha(traw)[:8], '->', sha(txt)[:8], '; pictures', pics)
