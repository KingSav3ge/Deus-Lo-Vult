"""Hansa fix (Claude, 2026-12-05). The launch log reported the dlva_kontor_* ancillaries as missing: the 15
DLVA_HanseFounder triggers in EDCT tested FactionwideAncillaryExists dlva_kontor_* (and I_WorldwideAncillaryExists
H_Comes_Hansae), but the game reads EDCT before EDAN, so ancillary names do not exist yet when traits are parsed.
The fix moves the ancillary tests into EDAN, which can see both traits and ancillaries:
  - EDAN: new ancillary dlva_hanse_charter (Type dlva_hanse_charter, +1 Trading), granted to a faction leader
    whose faction holds 4 of the 6 Kontors (15 triggers, the same combinations and checks as before).
  - EDCT: the 15 founder triggers become one: a faction leader with HasAncType dlva_hanse_charter (a type test,
    as DLV's own HasAncType conditions in EDCT) becomes Founder of the Hanse.
  python patch_hansa_fix.py <dir holding EDCT/EDAN> <text source data dir> <out dir for text>"""
import sys, os, re, itertools
KONTORS = ['london', 'antwerp', 'hamburg', 'stettin', 'riga', 'bergen']

def main(d, src, outd):
    edct = os.path.join(d, 'export_descr_character_traits.txt'); edan = os.path.join(d, 'export_descr_ancillaries.txt')
    c = open(edct, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    t = open(edan, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    if 'dlva_hanse_charter' in t or 'dlva_hanse_charter' in c: sys.exit('already applied')
    n = len(re.findall(r'(?m)^Trigger DLVA_HanseFounder\d\d\b', c))
    if n != 15: sys.exit('founder triggers found: %d' % n)
    c, k = re.subn(r'(?ms)^Trigger DLVA_HanseFounder\d\d\b.*?(?=^Trigger[ \t]|^;-{6}|\Z)', '', c)
    assert k == 15 and 'dlva_kontor' not in c and 'H_Comes_Hansae' not in c.split('DLVA: founding the Hanse')[-1]
    c = c.rstrip('\n') + '\n' + '\n'.join(['Trigger DLVA_HanseFounder', 'WhenToTest CharacterTurnEnd',
        '    Condition IsFactionLeader', '          and HasAncType dlva_hanse_charter',
        '          and not Trait H_Founder_Of_Hanse > 0', '          and not Trait H_Descendant_Of_Hanse = 1',
        '    Affects H_Founder_Of_Hanse  1  Chance  100', '']) + '\n'
    assert not re.search(r'(?i)(AncillaryExists)\s+dlva_', c)
    open(edct, 'wb').write(c.replace('\n', '\r\n').encode('latin-1'))
    A = ['Ancillary dlva_hanse_charter', '    Type dlva_hanse_charter', '    Transferable  0', '    Image h_comes_hansae.tga',
         '    Description dlva_hanse_charter_desc', '    EffectsDescription dlva_hanse_charter_effects_desc',
         '    Effect Trading  1', ';--------------------------------------------------------------------', '']
    i = re.search(r'(?m)^Trigger[ \t]', t).start()
    t = t[:i] + '\n'.join(A) + '\n' + t[i:]
    T = [';------------------------------------------', '; DLVA: charter of the Hanse for a leader holding 4 of 6 Kontors',
         ';------------------------------------------']
    for j, combo in enumerate(itertools.combinations(KONTORS, 4), 1):
        conds = ['IsFactionLeader', 'not HasAncType dlva_hanse_charter', 'not Trait H_Founder_Of_Hanse > 0',
                 'not Trait H_Descendant_Of_Hanse = 1', 'not I_WorldwideAncillaryExists H_Comes_Hansae'] + \
                ['FactionwideAncillaryExists dlva_kontor_' + x for x in combo]
        T += ['Trigger dlva_hanse_charter_%02d' % j, 'WhenToTest CharacterTurnEnd', '    Condition ' + conds[0]] + \
             ['          and ' + x for x in conds[1:]] + ['    AcquireAncillary dlva_hanse_charter chance  100', '']
    t = t.rstrip('\n') + '\n\n' + '\n'.join(T) + '\n'
    open(edan, 'wb').write(t.replace('\n', '\r\n').encode('latin-1'))
    for sub in ('text', os.path.join('text', 'english')):
        b = open(os.path.join(src, sub, 'export_ancillaries.txt'), 'rb').read(); assert b[:2] == b'\xff\xfe'
        s = b[2:].decode('utf-16-le')
        if '{dlva_hanse_charter}' in s: sys.exit('text already applied')
        nl = '\r\n' if '\r\n' in s else '\n'
        add = ['{dlva_hanse_charter}\tCharter of the Hanse',
               '{dlva_hanse_charter_desc}\tThe sealed charter of the league, granted to the ruler whose merchants hold four of the six great Kontors.',
               '{dlva_hanse_charter_effects_desc}\t+1 Trading. Its holder founds the Hanse.']
        s = s.rstrip('\r\n') + nl + nl.join(add) + nl
        q = os.path.join(outd, sub); os.makedirs(q, exist_ok=True)
        open(os.path.join(q, 'export_ancillaries.txt'), 'wb').write(b'\xff\xfe' + s.encode('utf-16-le'))
    print('hansa fix: EDCT -15 founder triggers +1; EDAN +1 charter ancillary +15 charter triggers')

if __name__ == '__main__':
    main(*sys.argv[1:4])
