"""Culture depth stage (Ian 2026-12-07: "greatly expand on the cultural depth" from CK3, Vic3, EU5).
usage: python tools/build_culture_depth.py      (run from the work dir; builds on the live EDB)
- EDB: every level of core_building and core_castle_building gets, per regional culture (rcg/rcs pair), its
  ethos effect and up to three tradition effects (CK3 ethos/traditions via culture-depth/rc_to_ck3.csv), and
  from the second level a cultural regiment pool for the owners that own that unit in export_descr_unit.
- script/modules/dlva_culture_depth.nut: region -> regional culture table, traditions for the panel page
  "Peoples of the Realm", and culture-clash unrest (fades with years held).
Writes stage-culture-depth/{data/export_descr_buildings.txt, game-script/modules/dlva_culture_depth.nut, BASE.json, REPORT.txt}."""
import csv, collections, hashlib, importlib.util, json, os, re
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
OUT = os.path.join(HERE, 'stage-culture-depth')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

spec = importlib.util.spec_from_file_location('rcmod', os.path.join(HERE, 'tools', 'regional_cultures_list.py'))
rcmod = importlib.util.module_from_spec(spec); spec.loader.exec_module(rcmod)
order = list(rcmod.RC)
code = {k: ('rcg_%d' % (i // 9 + 1), 'rcs_%d' % (i % 9 + 1)) for i, k in enumerate(order)}

ETHOS = {'ethos_bellicose': ('Bellicose', 'recruits_morale_bonus bonus 1'), 'ethos_stoic': ('Stoic', 'population_health_bonus bonus 1'),
         'ethos_courtly': ('Courtly', 'happiness_bonus bonus 1'), 'ethos_bureaucratic': ('Bureaucratic', 'law_bonus bonus 1'),
         'ethos_spiritual': ('Spiritual', 'religion_level bonus 1'), 'ethos_communal': ('Communal', 'population_growth_bonus bonus 1'),
         'ethos_egalitarian': ('Egalitarian', 'happiness_bonus bonus 1'), 'ethos_inventive': ('Inventive', 'construction_cost_bonus_stone bonus 10')}
GROUP = {
 'trade_base_income_bonus bonus 1': 'maritime_mercantilism seafaring monsoon_traders saharan_traders silk_road_traders caravaneers family_entrepreneurship fortune_seekers republican_legacy contado language_scholars metal_craftsmanship sorcerous_metallurgy artisans practiced_pirates',
 'population_growth_bonus bonus 1': 'agrarian city_keepers fishermen gardening fp3_irrigation_experts wetlanders hidden_cities maritime_way_of_life mountain_homes welcoming xenophilic culture_blending',
 'population_health_bonus bonus 1': 'medicinal_plants ce1_ritual_washing forest_folk hunters bush_hunting sacred_hunts pastoralists mountain_herding dryland_dwellers desert_nomads saharan_nomads',
 'religion_level bonus 1': 'zealous_people fervent_temple_builders religious_patronage monastic_communities mendicant_mystics sacred_groves mystical_ancestors civic_religion faith_bound sacred_mountains',
 'law_bonus bonus 1': 'hereditary_hierarchy ruling_caste legalistic visigothic_codes roman_law ep3_palace_politics things the_witenagemot binding_oaths tribe_unity staunch_traditionalists isolationist parochialism astute_diplomats',
 'happiness_bonus bonus 1': 'poetry storytellers chanson_de_geste festivities music_theory ep3_roman_ceremonies ep3_cultivated_sophistication wedding_ceremonies charitable esteemed_hospitality philosopher_culture fp3_beacon_of_learning futuwaa equal_inheritance equitable religion_blending african_tolerance fp2_ritualised_friendship fp2_malleable_subjects malleable_invaders life_is_just_a_joke',
 'cavalry_bonus 1': 'devoted_horsemanship horse_breeder hussar mpo_iron_cavalry chivalry ep3_imperial_tagmata druzhina mubarizuns by_the_sword',
 'archer_bonus 1': 'longbow_competitions land_of_the_bow hit_and_run adaptive_skirmishing upland_skirmishing horn_mountain_skirmishing forest_wardens jungle_warriors',
 'recruits_exp_bonus bonus 1': 'stand_and_fight warrior_culture martial_admiration highland_warriors caucasian_wolves ep3_indomitable_azatani amharic_highlanders fp1_coastal_warriors fp1_performative_honour quarrelsome eye_for_an_eye loyal_soldiers winter_warriors warriors_by_merit formation_fighting swords_for_hire fp3_frontier_warriors fp3_fierce_independence nubian_warrior_queens desert_ribat talent_acquisition fp2_strategy_gamers fp2_state_ransoming merciful_blindings',
 'construction_cost_bonus_stone bonus 10': 'stalwart_defenders castle_keepers mountaineers hill_dwellers mountaineer_ruralism fortress_mastery hard_working runestones',
}
EFFECT_OF = {'tradition_' + t: eff for eff, ts in GROUP.items() for t in ts.split()}
EFFECT_WORD = {'recruits_morale_bonus bonus 1': 'braver recruits', 'population_health_bonus bonus 1': 'healthier towns', 'happiness_bonus bonus 1': 'contentment',
    'law_bonus bonus 1': 'law and order', 'religion_level bonus 1': 'stronger faith', 'population_growth_bonus bonus 1': 'growth',
    'construction_cost_bonus_stone bonus 10': 'cheaper stone building', 'trade_base_income_bonus bonus 1': 'trade income',
    'cavalry_bonus 1': 'seasoned cavalry recruits', 'archer_bonus 1': 'seasoned archer recruits', 'recruits_exp_bonus bonus 1': 'seasoned recruits'}
REGIMENT = {
 'english': 'Longbowmen', 'celtic': 'Irish Kerns', 'norse': 'Norse Axemen', 'sami': 'Sami Axemen', 'finnic': 'Baltic Hunters', 'baltic': 'Baltic Raiders',
 'high_german': 'Swabian Swordsmen', 'low_german': 'Goedendag Militia', 'french': 'Mounted Sergeants', 'occitan': 'Sword and Buckler Men',
 'castilian': 'Jinetes', 'leonese': 'Jinetes', 'galician_portuguese': 'Lusitanian Javelinmen', 'catalan': 'Almughavars', 'aragonese': 'Mesnaderos',
 'basque': 'Javelinmen', 'andalusi': 'Andalusian Infantry', 'north_italian': 'Genoese Crossbowmen', 'south_italian': 'Sicilian Muslim Archers',
 'west_slavic': 'Polish Retainers', 'czech': 'Pavise Spearmen', 'south_slavic': 'Croat Axemen', 'bulgarian': 'Balkan Archers', 'rus_north': 'Druzhina',
 'rus_south': 'Boyar Sons', 'magyar': 'Magyar Cavalry', 'vlach': 'Transilvanian Peasants', 'greek': 'Stratiotae', 'armenian': 'Nakharars Lancers',
 'georgian': 'Monaspa Lancers', 'north_caucasian': 'Alan Light Cavalry', 'levantine': 'Saracen Militia', 'syriac': 'Edessan Squires', 'iraqi': 'Naffatun',
 'egyptian': 'Tabardariyya', 'bedouin': 'Bedouin Camel Riders', 'south_arabian': 'Yemani Javelinmen', 'maghrebi_arab': 'Arab Cavalry', 'persian': 'Hasham',
 'kurdish': 'Kurdish Javelinmen', 'khwarazmian': 'Kwarizmian Cavalry', 'turkmen': 'Turkomans', 'kipchak': 'Cuman Horse Archers', 'volga_bulgar': 'Kazaks',
 'volga_finnic': 'Woodsmen', 'samoyed': 'Woodsmen', 'ugric': 'Woodsmen', 'amazigh': 'Berber Spearmen', 'tuareg': 'Tuareg Camel Spearmens', 'nubian': 'Nubian Archers',
 'habesha': 'Abbysini Tribesmen', 'cushitic': 'Afarrr Camel Spearmens', 'nilo_saharan': 'Sudanese Javelinmen', 'mande': 'Sudanese Tribesmen',
 'hausa_kanuri': 'Desert Cavalry', 'voltaic': 'Sudanese Levy Javelinmen', 'yoruba_edo': 'Sudanese Javelinmen', 'atlantic': 'Sudanese Javelinmen',
 'nilotic': 'Nubian Levy Spearmen', 'central_african': 'Sudanese Tribesmen', 'bantu': 'Sudanese Tribesmen', 'swahili': 'Sudanese Javelinmen',
 'nahua': 'Jaguar Warriors', 'maya': 'Americas Dart Throwers', 'oaxacan': 'Bronze Axe Nobles', 'southwest': 'Americas Bowmen', 'mississippian': 'Americas Club Warriors',
 'eastern_woodlands': 'Woodland Stalkers', 'plains': 'Native Archers', 'subarctic': 'Innu Levy Archers', 'pacific_nw': 'Native Warriors', 'arctic': 'Sinew-Backed Archers',
 'caribbean': 'Native Archers', 'chibchan': 'Americas Spear Warriors', 'andean': 'Americas Club Warriors', 'amazonian': 'Americas Bowmen', 'polynesian': 'Native Warriors',
}
FAMILY = {  # regional culture -> faction culture it sits easiest under (culture clash when ruled from outside)
 'northern_european': 'english celtic norse sami finnic baltic high_german low_german french',
 'southern_european': 'occitan castilian leonese galician_portuguese catalan aragonese basque north_italian south_italian',
 'eastern_european': 'west_slavic czech south_slavic bulgarian rus_north rus_south magyar vlach volga_finnic ugric samoyed',
 'greek': 'greek armenian georgian',
 'middle_eastern': 'andalusi north_caucasian levantine syriac iraqi egyptian bedouin south_arabian persian kurdish khwarazmian turkmen',
 'steppe': 'kipchak volga_bulgar',
 'north_african': 'maghrebi_arab amazigh tuareg',
 'east_african': 'nubian habesha cushitic nilotic swahili',
 'african': 'nilo_saharan mande hausa_kanuri voltaic yoruba_edo atlantic central_african bantu',
 'mesoamerican': 'nahua maya oaxacan chibchan andean caribbean amazonian polynesian',
 'nativeindian': 'southwest mississippian eastern_woodlands plains subarctic pacific_nw arctic',
}
FAM = {rc: fam for fam, rcs in FAMILY.items() for rc in rcs.split()}
def nice(t): return re.sub(r'^(tradition_|ethos_)', '', re.sub(r'^tradition_(fp\d|ep\d|ce\d|mpo|tgp)_', 'tradition_', t)).replace('_', ' ').capitalize()

ck = {r['key']: r for r in csv.DictReader(open(os.path.join(HERE, '..', 'ck3-reference', 'ck3_cultures.csv'), encoding='utf-8'))}
rows = list(csv.DictReader(open(os.path.join(HERE, 'culture-depth', 'rc_to_ck3.csv'), encoding='utf-8')))
assert {r['rc'] for r in rows} == set(order), set(order) ^ {r['rc'] for r in rows}
assert set(FAM) == set(order), set(order) ^ set(FAM)
edb_p = MOD + '/export_descr_buildings.txt'; edu = open(MOD + '/export_descr_unit.txt', encoding='latin-1').read()
own = {}
for b in re.split(r'(?m)^(?=type\s)', edu):
    m = re.match(r'type\s+(.+?)\s*$', b, re.M); o = re.search(r'(?m)^ownership\s+(.*)$', b)
    if m and o: own[m.group(1).strip()] = [x.strip() for x in o.group(1).split(',') if x.strip()]
sm = open(MOD + '/descr_sm_factions.txt', encoding='latin-1').read()
factions = set(re.findall(r'"faction"\s*:\s*"(\w+)"', sm)) or set(re.findall(r'(?m)^faction\s+(\w+)', sm))

DESC = dict(l.rstrip().split('|', 1) for l in open(os.path.join(HERE, 'culture-depth', 'rc_desc.txt'), encoding='utf-8') if '|' in l and not l.startswith('#'))
TRAD = {}; report = []
for r in rows:
    rc = r['rc']; keys = r['ck3'].split()
    eth = collections.Counter(ck[k]['ethos'] for k in keys if k in ck and ck[k]['ethos'])
    trc = collections.Counter()
    for k in keys:
        if k in ck:
            for t in ck[k]['traditions'].split(): trc[t] += 1
    for t in r['extra_traditions'].split():   # ~name = filler, used only after the CK3 traditions
        if t.startswith('~'): trc[t[1:]] += 0.1
        else: trc[t] += 5
    ethos = eth.most_common(1)[0][0] if eth else None
    if ethos is None:   # cultures without a CK3 match: ethos from their first tradition's effect family
        first = next((t for t, _ in trc.most_common() if t in EFFECT_OF), None)
        inv = {'recruits_exp_bonus bonus 1': 'ethos_bellicose', 'religion_level bonus 1': 'ethos_spiritual', 'population_growth_bonus bonus 1': 'ethos_communal',
               'population_health_bonus bonus 1': 'ethos_stoic', 'trade_base_income_bonus bonus 1': 'ethos_courtly', 'law_bonus bonus 1': 'ethos_bureaucratic'}
        ethos = inv.get(EFFECT_OF.get(first), 'ethos_communal')
    effects = [ETHOS[ethos][1]]; picked = []
    for t, _ in trc.most_common():
        e = EFFECT_OF.get(t)
        if e is None or e in effects: continue
        effects.append(e); picked.append(t)
        if len(picked) == 3: break
    unit = REGIMENT.get(rc)
    owners = sorted(f for f in own.get(unit, []) if f in factions) if unit else []
    TRAD[rc] = {'name': rcmod.RC[rc], 'ethos': ETHOS[ethos][0], 'traditions': [nice(t) for t in picked], 'effects': effects,
                'regiment': unit if owners else None, 'owners': owners, 'family': FAM[rc], 'tag': code[rc]}
    report.append('%-20s %-12s %-60s %s (%d owners)' % (rc, ETHOS[ethos][0], ', '.join(nice(t) for t in picked), unit if owners else '-', len(owners)))

# ---- EDB
KEEP_POOLS = False
t = open(edb_p, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
if t.count('} and hidden_resource rcg_') >= 10:   # an earlier culture-depth build is live: lift its lines out first
    import glob
    for af in sorted(glob.glob('culture-depth/added-lines-*.txt')):   # one file per earlier build; lift the one that is live
        rm = collections.Counter(open(af, encoding='latin-1').read().split('\n')[:-1])
        keep = []
        for ln in t.split(nl):
            if rm[ln] > 0: rm[ln] -= 1
            else: keep.append(ln)
        if sum(rm.values()) == 0: t = nl.join(keep); print('lifted', af); break
    else:
        # another thread rewrote the regiment pools (owners, local units): keep every live pool, lift only our effect lines
        for af in sorted(glob.glob('culture-depth/added-lines-*.txt')):
            rm = collections.Counter(l for l in open(af, encoding='latin-1').read().split('\n')[:-1] if 'recruit_pool' not in l)
            keep = []
            for ln in t.split(nl):
                if rm[ln] > 0: rm[ln] -= 1
                else: keep.append(ln)
            if sum(rm.values()) == 0: t = nl.join(keep); KEEP_POOLS = True; print('lifted effects only', af); break
        else: raise SystemExit('live EDB has culture depth lines from an unknown build')
assert KEEP_POOLS or t.count('} and hidden_resource rcg_') < 10, 'EDB already has culture depth'
base_lines = collections.Counter(t.split(nl))
def patch_chain(t, chain):
    m = re.search(r'(?m)^building ' + chain + r'\s*$', t); assert m, chain
    end = re.search(r'(?m)^building ', t[m.end():]); end = m.end() + end.start() if end else len(t)
    seg = t[m.start():end]
    levels = re.search(r'(?m)^\s*levels\s+(.*)$', seg).group(1).split()
    out = seg
    for li, lv in enumerate(levels):
        lm = re.search(r'(?m)^\s+' + re.escape(lv) + r'\s+(?:city|castle)\b', out); assert lm, lv
        cm = re.search(r'capability\s*\{', out[lm.end():]); cs = lm.end() + cm.end()
        depth, i = 1, cs
        while depth:
            c = out[i]; depth += (c == '{') - (c == '}'); i += 1
        close = i - 1
        ind = '                '
        add = ''
        for rc in order:
            d = TRAD[rc]; g, s = d['tag']; cond = 'hidden_resource %s and hidden_resource %s' % (g, s)
            for e in d['effects']: add += ind + e + ' requires ' + cond + nl
            if li >= 1 and d['regiment'] and not (KEEP_POOLS and ('} and ' + cond) in t):
                add += ind + 'recruit_pool "%s" 1 0.1 2 0 requires factions { %s, } and %s' % (d['regiment'], ', '.join(d['owners']), cond) + nl
        line_start = out.rfind('\n', 0, close) + 1
        out = out[:line_start] + add + out[line_start:]
    return t[:m.start()] + out + t[end:], len(levels)
t, n1 = patch_chain(t, 'core_building'); t, n2 = patch_chain(t, 'core_castle_building')
os.makedirs(OUT + '/data', exist_ok=True)
open(OUT + '/data/export_descr_buildings.txt', 'w', encoding='latin-1', newline='').write(t)
_added = list((collections.Counter(t.split(nl)) - base_lines).elements())
open('culture-depth/added-lines-%s.txt' % hashlib.sha256(t.encode('latin-1')).hexdigest()[:8], 'w', encoding='latin-1', newline='\n').write('\n'.join(_added) + '\n')

# ---- nut
reg = {r['region']: r['rc'] for r in csv.DictReader(open(os.path.join(HERE, 'culture-depth', 'rc-live.csv'), encoding='utf-8')) if r['rc']}
def sqs(s): return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
lines = ['local REGION_RC = {']
items = sorted(reg.items());
for i in range(0, len(items), 6): lines.append('    ' + ', '.join('[%s] = %s' % (sqs(k), sqs(v)) for k, v in items[i:i + 6]) + ',')
lines.append('}'); lines.append('local RC = {')
for rc in order:
    d = TRAD[rc]
    words = ', '.join(EFFECT_WORD[e] for e in d['effects'])
    lines.append('    %s = { name = %s, ethos = %s, traditions = %s, effects = %s, regiment = %s, family = %s, desc = %s },' % (rc, sqs(d['name']), sqs(d['ethos']),
        sqs(', '.join(d['traditions'])), sqs(words), sqs(d['regiment'] or ''), sqs(d['family']), sqs(DESC.get(rc, ''))))
lines.append('}')
tmpl = open(os.path.join(HERE, 'culture-depth', 'dlva_culture_depth.template.nut'), encoding='utf-8').read()
nut = tmpl.replace('//@DATA@', '\n'.join(lines))
os.makedirs(OUT + '/game-script/modules', exist_ok=True)
open(OUT + '/game-script/modules/dlva_culture_depth.nut', 'w', encoding='utf-8', newline='\r\n').write(nut)
json.dump({'base': {'/export_descr_buildings.txt': sha(edb_p)}, 'new_files': []}, open(OUT + '/BASE.json', 'w'), indent=1)
open(OUT + '/REPORT.txt', 'w', encoding='utf-8').write('\n'.join(report) + '\n')
print('EDB', sha(edb_p)[:8], '->', sha(OUT + '/data/export_descr_buildings.txt')[:8], 'levels patched', n1 + n2,
      'regiments', sum(1 for d in TRAD.values() if d['regiment']), 'of', len(TRAD), 'regions in nut', len(reg))
