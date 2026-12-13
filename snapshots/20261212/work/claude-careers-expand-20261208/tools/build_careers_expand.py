"""Careers expansion (Claude, 2026-12-08). Ian: "Expand the Careers systems". Edits copies of live EDCT, EDAN, VnVs:
  python build_careers_expand.py <live data dir> <out dir>
 1. A fourth rank on both family paths, reached only through the new offices and titles:
    Path_Governor -> Lord Palatine (Chancellor + a settlement title + a court office, or long able service);
    Path_General  -> Captain-General (Marshal holding the commander's or marshal's office, or great renown).
 2. Two callings that sit beside a lord's main career:
    Path_Courtier: Courtier -> Envoy of the Court -> Grand Chamberlain (life at the capital, diplomacy, court office);
    Path_Crusader: Sworn Champion -> Champion of the Faith -> Defender of the Faith (crusade, jihad, DLVA holy wars,
    pilgrimage), faith-neutral names.
 3. Family tradition: sons of Captains/Stewards and up often follow the father's path; sons of courtiers and
    champions may take up the calling.
 4. A merchant career (agents): Factor -> Merchant Venturer -> Merchant Prince.
 5. Callings draw retainers: courtiers at the capital (chamberlain, herald, translator, bard, astrologer),
    champions (priest, monk, catholic crusader knight)."""
import sys, os, re
D, OUT = sys.argv[1], sys.argv[2]
rd = lambda p: open(os.path.join(D, p), 'rb').read().decode('latin-1')
c = rd('export_descr_character_traits.txt').replace('\r\n', '\n')
a = rd('export_descr_ancillaries.txt').replace('\r\n', '\n')
vp = os.path.join(D, 'text', 'english', 'export_VnVs.txt')
v = open(vp, 'rb').read().decode('utf-16').replace('\r\n', '\n')
if 'Path_Courtier' in c: sys.exit('careers expansion already in EDCT')

LABEL = {'Command': 'Command', 'TroopMorale': 'Troop Morale', 'Law': 'Law', 'Unrest': 'Unrest', 'SiegeDefence': 'Siege Defence',
         'Squalor': 'Squalor', 'Authority': 'Authority', 'Chivalry': 'Chivalry', 'BattleSurgery': 'Battle Surgery',
         'Influence': 'Influence', 'Loyalty': 'Loyalty', 'Piety': 'Piety', 'PersonalSecurity': 'Personal Security',
         'Finance': 'Finance', 'BribeResistance': 'Bribe Resistance'}
def eff_text(effs):
    out = []
    for k, n in effs:
        if k == 'TaxCollection': out.append('%+d%% Tax Collection' % n)
        elif k == 'Construction': out.append('%+d%% Construction Costs' % -n)
        else: out.append('%+d %s' % (n, LABEL[k]))
    return ', '.join(out)

def level(name, thr, effs, gain=True):
    L = ['    Level ' + name, '        Description %s_desc' % name, '        EffectsDescription %s_effects_desc' % name]
    if gain: L.append('        GainMessage %s_gain_desc' % name)
    L += ['        Threshold  %d' % thr, ''] + ['        Effect %s %d' % e for e in effs] + ['']
    return L

TXT = {}  # level -> (title, desc, gain, effs)
# ---- 1. fourth ranks -------------------------------------------------------------------------------
PAL = [('Command', -1), ('Law', 3), ('Unrest', -2), ('SiegeDefence', 3), ('Squalor', -2), ('TaxCollection', 15), ('Construction', 10), ('Authority', 2), ('Chivalry', 1)]
CPG = [('BattleSurgery', 20), ('Command', 3), ('TroopMorale', 2), ('Authority', 2), ('Unrest', 1), ('TaxCollection', -5)]
TXT['Palatine_Career'] = ('Lord Palatine', 'Few officers rise so high. The lord palatine governs with the crown\'s own authority: his seals bind the chancery, his courts judge in the king\'s name, and lesser lords bring their quarrels to his hall.',
                         'The crown has granted its chancellor palatine powers. From this day his justice and his writs carry the full weight of the throne.', PAL)
