"""DLVA careers v2 (Claude, 2026-12-04). Rebuilds from whatever is live:
  python patch_careers.py <live data dir> <out dir>

DLV's career system (Zapppa's Student addon) is kept; these are the changes:
  1. Every lord gets a career, AI included. DLV only assigned careers to the player's lords
     (CharacterIsLocal / FactionIsLocal), so AI generals could never take the Path_General-gated
     knighthood promotions or career perks. The player's school system and adoption rules are untouched.
  2. Careers follow aptitude, not where a lord stood on turn one: a proven soldier becomes a General,
     a proven administrator a Governor; only lords with neither fall back to location
     (a year in a castle -> General, a year in a city -> Governor, keeps to the field -> General over time). This replaces Activate_Career1-3.
  3. Softer, non-moral base effects: Governor -1 Command (was -3), no more +-4 Piety/Chivalry.
  4. Careers grow: General -> Captain of the Host -> Marshal (battles, years on campaign);
     Governor -> Steward -> Chancellor (years governing, administrative skill). Promotions announce.
  5. Careers can change: a governor proven in the field may turn soldier; a General who retires
     (Retired General, from the aging pass) becomes a Governor.
"""
import sys, os, re

MARK = ';==== DLVA careers v2 (Claude 2026-12-04) ===='
F = 'AgentType = family'

def fail(m): sys.exit('ANCHOR FAILED: ' + m)

def trig(name, conds, affects, when='CharacterTurnEnd'):
    L = [';------------------------------------------', 'Trigger ' + name, '    WhenToTest ' + when, '']
    L.append('    Condition ' + conds[0])
    L += ['          and ' + c for c in conds[1:]]
    L.append('')
    L += ['    Affects %s  %d  Chance  100' % a for a in affects]
    L.append('')
    return L

def trait(name, levels):
    L = ['Trait ' + name, '    Characters family', '']
    for lv, thr, gain, eff in levels:
        L += ['    Level ' + lv, '        Description %s_desc' % lv, '        EffectsDescription %s_effects_desc' % lv]
        if gain: L.append('        GainMessage %s_gain_desc' % lv)
        L += ['        Threshold  %d' % thr, '']
        L += ['        Effect %s %d' % kv for kv in eff]
        L.append('')
    return L

GOV = [
    ('Governor1', 1, False, [('Command', -1), ('TroopMorale', -1), ('Law', 2), ('Unrest', -1), ('SiegeDefence', 2), ('Squalor', -1), ('Chivalry', 1)]),
    ('Steward_Career', 3, True, [('Command', -1), ('TroopMorale', -1), ('Law', 2), ('Unrest', -1), ('SiegeDefence', 2), ('Squalor', -1), ('TaxCollection', 5), ('Chivalry', 1)]),
    ('Chancellor_Career', 6, True, [('Command', -1), ('Law', 3), ('Unrest', -2), ('SiegeDefence', 3), ('Squalor', -1), ('TaxCollection', 10), ('Construction', 5), ('Authority', 1), ('Chivalry', 1)]),
]
GEN = [
    ('General1', 3, False, [('BattleSurgery', 10), ('Command', 1), ('TroopMorale', 1), ('Unrest', 1), ('Squalor', 1), ('TaxCollection', -5), ('Construction', -5)]),
    ('Captain_Of_Host', 6, True, [('BattleSurgery', 10), ('Command', 2), ('TroopMorale', 1), ('Unrest', 1), ('TaxCollection', -5), ('Construction', -5)]),
    ('Marshal_Career', 10, True, [('BattleSurgery', 15), ('Command', 2), ('TroopMorale', 2), ('Authority', 1), ('Unrest', 1), ('TaxCollection', -5)]),
]

