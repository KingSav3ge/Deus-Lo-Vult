"""Batch 5: coronation, Seat of Power and the nobles for every faction (Claude, 2026-12-04).
DLV's chain (uncrowned king -> Offensive to Nobles -> disobedient lords and civil war; crowned king
reconciles at the crown city) was written per faction for 26 of DLVA's 167 factions:
  - The other 141 factions' rulers can never be crowned, never hold a Seat of Power and never face the nobles.
  - "Crowned" was tested as Subterfuge > 8 (crowns give a hidden +9), so any leader with Subterfuge 9 from
    other traits counted as crowned.
Changes (rebuilt from given files, in place):
  EDCT: the 78 King_not_crowned_<f>, 79 Seat_of_Power_<f> and 26 Reconciled_to_Nobility_<f>_01 triggers
        become 7 generic triggers for every faction. The seat and reconciliation happen in the faction's
        capital (DistanceCapital < 2 while in a settlement), wherever it has moved to.
        Character "Attribute Subterfuge < 9 / > 8" tests become "not HasAncType royal_regalia / HasAncType".
  EDAN: 7 regalia by tradition for factions without a named DLV crown:
        Christian crown, Islamic seal of investiture, steppe tugh, pagan high seat, African royal drum,
        Mesoamerican turquoise diadem and Native American sacred bundle. The player's ruler takes it in the
        capital and the AI's as DLV's crowns (50% a turn). Named crowns (crown_hungary at Buda...) are unchanged.
  text: 21 keys in export_ancillaries.txt (both copies).
python patch_regalia.py <dir holding EDCT/EDAN> <live data dir (for text and factions)> <out text dir>"""
import sys, os, re

REGALIA = [  # name, image, display, desc, effects, conditions (one trigger per condition set)
    ('dlva_regalia_crown', 'Tokus_Crown_Cath_05.tga', 'Crown of the Realm',
     'Crowned and anointed before the clergy and the great lords of the realm.',
     [('Authority', 2), ('Command', 1), ('Piety', 1)],
     [['CharacterReligion %s' % r, 'not CultureType steppe'] for r in ('catholic', 'orthodox', 'oriental', 'heretic')]),
    ('dlva_regalia_seal', 'Tokus_Crown_Islam_01.tga', 'Seal of Investiture',
     'The diploma, robe of honour and seal that confirm his rule, read out in the great mosque.',
     [('Authority', 2), ('Law', 1), ('Piety', 1)],
     [['CharacterReligion %s' % r, 'not CultureType steppe'] for r in ('islam', 'shia', 'ibadi')]),
    ('dlva_regalia_tugh', 'Tokus_Crown_Pagan_01.tga', 'Tugh of the Ruling House',
     'The horse-tail standard of his house, raised over him by the assembled clans.',
     [('Authority', 2), ('Command', 1), ('TroopMorale', 1)],
     [['CultureType steppe']]),
    ('dlva_regalia_high_seat', 'Tokus_Crown_Pagan_04.tga', 'The High Seat',
     'Enthroned before the gods, the priests and the assembled nobles.',
     [('Authority', 2), ('Command', 1), ('TroopMorale', 1)],
     [['CharacterReligion pagan', 'not CultureType steppe']]),
    ('dlva_regalia_drum', 'Tokus_Crown_pagan_03.tga', 'The Royal Drums',
     'The drums of the kingship, which sound only for the lawful ruler.',
     [('Authority', 2), ('LocalPopularity', 1), ('Law', 1)],
     [['CharacterReligion african', 'not CultureType steppe']]),
    ('dlva_regalia_diadem', 'Tokus_Crown_Pagan_01.tga', 'The Turquoise Diadem',
     'Invested with the turquoise diadem after the fast and the rites of accession.',
     [('Authority', 2), ('Piety', 1), ('Law', 1)],
     [['CultureType mesoamerican']]),
    ('dlva_regalia_bundle', 'Tokus_Crown_Pagan_04.tga', 'The Sacred Bundle',
     'Keeper of the sacred bundle of his people, entrusted to him by the elders.',
     [('Authority', 2), ('LocalPopularity', 1), ('Piety', 1)],
     [['CultureType nativeindian']]),
]
IN_CAPITAL = ['EndedInSettlement', 'DistanceCapital < 2']

