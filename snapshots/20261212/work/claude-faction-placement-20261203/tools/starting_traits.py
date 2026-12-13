"""Give every descr_strat character a starting `traits` line.
usage: starting_traits.py LIVE_DATA STRAT_IN STRAT_OUT REPORT
Values are trait POINTS (descr_strat semantics), checked against live EDCT thresholds.
Leaves the life-course/career traits (TurnsAlive, CharacterAges, PresentAtGameStart, Path_*, Retired...) to their triggers.
Curated 1180 figures get hand-picked traits; everyone else gets role/age/culture defaults, deterministic per character."""
import re, sys, hashlib, collections
LIVE, SIN, SOUT, REP = sys.argv[1:5]

# ---- live EDCT: trait -> (characters, thresholds, antitraits)
t = open(LIVE + '/export_descr_character_traits.txt', encoding='latin-1').read()
EDCT = {}
for b in re.finditer(r'^Trait\s+(\S+)(.*?)(?=^Trait\s|^Trigger\s|\Z)', t, re.M | re.S):
    body = b.group(2)
    ch = re.search(r'^\s*Characters\s+(.*)$', body, re.M)
    anti = re.search(r'^\s*AntiTraits\s+(.*)$', body, re.M)
    EDCT[b.group(1)] = (ch.group(1).strip() if ch else '', [int(x) for x in re.findall(r'Threshold\s+(\d+)', body)],
                        [a.strip() for a in anti.group(1).split(',')] if anti else [])
# ---- cultures
sm = open(LIVE + '/descr_sm_factions.txt', encoding='latin-1').read()
CULT = dict(re.findall(r'^faction\s+(\S+)\s*\n\s*culture\s+(\S+)', sm, re.M))

STEPPE = {'cumans', 'qara_khitai', 'khwarezm', 'sultan_shah', 'volga_bulgaria', 'alania', 'mordvins', 'perm'}
CRUSADER = {'jerusalem', 'antioch', 'tripoli'}
JIHAD = {'ayyubids', 'zengids_aleppo', 'zengids_mosul', 'sinjar', 'almohads', 'abbasids'}