def assign_chain():
    """Replaces Activate_Career1-3. Sequential: each trigger sets Path_Career_Chosen, so later ones skip."""
    base = [F, 'Trait Path_Career_Chosen < 1', 'Trait Student < 1', 'CharacterAge >= 16']
    gen = [('Path_General', 3), ('Path_Career_Chosen', 1), ('FormerMilitaryEducation', 1)]
    gov = [('Path_Governor', 1), ('Path_Career_Chosen', 1), ('FormerCivilianEducation', 1)]
    L = [';------------------------------------------',
         '; DLVA careers v2: every lord without a career (AI included; the player\'s sons still go',
         '; through school, adoptees through Zapppa\'s rules) takes one by aptitude, then by location.']
    for i, c in enumerate(['Trait CommandExperience >= 4', 'Trait NaturalMilitarySkill > 1', 'Trait GoodCommander > 2',
                           'Trait TacticalSkill > 1', 'Trait GoodAttacker > 3'], 1):
        L += trig('Activate_Career_soldier%d' % i, base + [c], gen)
    for i, c in enumerate(['Trait GoodAdministrator > 1', 'Trait GoodTrader > 1', 'Trait GoodBuilder > 1',
                           'Trait GoodTaxman > 0'], 1):
        L += trig('Activate_Career_steward%d' % i, base + [c], gov)
    # Location only decides once he has settled: a full year (4 turns) in the same city or castle,
    # so the player has time to move a would-be governor into a city. A lord who keeps to the field
    # drifts into soldiering, about 10% a turn.
    L += trig('Activate_Career_castle', base + ['EndedInSettlement', 'SettlementType castle', 'TimeInRegion > 3'], gen)
    L += trig('Activate_Career_city', base + ['EndedInSettlement', 'SettlementType city', 'TimeInRegion > 3'], gov)
    L += trig('Activate_Career_field', base + ['not EndedInSettlement', 'RandomPercent < 10'], gen)
    return L

def growth():
    L = ['', '', MARK, '; Career growth, career change, and retirement into government.']
    L += trig('dlva_career_captain', [F, 'Trait Path_General = 1', 'Trait CommandExperience >= 4', 'RandomPercent < 20'], [('Path_General', 3)])
    L += trig('dlva_career_marshal_battles', [F, 'Trait Path_General = 2', 'Trait CommandExperience >= 6', 'RandomPercent < 15'], [('Path_General', 4)])
    L += trig('dlva_career_marshal_years', [F, 'Trait Path_General = 2', 'Trait CommandExperience < 6', 'Trait TurnsCampaigning >= 7', 'RandomPercent < 10'], [('Path_General', 4)])
    L += trig('dlva_career_steward_years', [F, 'Trait Path_Governor = 1', 'EndedInSettlement', 'TimeInRegion > 8', 'RandomPercent < 8'], [('Path_Governor', 2)])
    L += trig('dlva_career_steward_skill', [F, 'Trait Path_Governor = 1', 'EndedInSettlement', 'TimeInRegion <= 8', 'Trait GoodAdministrator >= 2', 'RandomPercent < 10'], [('Path_Governor', 2)])
    L += trig('dlva_career_chancellor_skill', [F, 'Trait Path_Governor = 2', 'EndedInSettlement', 'Trait GoodAdministrator >= 3', 'RandomPercent < 10'], [('Path_Governor', 3)])
    L += trig('dlva_career_chancellor_years', [F, 'Trait Path_Governor = 2', 'EndedInSettlement', 'Trait GoodAdministrator < 3', 'TimeInRegion > 20', 'RandomPercent < 6'], [('Path_Governor', 3)])
    # a junior governor who keeps proving himself in the field turns soldier
    L += trig('dlva_career_governor_turns_soldier', [F, 'Trait Path_Governor = 1', 'Trait Path_General < 1', 'not EndedInSettlement',
                                                     'Trait CommandExperience >= 4', 'Trait TurnsCampaigning >= 4', 'RandomPercent < 4'],
              [('Path_Governor', -999), ('Path_General', 3)])
    # a General who retires (aging pass) takes up government
    L += trig('dlva_career_retired_general_governs', [F, 'Trait Retired = 1', 'Trait Path_General >= 1'],
              [('Path_General', -999), ('Path_Governor', 1)])
    L.append('')
    return L

def patch(t):
    if MARK in t: fail('already applied')
    s = t.find('Trait Path_Governor\r\n'); e = t.find('Trait Path_Career_Chosen\r\n', s)
    if s < 0 or e < 0 or t.find('Trait Path_General\r\n', s) > e: fail('Path trait blocks')
    t = t[:s] + '\r\n'.join(trait('Path_Governor', GOV) + trait('Path_General', GEN)) + '\r\n' + t[e:]
    s = t.find('Trigger Activate_Career1\r\n'); e = t.find(";--------------------------- Zapppa's Triggers", s)
    if s < 0 or e < 0: fail('Activate_Career block')
    old = t[s:e]
    if old.count('Trigger ') != 3: fail('Activate_Career block has %d triggers' % old.count('Trigger '))
    t = t[:s] + '\r\n'.join(assign_chain()) + '\r\n' + t[e:]
    return t.rstrip('\r\n') + '\r\n' + '\r\n'.join(growth()) + '\r\n'