TXT['Captain_General_Career'] = ('Captain-General', 'The captain-general is the first soldier of the realm. Every host answers to his orders, and veterans who have followed him through many campaigns would follow him anywhere.',
                                 'The crown has named its marshal captain-general of all its hosts. The banners of the realm now march at his command.', CPG)
def add_level(trait, after_level, L):
    global c
    m = re.search(r'(?ms)^Trait %s\n.*?(?=^Trait |^;|\Z)' % trait, c)
    blk = m.group(0)
    if after_level not in blk: sys.exit('level %s not found in %s' % (after_level, trait))
    c = c[:m.start()] + blk.rstrip('\n') + '\n\n' + '\n'.join(L) + '\n' + c[m.end():]
add_level('Path_Governor', 'Chancellor_Career', level('Palatine_Career', 10, PAL))
add_level('Path_General', 'Marshal_Career', level('Captain_General_Career', 14, CPG))

# ---- 2/4. new traits ----------------------------------------------------------------------------------
NEW = {
 'Path_Courtier': ('family', [
   ('DLVA_Courtier_1', 1, [('Influence', 1), ('Loyalty', 1)], 'Courtier', 'He has made the court his home. He knows who has the ruler\'s ear, which envoys are expected, and how a word placed at the right supper can do more than a letter.', 'He has found his place at court and begun to make himself useful to the throne.'),
   ('DLVA_Courtier_2', 3, [('Influence', 2), ('Loyalty', 1), ('PersonalSecurity', 1)], 'Envoy of the Court', 'Trusted with the ruler\'s messages and his secrets, he speaks for the court before foreign lords and rival houses alike.', 'The court now sends him to speak in its name.'),
   ('DLVA_Courtier_3', 6, [('Influence', 3), ('Loyalty', 2), ('Authority', 1), ('PersonalSecurity', 1)], 'Grand Chamberlain', 'He orders the household, guards the doors of the ruler\'s chamber and decides who is admitted. Ambassadors court his favour, and great lords take care not to offend him.', 'He has been named grand chamberlain. No one now reaches the ruler without passing through his hands.')]),
 'Path_Crusader': ('family', [
   ('DLVA_Champion_1', 1, [('TroopMorale', 1), ('Piety', 1)], 'Sworn Champion', 'He has taken a vow to fight for his faith. His men know it, and they march more willingly behind a lord who believes the cause is holy.', 'He has sworn himself to the defence of his faith.'),
   ('DLVA_Champion_2', 3, [('TroopMorale', 2), ('Piety', 2), ('Command', 1)], 'Champion of the Faith', 'He has kept his vow on the field. Clergy bless his banners, and the faithful speak of his deeds in sermons and in songs.', 'His deeds in holy war have made him a champion of the faith.'),
   ('DLVA_Champion_3', 6, [('TroopMorale', 2), ('Piety', 3), ('Command', 1), ('Authority', 1), ('Loyalty', 1)], 'Defender of the Faith', 'Few lords in any generation earn this name. Pilgrims seek his blessing, rulers court his support, and his presence alone puts heart into a wavering army.', 'He is hailed across the lands of his faith as its defender.')]),
 'MerchantCareer': ('merchant', [
   ('DLVA_Merchant_1', 1, [('Finance', 1)], 'Factor', 'He keeps a counting house and agents in more than one market, and his name is good for credit with the local money changers.', 'He has set himself up as a factor with agents of his own.'),
   ('DLVA_Merchant_2', 3, [('Finance', 2), ('BribeResistance', 1)], 'Merchant Venturer', 'He sends caravans and ships into distant markets on his own account. Risk does not frighten him, and his returns have made rivals wary.', 'His ventures abroad have made him a merchant venturer.'),
   ('DLVA_Merchant_3', 6, [('Finance', 3), ('BribeResistance', 2), ('PersonalSecurity', 1)], 'Merchant Prince', 'His house lends to princes and his word moves prices from one coast to the next. Few dare to cross him, and fewer can afford to.', 'He is counted among the merchant princes of his age.')]),
}
NT = ['', ';==== DLVA careers expansion traits (Claude 2026-12-08, work/claude-careers-expand-20261208) ====']
for t, (ch, lvls) in NEW.items():
    NT += [';------------------------------------------', 'Trait ' + t, '    Characters ' + ch, '']
    for (ln, thr, effs, title, desc, gain) in lvls:
        NT += level(ln, thr, effs); TXT[ln] = (title, desc, gain, effs)