# ---- curated 1180 figures: (faction, name) -> traits (points). Leader/heir/starters are added automatically.
C = {
 ('byzantine_empire', 'Manouil Komnenos'): 'GoodCommander 8, Intelligent 2, TourneyKnight 6, GoodDiplomacy 8, Energetic 4, Cultured 3, ExpensiveTastes 4',
 ('byzantine_empire', 'Renier Monferratos'): 'Handsome 4, TourneyKnight 1',
 ('ayyubids', 'Salah_ad-Din'): 'GoodCommander 16, NaturalMilitarySkill 3, BattleChivalry 10, StrategyChivalry 8, PublicFaith 16, Generous 8, VictorVirtue 10, Intelligent 2, JihadHistory 9',
 ('jerusalem', 'Baldwin of_Jerusalem'): 'GoodCommander 4, Brave 16, BattleChivalry 3, PublicFaith 8, VictorVirtue 5, CrusaderHistory 3, StrickenSerious 1',
 ('england', 'Henry Plantagenet'): 'GoodCommander 8, Energetic 16, GoodAdministrator 18, Just 8, PoliticsSkill 10, Intelligent 2, VictorVirtue 5, Anger 8',
 ('england', 'Henry the_Young_King'): 'TourneyKnight 12, Generous 16, ExpensiveTastes 8, Handsome 8, GoodCommander 2',
 ('flanders', 'Philippe of_Alsace'): 'GoodCommander 4, GoodAdministrator 9, PublicFaith 8, CrusaderHistory 3, TourneyKnight 6',
 ('france', 'Louis the_Young'): 'PublicFaith 32, StrategyChivalry 4, BadCommander 2, CrusaderHistory 3, KindRuler 6',
 ('holy_roman_empire', 'Friedrich Barbarossa'): 'GoodCommander 16, NaturalMilitarySkill 3, Energetic 8, VictorVirtue 10, StrategyDread 2, Brave 8, PoliticsSkill 10, GoodSiegeAttacker 2',
 ('hungary', 'Bela Arpad'): 'GoodAdministrator 18, Intelligent 2, GoodCommander 4, GoodDiplomacy 4, Cultured 1',
 ('ireland', 'Ruaidhri Ua_Conchobhair'): 'GoodCommander 2, PoliticsSkill 5, GoodAmbusher 2',
 ('kyiv', 'Svyatoslav Vsevolodovich'): 'GoodCommander 4, PoliticsSkill 5',
 ('khwarezm', 'Tekish Khwarazmshah'): 'GoodCommander 8, Energetic 4, StrategyDread 2, GoodCavalryGeneral 3',
 ('lithuania', 'Algimantas'): 'GoodCommander 4, Intelligent 1, Drink 4, Bloodthirsty 8, GoodAmbusher 2',
 ('almohads', 'Yusuf ibn_Abd_al-Mumin'): 'Intelligent 4, PublicFaith 8, GoodAdministrator 9, Cultured 3, MathematicsSkill 4',
 ('almohads', 'Yaqub ibn_Yusuf'): 'GoodCommander 8, NaturalMilitarySkill 2, PublicFaith 8, Just 8, GoodBuilder 4',
 ('norway', 'Magnus Erlingsson'): 'GoodCommander 2, PublicFaith 8',
 ('papal_states', 'Alexander_III'): 'IAmPope 1, Intelligent 4, PoliticsSkill 15, PublicFaith 32, Austere 8, InspiringSpeaker 8',
 ('persians', 'Muhammad Jahan_Pahlavan'): 'GoodCommander 4, PoliticsSkill 10, GoodAdministrator 9',
 ('poland', 'Kazimierz the_Just'): 'Just 16, StrategyChivalry 4, PublicFaith 8, KindRuler 6',
 ('portugal', 'Afonso Henriques'): 'GoodCommander 16, NaturalMilitarySkill 4, VictorVirtue 15, Brave 16, PublicFaith 8, CrusaderHistory 9',
 ('portugal', 'Sancho of_Portugal'): 'GoodAdministrator 9, GoodCommander 4, GoodBuilder 4',
 ('novgorod', 'Mstislav Rostislavich'): 'Brave 8, GoodCommander 4',
 ('scotland', 'William Dunkeld'): 'Brave 4, GoodCommander 2, StrategyChivalry 2, Anger 4',
 ('scotland', 'David Dunkeld'): 'BattleChivalry 3, TourneyKnight 3',
 ('sicily', 'Guglielmo of_Hauteville'): 'StrategyChivalry 8, Generous 8, GoodAdministrator 9, PublicFaith 8, GoodBuilder 8',
 ('castile', 'Alfonso of_Castile'): 'GoodCommander 4, Energetic 4, PublicFaith 8',
 ('georgia', 'Giorgi Bagrationi'): 'GoodCommander 8, Energetic 4, GoodAdministrator 3, VictorVirtue 5',
 ('rum', 'Kilij Arslan'): 'GoodCommander 8, VictorVirtue 10, PoliticsSkill 10, Intelligent 2, GoodAmbusher 4',
 ('venice', 'Orio Mastropiero'): 'GoodAdministrator 18, Intelligent 2, PoliticsSkill 15, Austere 4, GoodDefender 2',
 ('vladimir', 'Vsevolod Yurevich'): 'Energetic 4, GoodCommander 4, PoliticsSkill 5, Fertile 4',
 ('wales', 'Rhys ap_Gruffydd'): 'GoodCommander 8, GoodAmbusher 4, PoliticsSkill 10, Generous 8, Cultured 1',
 ('leon', 'Fernando of_Leon'): 'GoodCommander 4, Generous 8, CrusaderHistory 3',
 ('navarre', 'Sancho the_Wise'): 'Intelligent 4, Just 8, GoodAdministrator 9, InspiringSpeaker 4',
 ('aragon', 'Alfonso of_Aragon'): 'GoodAdministrator 3, Intelligent 1, Cultured 3, StrategyChivalry 2',
 ('cilicia', 'Levon Rubenian'): 'GoodCommander 4, Intelligent 2, PoliticsSkill 5, Energetic 4',
 ('cumans', 'Konchak Otrokovich'): 'GoodCommander 8, GoodAmbusher 4, BattleDread 3, EasternWarlord 1',
 ('denmark', 'Valdemar Estridsen'): 'GoodCommander 8, VictorVirtue 5, StrategyChivalry 2, PublicFaith 8, GoodBuilder 4',
 ('denmark', 'Knud Estridsen'): 'PublicFaith 4, Intelligent 1',
 ('sweden', 'Knut Eriksson'): 'GoodCommander 2, GoodAdministrator 3',
 ('serbia', 'Stefan Nemanja'): 'GoodCommander 8, PoliticsSkill 10, PublicFaith 16',
 ('bosnia', 'Kulin Ban'): 'GoodAdministrator 18, Just 8, Generous 4, GoodTrader 2',
 ('brittany', 'Geoffroy Plantagenet'): 'TourneyKnight 6, StrategyDread 2, PoliticsSkill 5, Liar 4',
 ('toulouse', 'Raimon of_Saint-Gilles'): 'GoodCommander 4, PoliticsSkill 5',
 ('abbasids', 'an-Nasir'): 'PoliticsSkill 10, Intelligent 2, Energetic 4, Paranoia 4',
 ('zengids_aleppo', 'as-Salih_Ismail'): 'PublicFaith 4, StrickenSerious 1',
 ('tripoli', 'Raymond of_Tripoli'): 'GoodCommander 4, Intelligent 2, PoliticsSkill 10, CrusaderHistory 3',
 ('antioch', 'Bohemond the_Stammerer'): 'GoodCommander 2, StrategyDread 1, Girls 8',
 ('ghurids', 'Ghiyath_al-Din ibn_Sam'): 'GoodAdministrator 9, Generous 8, GoodBuilder 8',
 ('ghurids', 'Muizz_al-Din ibn_Sam'): 'GoodCommander 8, NaturalMilitarySkill 2, Energetic 8, GoodCavalryGeneral 3',
 ('halych', 'Yaroslav Osmomysl'): 'Intelligent 4, GoodAdministrator 9, Girls 4',
 ('volhynia', 'Roman Mstislavich'): 'GoodCommander 4, Energetic 8, StrategyDread 2',
 ('champagne', 'Henri of_Champagne'): 'Generous 16, StrategyChivalry 4, PublicFaith 4, CrusaderHistory 3',
 ('savoy', 'Humbert of_Savoy'): 'PublicFaith 16',
 ('montferrat', 'Guglielmo of_Monferrato'): 'GoodCommander 4, CrusaderHistory 3',
 ('montferrat', 'Corrado of_Monferrato'): 'GoodCommander 8, Brave 8, PoliticsSkill 10, Energetic 4',
 ('austria', 'Leopold von_Babenberg'): 'GoodCommander 2, PublicFaith 4',
 ('hainaut', 'Baudouin of_Hainaut'): 'GoodCommander 4, TourneyKnight 12',
 ('zagwe', 'Lalibela Zagwe'): 'PublicFaith 16, TouchedByTheGods 4',
 ('soso', 'Sumaoro Kante'): 'GoodCommander 4, StrategyDread 4, Bloodthirsty 4, Superstitious 4',
 ('mayapan', 'Hunac_Ceel Cauich'): 'GoodCommander 4, StrategyDread 2, Liar 4',
 ('estonians', 'Lembitu of_Lehola'): 'GoodCommander 4, GoodAmbusher 2, Brave 4',
 ('berbers', 'Ishaq ibn_Ghaniya'): 'GoodCommander 4, GoodAdministrator 3',
 ('fezzan', 'Qaraqush al-Taqawi'): 'GoodCommander 4, StrategyDread 2',
 ('iceland', 'Jon Loftsson'): 'Intelligent 2, PoliticsSkill 10, Cultured 3',
 ('qara_khitai', 'Zhilugu Yelu'): 'Drink 8, ExpensiveTastes 4',
 ('zengids_mosul', 'Ghazi Sayf_ad-Din'): 'GoodCommander 2',
 ('ireland', 'Conchobhar Maenmaige'): 'GoodCommander 2',
 ('smolensk', 'Davyd Rostislavich'): 'GoodCommander 4, PoliticsSkill 5',
 ('chernihiv', 'Yaroslav Vsevolodovich'): 'GoodCommander 2',
 ('lombard_league', 'Obizzo Estense'): 'PoliticsSkill 5, GoodAdministrator 3',
 ('genoa', 'Simone Doria'): 'GoodAdministrator 3, GoodTrader 2',
 ('shirvan', 'Akhsitan Shirvanshah'): 'Cultured 3, GoodAdministrator 3',
 ('ahlatshahs', 'Sokmen Shah-Armen'): 'GoodAdministrator 3, GoodBuilder 4',
}
DROP = {'TurnsAlive', 'CharacterAges', 'PresentAtGameStart', 'Immobile', 'Fallen_to_Illness'}