def trig(name, when, conds, action):
    L = ['Trigger ' + name, '    WhenToTest ' + when, '    Condition ' + conds[0]]
    L += ['          and ' + c for c in conds[1:]]
    L += ['    ' + action, '']
    return L

def generic_edct():
    L = [';------------------------------------------',
         '; DLVA: coronation, Seat of Power and the nobles for every faction (work/claude-dlv-mechanics-audit-20261204)',
         ';------------------------------------------']
    L += trig('DLVA_King_not_crowned_01', 'CharacterTurnEnd', ['IsFactionLeader', 'FactionIsLocal', 'Attribute Authority > 3',
              'not HasAncType royal_regalia', 'Trait Offensive_To_Nobles = 0'], 'Affects Offensive_To_Nobles 1 Chance  3')
    L += trig('DLVA_King_not_crowned_02', 'CharacterTurnEnd', ['IsFactionLeader', 'FactionIsLocal', 'Attribute Authority <= 3',
              'not HasAncType royal_regalia', 'Trait Offensive_To_Nobles = 0'], 'Affects Offensive_To_Nobles 1 Chance  15')
    L += trig('DLVA_King_not_crowned_11AI', 'CharacterTurnEnd', ['IsFactionLeader', 'not FactionIsLocal',
              'not HasAncType royal_regalia', 'Trait Offensive_To_Nobles = 0'], 'Affects Offensive_To_Nobles 1 Chance  3')
    L += trig('DLVA_Seat_of_Power_01', 'CharacterTurnEnd', IN_CAPITAL + ['IsFactionLeader', 'Trait Seat_of_Power = 0'],
              'Affects Seat_of_Power 1 Chance  100')
    L += trig('DLVA_Seat_of_Power_02a', 'CharacterTurnEnd', ['EndedInSettlement', 'DistanceCapital >= 2', 'IsFactionLeader',
              'Trait Seat_of_Power = 1'], 'Affects Seat_of_Power -1 Chance  100')
    L += trig('DLVA_Seat_of_Power_02b', 'CharacterTurnEnd', ['not EndedInSettlement', 'IsFactionLeader', 'Trait Seat_of_Power = 1'],
              'Affects Seat_of_Power -1 Chance  100')
    L += trig('DLVA_Reconciled_to_Nobility_01', 'CharacterTurnEnd', IN_CAPITAL + ['IsFactionLeader', 'FactionIsLocal',
              'Attribute Authority > 5', 'HasAncType royal_regalia', 'Trait Offensive_To_Nobles = 1'],
              'Affects Reconciled_to_Nobility 1 Chance  33')
    return L

def blocks(t):
    return list(re.finditer(r'(?m)^Trigger[ \t]+(\S+)(.*?)(?=^Trigger[ \t]|^;-{6}|\Z)', t, re.S))