i = c.index('\nTrigger ')
c = c[:i].rstrip('\n') + '\n' + '\n'.join(NT) + '\n' + c[i:]

# ---- triggers -------------------------------------------------------------------------------------------
def trig(name, conds, actions, when='CharacterTurnEnd'):
    return ['Trigger ' + name, '    WhenToTest ' + when, '', '    Condition ' + conds[0]] + \
           ['          and ' + x for x in conds[1:]] + [''] + ['    Affects %s  %d  Chance  %d' % x for x in actions] + ['', ';------------------------------------------']
F = 'AgentType = family'
T = ['', ';==== DLVA careers expansion (Claude 2026-12-08, work/claude-careers-expand-20261208) ====', ';------------------------------------------']
# fourth ranks
T += trig('dlva_career_palatine_court', [F, 'Trait Path_Governor = 3', 'EndedInSettlement', 'HasAncType dlva_title', 'HasAncType office', 'RandomPercent < 6'], [('Path_Governor', 4, 100)])
T += trig('dlva_career_palatine_service', [F, 'Trait Path_Governor = 3', 'EndedInSettlement', 'HasAncType dlva_title', 'Trait GoodAdministrator >= 3', 'TimeInRegion > 16', 'RandomPercent < 3'], [('Path_Governor', 4, 100)])
T += trig('dlva_career_captain_general_commander', [F, 'Trait Path_General = 3', 'HasAncType dlva_office_commander', 'Trait CommandExperience >= 6', 'RandomPercent < 8'], [('Path_General', 4, 100)])
T += trig('dlva_career_captain_general_marshal', [F, 'Trait Path_General = 3', 'HasAncType dlva_office_marshal', 'Trait CommandExperience >= 6', 'RandomPercent < 5'], [('Path_General', 4, 100)])
T += trig('dlva_career_captain_general_renown', [F, 'Trait Path_General = 3', 'Trait CommandExperience >= 8', 'Trait GoodCommander >= 3', 'RandomPercent < 3'], [('Path_General', 4, 100)])
# family tradition (joins the aptitude-then-location chain; Student school stays first for the player)
base = [F, 'Trait Path_Career_Chosen < 1', 'Trait Student < 1', 'CharacterAge >= 16']
T += trig('dlva_career_tradition_soldier', base + ['FatherTrait Path_General >= 2', 'RandomPercent < 35'],
          [('Path_General', 3, 100), ('Path_Career_Chosen', 1, 100), ('FormerMilitaryEducation', 1, 100), ('MilitaryGraduate', 1, 100)])
T += trig('dlva_career_tradition_governor', base + ['FatherTrait Path_Governor >= 2', 'FatherTrait Path_General < 1', 'RandomPercent < 35'],
          [('Path_Governor', 1, 100), ('Path_Career_Chosen', 1, 100), ('FormerCivilianEducation', 1, 100)])