TEXT_SET = {
    'Governor1_desc': 'Raised to the pen and the counting-house rather than the saddle, this man is at his best running a city or a castle. Soldiers follow him without much enthusiasm.',
    'Governor1_effects_desc': '-1 Command, -1 Troop Morale, +2 Law, -1 Unrest, +2 Siege Defence, -1 Squalor, +1 Chivalry',
    'General1_desc': 'From boyhood this man was raised for war, squire to a captain and then to a general. He knows the camp better than the counting-house.',
    'General1_effects_desc': '+1 Command, +1 Troop Morale, +10 Battle Surgery, +1 Unrest, +1 Squalor, -5% Tax Collection, -5% Construction',
}
TEXT_ADD = {
    'Steward_Career': 'Steward',
    'Steward_Career_desc': 'Years of patient government have made him a steward the realm can rely on.',
    'Steward_Career_effects_desc': '-1 Command, -1 Troop Morale, +2 Law, -1 Unrest, +2 Siege Defence, -1 Squalor, +5% Tax Collection, +1 Chivalry',
    'Steward_Career_gain_desc': 'A career governor has proven himself and is now a trusted steward of the realm.',
    'Chancellor_Career': 'Chancellor',
    'Chancellor_Career_desc': 'Among the ablest administrators of his age, he could run a kingdom as easily as a city.',
    'Chancellor_Career_effects_desc': '-1 Command, +3 Law, -2 Unrest, +3 Siege Defence, -1 Squalor, +10% Tax Collection, cheaper construction, +1 Authority, +1 Chivalry',
    'Chancellor_Career_gain_desc': 'A steward of long service has risen to the rank of chancellor.',
    'Captain_Of_Host': 'Captain of the Host',
    'Captain_Of_Host_desc': 'Tested in battle after battle, he now commands with the confidence of a veteran captain.',
    'Captain_Of_Host_effects_desc': '+2 Command, +1 Troop Morale, +10 Battle Surgery, +1 Unrest, -5% Tax Collection, -5% Construction',
    'Captain_Of_Host_gain_desc': 'A career soldier has proven himself in battle and is now a captain of the host.',
    'Marshal_Career': 'Marshal',
    'Marshal_Career_desc': 'A soldier of a lifetime\'s campaigns, he is one of the great captains of the age. Men march gladly under his banner.',
    'Marshal_Career_effects_desc': '+2 Command, +2 Troop Morale, +15 Battle Surgery, +1 Authority, +1 Unrest, -5% Tax Collection',
    'Marshal_Career_gain_desc': 'A veteran captain has risen to the rank of marshal.',
}

def patch_vnv(raw):
    s = raw[2:].decode('utf-16-le')
    if '{Marshal_Career}' in s: fail('VnVs already applied')
    lines = s.split('\n'); done = set()
    for i, ln in enumerate(lines):
        m = re.match(r'\{(\w+)\}', ln)
        if m and m.group(1) in TEXT_SET:
            lines[i] = '{%s}\t%s%s' % (m.group(1), TEXT_SET[m.group(1)], '\r' if ln.endswith('\r') else '')
            done.add(m.group(1))
    if set(TEXT_SET) - done: fail('VnVs keys ' + str(set(TEXT_SET) - done))
    add = '\r\n¬-------------------- DLVA careers v2 (Claude 2026-12-04)\r\n' + ''.join('{%s}\t%s\r\n' % kv for kv in TEXT_ADD.items())
    return b'\xff\xfe' + ('\n'.join(lines).rstrip('\r\n') + '\r\n' + add).encode('utf-16-le')

def main(live, out):
    a = open(os.path.join(live, 'text', 'export_VnVs.txt'), 'rb').read()
    b = open(os.path.join(live, 'text', 'english', 'export_VnVs.txt'), 'rb').read()
    if a != b: sys.exit('text\\ and text\\english\\ export_VnVs.txt differ: reconcile first')
    t = open(os.path.join(live, 'export_descr_character_traits.txt'), 'rb').read().decode('latin-1')
    os.makedirs(os.path.join(out, 'text', 'english'), exist_ok=True)
    open(os.path.join(out, 'export_descr_character_traits.txt'), 'wb').write(patch(t).encode('latin-1'))
    v = patch_vnv(a)
    open(os.path.join(out, 'text', 'export_VnVs.txt'), 'wb').write(v)
    open(os.path.join(out, 'text', 'english', 'export_VnVs.txt'), 'wb').write(v)
    print('patched ->', out)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