def patch_edct(p):
    t = open(p, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    drop = re.compile(r'(King_not_crowned_\w+_(01|02|11AI)|Seat_of_Power_\w+_(01|02a|02b)|Reconciled_to_Nobility_\w+_01)$')
    keep = {'Reconciled_to_Nobility_01'}
    gone = []
    for m in reversed(blocks(t)):
        if drop.match(m.group(1)) and m.group(1) not in keep:
            gone.append(m.group(1)); t = t[:m.start()] + t[m.end():]
    n1 = len(re.findall(r'and Attribute Subterfuge\s+< 9', t)); n2 = len(re.findall(r'and Attribute Subterfuge\s+> 8', t))
    t = re.sub(r'and Attribute Subterfuge\s+< 9', 'and not HasAncType royal_regalia', t)
    t = re.sub(r'and Attribute Subterfuge\s+> 8', 'and HasAncType royal_regalia', t)
    if len(gone) != 184 or n1 + n2 < 1: sys.exit('EDCT counts: dropped %d, subterfuge %d/%d' % (len(gone), n1, n2))
    t = t.rstrip('\n') + '\n\n' + '\n'.join(generic_edct()) + '\n'
    open(p, 'wb').write(t.replace('\n', '\r\n').encode('latin-1'))
    print('EDCT: dropped %d per-faction triggers, %d subterfuge tests -> HasAncType, +7 generic' % (len(gone), n1 + n2))

def patch_edan(p, live):
    t = open(p, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    if 'dlva_regalia_crown' in t: sys.exit('already applied')
    named = sorted(set(re.findall(r'(?ms)^Trigger crown_\w+_11AI.*?FactionType (\w+)', t)))
    sm = open(os.path.join(live, 'descr_sm_factions.txt'), 'rb').read().decode('latin-1')
    if len(named) < 20 or any(not re.search(r'(?m)^faction\s+%s\b' % f, sm) for f in named): sys.exit('named crown factions %s' % named)
    A = []
    for key, img, _, _, eff, _ in REGALIA:
        A += ['Ancillary ' + key, '\tType royal_regalia', '\tTransferable  0', '\tImage ' + img,
              '\tDescription %s_desc' % key, '\tEffectsDescription %s_effects_desc' % key, '']
        A += ['\tEffect %s %d' % e for e in eff]
        A += ['\tEffect Subterfuge  9 ;hidden - DLV crowned flag, kept for FactionLeaderAttribute tests',
              ';--------------------------------------------------------------------', '']
    i = re.search(r'(?m)^Trigger[ \t]', t).start()
    j = t.rfind('\n;', 0, i)  # before the comment header of the first trigger section
    j = j + 1 if j > 0 and t[j:i].count('\n') < 12 else i
    t = t[:j] + '\n'.join(A) + '\n' + t[j:]
    T = [';------------------------------------------',
         '; DLVA regalia for factions without a named DLV crown (work/claude-dlv-mechanics-audit-20261204)',
         ';------------------------------------------']
    excl = ['not FactionType %s' % f for f in named]
    for key, _, _, _, _, condsets in REGALIA:
        for k, cs in enumerate(condsets):
            T += trig('%s_%d' % (key, k + 1), 'CharacterTurnEnd', IN_CAPITAL + ['IsFactionLeader', 'not HasAncType royal_regalia'] + cs + excl,
                      'AcquireAncillary %s chance  100' % key)
            T += trig('%s_%dAI' % (key, k + 1), 'CharacterTurnEnd', ['not CharacterIsLocal', 'IsFactionLeader', 'not HasAncType royal_regalia'] + cs + excl,
                      'AcquireAncillary %s chance  50' % key)
    t = t.rstrip('\n') + '\n\n' + '\n'.join(T) + '\n'
    open(p, 'wb').write(t.replace('\n', '\r\n').encode('latin-1'))
    print('EDAN: +%d regalia, +%d triggers, %d named-crown factions excluded' % (len(REGALIA), sum(1 for x in T if x.startswith('Trigger')), len(named)))

def patch_text(live, outd):
    for sub in ('text', os.path.join('text', 'english')):
        src = os.path.join(live, sub, 'export_ancillaries.txt')
        b = open(src, 'rb').read()
        assert b[:2] == b'\xff\xfe'
        s = b[2:].decode('utf-16-le')
        if '{dlva_regalia_crown}' in s: sys.exit('text already applied')
        nl = '\r\n' if '\r\n' in s else '\n'
        add = []
        for key, _, disp, desc, eff, _ in REGALIA:
            ed = ', '.join('%+d %s' % (v, {'TroopMorale': 'Troop Morale', 'LocalPopularity': 'Popularity'}.get(k, k)) for k, v in eff)
            add += ['{%s}\t%s' % (key, disp), '{%s_desc}\t%s' % (key, desc), '{%s_effects_desc}\t%s' % (key, ed)]
        s = s.rstrip('\r\n') + nl + nl.join(add) + nl
        q = os.path.join(outd, sub); os.makedirs(q, exist_ok=True)
        open(os.path.join(q, 'export_ancillaries.txt'), 'wb').write(b'\xff\xfe' + s.encode('utf-16-le'))
    print('text: +%d keys in both copies' % (3 * len(REGALIA)))

if __name__ == '__main__':
    d, live, outd = sys.argv[1], sys.argv[2], sys.argv[3]
    patch_edct(os.path.join(d, 'export_descr_character_traits.txt'))
    patch_edan(os.path.join(d, 'export_descr_ancillaries.txt'), live)
    patch_text(live, outd)