T += trig('dlva_career_tradition_courtier', [F, 'Trait Path_Courtier < 1', 'FatherTrait Path_Courtier >= 2'], [('Path_Courtier', 1, 25)], 'CharacterComesOfAge')
T += trig('dlva_career_tradition_champion', [F, 'Trait Path_Crusader < 1', 'FatherTrait Path_Crusader >= 2'], [('Path_Crusader', 1, 25)], 'CharacterComesOfAge')
# courtier
nl = 'not IsFactionLeader'; cap = ['EndedInSettlement', 'DistanceCapital < 2']
T += trig('dlva_career_courtier_heir', [F, nl, 'IsFactionHeir', 'Trait Path_Courtier < 1', 'CharacterAge >= 16'] + cap + ['RandomPercent < 20'], [('Path_Courtier', 1, 100)])
T += trig('dlva_career_courtier_capital', [F, nl, 'Trait Path_Courtier < 1', 'CharacterAge >= 18'] + cap + ['TimeInRegion > 4', 'RandomPercent < 6'], [('Path_Courtier', 1, 100)])
T += trig('dlva_career_courtier_diplomacy', [F, nl, 'Trait Path_Courtier < 1', 'CharacterAge >= 18', 'Trait GoodDiplomacy >= 1', 'RandomPercent < 10'], [('Path_Courtier', 1, 100)])
T += trig('dlva_career_courtier_office', [F, nl, 'Trait Path_Courtier < 1', 'HasAncType office', 'RandomPercent < 30'], [('Path_Courtier', 1, 100)])
T += trig('dlva_career_envoy_diplomacy', [F, 'Trait Path_Courtier = 1', 'Trait GoodDiplomacy >= 2', 'RandomPercent < 12'], [('Path_Courtier', 2, 100)])
T += trig('dlva_career_envoy_years', [F, 'Trait Path_Courtier = 1'] + cap + ['TimeInRegion > 12', 'RandomPercent < 6'], [('Path_Courtier', 2, 100)])
T += trig('dlva_career_chamberlain_office', [F, 'Trait Path_Courtier = 2', 'HasAncType office', 'RandomPercent < 8'], [('Path_Courtier', 3, 100)])
T += trig('dlva_career_chamberlain_diplomacy', [F, 'Trait Path_Courtier = 2', 'Trait GoodDiplomacy >= 3', 'RandomPercent < 6'], [('Path_Courtier', 3, 100)])
# champion of the faith
for src in ('CrusaderHistory', 'JihadHistory', 'DLVA_HolyWarrior', 'DLVA_Pilgrim'):
    T += trig('dlva_career_champion_' + src.lower(), [F, 'Trait Path_Crusader < 1', 'Trait %s >= 1' % src, 'RandomPercent < 20'], [('Path_Crusader', 1, 100)])
for src in ('CrusaderHistory', 'JihadHistory'):
    T += trig('dlva_career_champion2_' + src.lower(), [F, 'Trait Path_Crusader = 1', 'Trait %s >= 2' % src, 'RandomPercent < 15'], [('Path_Crusader', 2, 100)])
    T += trig('dlva_career_defender_' + src.lower(), [F, 'Trait Path_Crusader = 2', 'Trait %s >= 3' % src, 'RandomPercent < 10'], [('Path_Crusader', 3, 100)])