def h(*k):
    return int(hashlib.md5('|'.join(map(str, k)).encode()).hexdigest()[:8], 16)

PERS = [('Intelligent', 1), ('Energetic', 2), ('Brave', 2), ('Drink', 4), ('Austere', 4), ('PublicFaith', 4), ('Generous', 4),
        ('Miserly', 4), ('BattleChivalry', 1), ('BattleDread', 1), ('StrategyChivalry', 1), ('StrategyDread', 1), ('Just', 4),
        ('Pragmatic', 4), ('Upright', 2), ('Anger', 4), ('Girls', 4), ('Handsome', 4), ('Disciplinarian', 2), ('Loyal', 2),
        ('GoodDefender', 2), ('GoodAttacker', 2), ('Gregarious', 4), ('Superstitious', 4)]

def anti_ok(tr, have):
    a = set(EDCT[tr][2])
    return not any(x in a or tr in EDCT[x][2] for x in have)

def generic(fac, name, kind, age, role, idx):
    out = collections.OrderedDict()
    k = h(fac, name, idx)
    young = age < 16
    if kind == 'named character' or role:
        if not young:
            r = k % 100
            out['GoodCommander'] = 4 if r < 25 else 2
            if (k >> 7) % 10 == 0: out['NaturalMilitarySkill'] = 1
            if age >= 40 and (k >> 11) % 2 == 0: out['GoodAdministrator'] = 3
        npers = 2
    else:  # generic captain
        r = k % 100
        if r < 35: out['GoodCommander'] = 2
        elif r < 45: out['BadCommander'] = 2
        npers = 1 if (k >> 9) % 2 == 0 else 0
    if fac in STEPPE and not young:
        out['GoodAmbusher'] = 1
        if (k >> 13) % 2 == 0: out['GoodCavalryGeneral'] = 3
    if fac in CRUSADER and kind == 'named character' and not young and (k >> 15) % 2 == 0: out['CrusaderHistory'] = 3
    if fac in JIHAD and kind == 'named character' and not young and (k >> 15) % 3 == 0: out['JihadHistory'] = 3
    s = k >> 17
    for _ in range(npers):
        tr, v = PERS[s % len(PERS)]; s //= len(PERS)
        if tr not in out and anti_ok(tr, out): out[tr] = v
    return out

