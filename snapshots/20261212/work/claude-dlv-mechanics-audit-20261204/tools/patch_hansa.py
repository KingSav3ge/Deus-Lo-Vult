"""Batch 7: the Hansa for every faction (Claude, 2026-12-04).
DLV's Hansa makes a faction leader Founder of the Hanse (+20 trading, heirs inherit a share, one general
becomes Comes Hansae) when his faction holds 4 of the 6 Hansa cities: London, Antwerp, Hamburg, Stettin,
Riga, Bergen. It was written as 15 city combinations for each of 17 factions (255 triggers), so the other
150 factions could never found it.
The new version:
  - 6 Hansa Kontor ancillaries: the governor of each Hansa city with a market (DLVA's stand-ins: Antwerp ->
    Ghent's internal Antwerp, Riga -> Koknese) receives his city's Kontor, one per faction.
  - The 255 per-faction founder triggers become 15 generic ones: a leader whose faction holds Kontors in
    4 of the 6 cities founds the Hanse, whatever his faction.
Edits EDCT/EDAN in place and writes export_ancillaries.txt (both copies):
  python patch_hansa.py <dir holding EDCT/EDAN> <text source data dir> <out dir for text>"""
import sys, os, re, itertools
CITIES = [('London', 'london', 'London'), ('Antwerp', 'antwerp', 'Flanders'), ('Hamburg', 'hamburg', 'Hamburg'),
          ('Stettin', 'stettin', 'Stettin'), ('Stadt_269_settlement', 'riga', 'the Daugava'), ('Bergen', 'bergen', 'Bergen')]
DESC = {'london': 'The Steelyard on the Thames, where the merchants of the Hanse keep their hall and their privileges.',
        'antwerp': 'The Hanse office on the Scheldt, gateway to the cloth towns of Flanders and Brabant.',
        'hamburg': 'The house of the Hanse at the head of the league, between the Elbe and the Baltic road.',
        'stettin': 'The Hanse wharf at the mouth of the Oder, shipping Pomeranian grain and timber.',
        'riga': 'The German merchants on the Daugava, trading wax, furs and flax from the east.',
        'bergen': 'The Bryggen wharf, where the Hanse buys the stockfish of the north.'}

def trig(name, when, conds, action):
    L = ['Trigger ' + name, 'WhenToTest ' + when, '    Condition ' + conds[0]]
    L += ['          and ' + c for c in conds[1:]]
    return L + ['    ' + action, '']

def main(d, src, outd):
    edct = os.path.join(d, 'export_descr_character_traits.txt'); edan = os.path.join(d, 'export_descr_ancillaries.txt')
    t = open(edan, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    if 'dlva_kontor_london' in t: sys.exit('already applied')
    gone = 0
    for m in reversed(list(re.finditer(r'(?m)^Trigger[ \t]+(H_Hanse(?!Descendant)\w+?\d+)\b(.*?)(?=^Trigger[ \t]|^;-{6}|\Z)', t, re.S))):
        if 'I_SettlementOwner' in m.group(2) and 'H_Founder_Of_Hanse' in m.group(2):
            t = t[:m.start()] + t[m.end():]; gone += 1
    # founder triggers might sit in EDCT instead
    c = open(edct, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    for m in reversed(list(re.finditer(r'(?m)^Trigger[ \t]+(H_Hanse(?!Descendant)\w+?\d+)\b(.*?)(?=^Trigger[ \t]|^;-{6}|\Z)', c, re.S))):
        if 'I_SettlementOwner' in m.group(2) and 'H_Founder_Of_Hanse' in m.group(2):
            c = c[:m.start()] + c[m.end():]; gone += 1
    if gone != 255: sys.exit('founder triggers removed: %d' % gone)
    A = []
    for s, k, disp in CITIES:
        A += ['Ancillary dlva_kontor_' + k, '    Type H_Naval', '    Transferable  0', '    Image h_comes_hansae.tga',
              '    Description dlva_kontor_%s_desc' % k, '    EffectsDescription dlva_kontor_%s_effects_desc' % k,
              '    Effect Trading  10', '    Effect LocalPopularity  1',
              ';--------------------------------------------------------------------', '']
    i = re.search(r'(?m)^Trigger[ \t]', t).start()
    t = t[:i] + '\n'.join(A) + '\n' + t[i:]
    T = [';------------------------------------------', '; DLVA Hansa Kontors (work/claude-dlv-mechanics-audit-20261204)',
         ';------------------------------------------']
    for s, k, disp in CITIES:
        T += trig('dlva_kontor_' + k, 'CharacterTurnEnd', ['EndedInSettlement', 'IsGeneral', 'SettlementName ' + s,
                  'SettlementBuildingExists >= market', 'not FactionwideAncillaryExists dlva_kontor_' + k],
                  'AcquireAncillary dlva_kontor_%s chance  100' % k)
    t = t.rstrip('\n') + '\n\n' + '\n'.join(T) + '\n'
    open(edan, 'wb').write(t.replace('\n', '\r\n').encode('latin-1'))
    F = [';------------------------------------------', '; DLVA: founding the Hanse for every faction (4 of 6 Kontors)',
         ';------------------------------------------']
    for n, combo in enumerate(itertools.combinations([k for _, k, _ in CITIES], 4), 1):
        F += trig('DLVA_HanseFounder%02d' % n, 'CharacterTurnEnd', ['IsFactionLeader', 'not Trait H_Founder_Of_Hanse > 0',
                  'not Trait H_Descendant_Of_Hanse = 1', 'not I_WorldwideAncillaryExists H_Comes_Hansae']
                  + ['FactionwideAncillaryExists dlva_kontor_' + k for k in combo], 'Affects H_Founder_Of_Hanse  1  Chance  100')
    c = c.rstrip('\n') + '\n\n' + '\n'.join(F) + '\n'
    open(edct, 'wb').write(c.replace('\n', '\r\n').encode('latin-1'))
    for sub in ('text', os.path.join('text', 'english')):
        b = open(os.path.join(src, sub, 'export_ancillaries.txt'), 'rb').read(); assert b[:2] == b'\xff\xfe'
        s = b[2:].decode('utf-16-le')
        if '{dlva_kontor_london}' in s: sys.exit('text already applied')
        nl = '\r\n' if '\r\n' in s else '\n'
        add = []
        for _, k, disp in CITIES:
            add += ['{dlva_kontor_%s}\tHanse Kontor of %s' % (k, disp), '{dlva_kontor_%s_desc}\t%s Four Kontors make the faction a founder of the Hanse.' % (k, DESC[k]),
                    '{dlva_kontor_%s_effects_desc}\t+10 Trading, +1 Popularity' % k]
        s = s.rstrip('\r\n') + nl + nl.join(add) + nl
        q = os.path.join(outd, sub); os.makedirs(q, exist_ok=True)
        open(os.path.join(q, 'export_ancillaries.txt'), 'wb').write(b'\xff\xfe' + s.encode('utf-16-le'))
    print('hansa: -%d per-faction founder triggers, +6 kontors, +6 kontor triggers, +15 founder triggers' % gone)

if __name__ == '__main__':
    main(*sys.argv[1:4])