T += trig('dlva_career_champion2_holyvictor', [F, 'Trait Path_Crusader = 1', 'Trait DLVA_HolyVictor >= 1', 'RandomPercent < 15'], [('Path_Crusader', 2, 100)])
T += trig('dlva_career_defender_holyvictor', [F, 'Trait Path_Crusader = 2', 'Trait DLVA_HolyVictor >= 1', 'Trait CommandExperience >= 6', 'RandomPercent < 6'], [('Path_Crusader', 3, 100)])
# merchant
M = 'AgentType = merchant'
T += trig('dlva_merchant_factor_skill', [M, 'Trait MerchantCareer < 1', 'Trait GoodMerchant >= 1'], [('MerchantCareer', 1, 100)])
T += trig('dlva_merchant_factor_years', [M, 'Trait MerchantCareer < 1', 'Trait MerchantTurnsAlive >= 2'], [('MerchantCareer', 1, 100)])
T += trig('dlva_merchant_venturer_skill', [M, 'Trait MerchantCareer = 1', 'Trait GoodMerchant >= 2', 'RandomPercent < 10'], [('MerchantCareer', 2, 100)])
T += trig('dlva_merchant_venturer_years', [M, 'Trait MerchantCareer = 1', 'Trait MerchantTurnsAlive >= 3', 'RandomPercent < 5'], [('MerchantCareer', 2, 100)])
T += trig('dlva_merchant_prince', [M, 'Trait MerchantCareer = 2', 'Trait GoodMerchant >= 3', 'RandomPercent < 8'], [('MerchantCareer', 3, 100)])
traits = set(re.findall(r'(?m)^Trait\s+(\S+)', c))
used = set(re.findall(r'Trait (\w+) [<>=]', '\n'.join(T))) | set(re.findall(r'FatherTrait (\w+)', '\n'.join(T))) | set(re.findall(r'Affects (\w+)', '\n'.join(T)))
if used - traits: sys.exit('undefined traits: %s' % sorted(used - traits))
c = c.rstrip('\n') + '\n' + '\n'.join(T) + '\n'

# ---- EDAN: callings draw retainers ----------------------------------------------------------------------
anc = set(re.findall(r'(?m)^Ancillary\s+(\S+)', a))
CRT = ['chamberlain', 'herald', 'translator', 'bard', 'astrologer']
CHP = [('priest', None), ('monk', None), ('knight_crusader', 'catholic')]
miss = [x for x in CRT + [y for y, _ in CHP] if x not in anc]
if miss: sys.exit('missing ancillaries: %s' % miss)
E = ['', ';==== DLVA calling retainers (Claude 2026-12-08, work/claude-careers-expand-20261208) ====', ';------------------------------------------']
for x in CRT:
    E += ['Trigger dlva_calling_courtier_' + x, 'WhenToTest CharacterTurnEnd', '    Condition AgentType = family', '          and Trait Path_Courtier >= 2',
          '          and EndedInSettlement', '          and DistanceCapital < 2', '          and RandomPercent < 3', '    AcquireAncillary %s chance  10' % x, '']
for x, rel in CHP:
    E += ['Trigger dlva_calling_champion_' + x, 'WhenToTest CharacterTurnEnd', '    Condition AgentType = family', '          and Trait Path_Crusader >= 2'] + \
         (['          and CharacterReligion ' + rel] if rel else []) + ['          and RandomPercent < 3', '    AcquireAncillary %s chance  10' % x, '']
a = a.rstrip('\n') + '\n' + '\n'.join(E) + '\n'

# ---- VnVs ----------------------------------------------------------------------------------------------
V = []
for ln, (title, desc, gain, effs) in TXT.items():
    if '{%s}' % ln in v: sys.exit('VnVs key exists: ' + ln)
    V += ['{%s}\t%s' % (ln, title), '{%s_desc}\t%s' % (ln, desc), '{%s_effects_desc}\t%s' % (ln, eff_text(effs)), '{%s_gain_desc}\t%s' % (ln, gain)]
v = v.rstrip('\n') + '\n' + '\n'.join(V) + '\n'

os.makedirs(os.path.join(OUT, 'text', 'english'), exist_ok=True)
open(os.path.join(OUT, 'export_descr_character_traits.txt'), 'wb').write(c.replace('\n', '\r\n').encode('latin-1'))
open(os.path.join(OUT, 'export_descr_ancillaries.txt'), 'wb').write(a.replace('\n', '\r\n').encode('latin-1'))
open(os.path.join(OUT, 'text', 'english', 'export_VnVs.txt'), 'wb').write(b'\xff\xfe' + v.replace('\n', '\r\n').encode('utf-16-le'))
print('careers expansion: 2 ranks, 3 traits, EDCT +%d triggers, EDAN +%d, VnVs +%d keys' % (sum(1 for x in T if x.startswith('Trigger')), len(CRT) + len(CHP), len(V)))