def parse(spec):
    o = collections.OrderedDict()
    for p in spec.split(','):
        p = p.strip()
        if p:
            n, v = p.split(); o[n] = int(v)
    return o

ls = open(SIN, encoding='latin-1').read().split('\n')
out = []; fac = None; stats = collections.Counter(); used = set(); errs = []; rep = []
i = 0
for idx, l in enumerate(ls):
    m = re.match(r'faction\s+(\w+)', l)
    if m: fac = m.group(1)
    out.append(l)
    m = re.match(r'\s*character\s+(?:sub_faction\s+\w+\s*,\s*)?([^,]+),\s*(named character|general)\s*,\s*(?:male|female)\s*,(.*)$', l)
    if not m: continue
    if idx + 1 < len(ls) and ls[idx + 1].strip().startswith('traits'):
        stats['already'] += 1; continue
    name, kind, rest = m.group(1).strip(), m.group(2), m.group(3)
    role = 'leader' if re.search(r'\bleader\b', rest) else 'heir' if re.search(r'\bheir\b', rest) else ''
    age = int(re.search(r'age\s+(\d+)', rest).group(1))
    if (fac, name) in C:
        tr = parse(C[(fac, name)]); used.add((fac, name)); stats['curated'] += 1
    else:
        tr = generic(fac, name, kind, age, role, idx); stats['generic_' + kind] += 1
    pre = collections.OrderedDict()
    if role == 'leader': pre['Factionleader'] = 1
    if role == 'heir': pre['Factionheir'] = 1
    pre.update(tr)
    pre['LoyaltyStarter'] = 1; pre['ReligionStarter'] = 1
    for n in list(pre):
        if n in DROP: del pre[n]; continue
        if n not in EDCT: errs.append(f'{fac}/{name}: unknown trait {n}'); del pre[n]; continue
        chars = EDCT[n][0]
        if 'family' not in chars and 'all' not in chars: errs.append(f'{fac}/{name}: {n} not family ({chars})')
    for a in list(pre):
        for b in list(pre):
            if a < b and a in pre and b in pre and (b in EDCT[a][2] or a in EDCT[b][2]): errs.append(f'{fac}/{name}: anti {a}/{b}')
    line = 'traits ' + ' , '.join(f'{n} {v}' for n, v in pre.items())
    out.append(line); stats['lines'] += 1
    for n in pre: stats['t:' + n] += 1
    rep.append(f'{fac}|{name}|{kind}|{role}|{age}|{line[7:]}')
miss = [k for k in C if k not in used]
open(SOUT, 'w', encoding='latin-1', newline='').write('\n'.join(out))
with open(REP, 'w', encoding='utf-8') as f:
    f.write('\n'.join(rep) + '\n')
print(dict((k, v) for k, v in stats.items() if not k.startswith('t:')))
print('trait use:', sorted(((v, k[2:]) for k, v in stats.items() if k.startswith('t:')), reverse=True))
print('curated not found:', miss)
print('errors:', len(errs)); [print(' ', e) for e in errs[:40]]
