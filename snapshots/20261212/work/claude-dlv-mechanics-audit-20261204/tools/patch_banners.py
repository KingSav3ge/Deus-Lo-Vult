"""Batch 8: a royal banner for every faction (Claude, 2026-12-04).
DLV's royal banner (+3 or +4 Troop Morale for the faction leader and heir, plus Popularity or, for eastern
horse peoples, +50% movement) exists for 28 of DLVA's 167 factions, so the other 139 fight without one.
Factions without a named banner now get one from their tradition, given to the leader and heir as DLV's are:
  dlva_royal_banner         +3 Troop Morale, +1 Popularity     (most factions)
  dlva_royal_banner_islam   +3 Troop Morale, +1 Piety          (Sunni, Shia, Ibadi, not steppe)
  dlva_royal_banner_steppe  +3 Troop Morale, +25% movement     (steppe cultures)
Images are existing DLV banner art used as placeholders for the art pass.
Edits EDAN in place and writes export_ancillaries.txt (both copies):
  python patch_banners.py <dir holding EDAN> <text source data dir> <out dir for text>"""
import sys, os, re
BANNERS = [
    ('dlva_royal_banner', 'Tokus_Cath_KNIGHT_BANNERET_01.tga', 'Royal Banner',
     'The banner of the ruling house, carried before the ruler and his heir.', [('TroopMorale', 3), ('LocalPopularity', 1)],
     [['not CultureType steppe', 'not CharacterReligion islam', 'not CharacterReligion shia', 'not CharacterReligion ibadi']]),
    ('dlva_royal_banner_islam', 'Tokus_Islam_Banner_01.tga', 'Banner of the Dynasty',
     'The black, white or green banner of the dynasty, inscribed with the profession of faith.', [('TroopMorale', 3), ('Piety', 1)],
     [['not CultureType steppe', 'CharacterReligion %s' % r] for r in ('islam', 'shia', 'ibadi')]),
    ('dlva_royal_banner_steppe', 'Tokus_Royal_banner_mongols.tga', 'Standard of the Horde',
     'The great standard of the ruling clan, which the riders follow across the steppe.', [('TroopMorale', 3), ('MovementPoints', 5)],
     [['CultureType steppe']]),
]

def trig(name, conds, action):
    L = ['Trigger ' + name, 'WhenToTest CharacterTurnEnd', '\tCondition ' + conds[0]]
    return L + ['\tand ' + c for c in conds[1:]] + ['    ' + action, '']

def main(d, src, outd):
    p = os.path.join(d, 'export_descr_ancillaries.txt')
    t = open(p, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    if 'Ancillary dlva_royal_banner' in t: sys.exit('already applied')
    named = sorted(set(re.findall(r'(?ms)^Trigger royal_banner_\w+.*?FactionType (\w+)', t)))
    if len(named) < 20: sys.exit('named banner factions: %s' % named)
    A = []
    for key, img, _, _, eff, _ in BANNERS:
        A += ['Ancillary ' + key, '\tType royal_banner_regalia', '\tTransferable  0', '\tImage ' + img,
              '\tDescription %s_desc' % key, '\tEffectsDescription %s_effects_desc' % key]
        A += ['\tEffect %s  %d' % e for e in eff] + [';--------------------------------------------------------------------', '']
    i = re.search(r'(?m)^Trigger[ \t]', t).start()
    t = t[:i] + '\n'.join(A) + '\n' + t[i:]
    T = [';------------------------------------------', '; DLVA royal banners for factions without a named DLV banner',
         ';------------------------------------------']
    excl = ['not FactionType %s' % f for f in named]
    for key, _, _, _, _, condsets in BANNERS:
        for k, cs in enumerate(condsets, 1):
            for who in ('IsFactionLeader', 'IsFactionHeir'):
                T += trig('%s_%d_%s' % (key, k, who[2:].lower()), [who, 'not HasAncType royal_banner_regalia'] + cs + excl,
                          'AcquireAncillary %s chance  100' % key)
    t = t.rstrip('\n') + '\n\n' + '\n'.join(T) + '\n'
    open(p, 'wb').write(t.replace('\n', '\r\n').encode('latin-1'))
    for sub in ('text', os.path.join('text', 'english')):
        b = open(os.path.join(src, sub, 'export_ancillaries.txt'), 'rb').read(); assert b[:2] == b'\xff\xfe'
        s = b[2:].decode('utf-16-le')
        if '{dlva_royal_banner}' in s: sys.exit('text already applied')
        nl = '\r\n' if '\r\n' in s else '\n'
        add = []
        for key, _, disp, desc, eff, _ in BANNERS:
            ed = ', '.join({'TroopMorale': '+%d Troop Morale', 'LocalPopularity': '+%d Popularity', 'Piety': '+%d Piety',
                            'MovementPoints': '+%d%% Movement'}[k] % (v * 5 if k == 'MovementPoints' else v) for k, v in eff)
            add += ['{%s}\t%s' % (key, disp), '{%s_desc}\t%s' % (key, desc), '{%s_effects_desc}\t%s' % (key, ed)]
        s = s.rstrip('\r\n') + nl + nl.join(add) + nl
        q = os.path.join(outd, sub); os.makedirs(q, exist_ok=True)
        open(os.path.join(q, 'export_ancillaries.txt'), 'wb').write(b'\xff\xfe' + s.encode('utf-16-le'))
    print('banners: +%d ancillaries, +%d triggers, %d named-banner factions excluded' % (len(BANNERS), sum(1 for x in T if x.startswith('Trigger')), len(named)))

if __name__ == '__main__':
    main(*sys.argv[1:4])
