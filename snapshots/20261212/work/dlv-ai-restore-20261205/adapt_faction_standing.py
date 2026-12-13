"""Adapt DLV 6.0 descr_faction_standing.txt (f14bd598) to the live DLVA factions and faiths.

Claude, 2026-12-05. Deterministic, read-only on the game folder. Usage:
  py -3.13 -I adapt_faction_standing.py <dlv_file> <live descr_sm_factions.txt> <live descr_religions.txt> <out_file>

DLV listed factions by name in fixed religion groups. Each known list becomes religion handles, so every
DLVA faction of that faith reacts and nothing names a missing faction:
  the 18 catholic crowns          -> religion catholic
  byzantium russia kiev armenia timurids -> religion orthodox + oriental
  moors egypt turks mongols hedjaz -> religion islam + shia + ibadi
  lit mongols (pagan temples)     -> religion pagan + tengriism
  the 23 non-pagan crowns         -> catholic + orthodox + oriental + islam + shia + ibadi
  papal_states teutons elo        -> factions { papal_states teutonic_order }  (elo has no DLVA faction)
  papal_states                    -> unchanged
Crusade-attacks-orthodox triggers get an oriental copy, the crusade-invasion censure also spares oriental
Christians, and DLV's two duplicate trigger names get a _2 suffix. Any unknown list or name stops the script.
"""
import re, sys

CATH = 'england france spain portugal milan venice sicily hre hungary poland denmark scotland ireland lit norway teutons elo flanders'
ORTH = 'byzantium russia kiev armenia timurids'
ISL = 'moors egypt turks mongols hedjaz'
ALL_NONPAGAN = 'england france spain portugal milan venice sicily hre hungary poland denmark scotland ireland norway flanders moors egypt turks hedjaz byzantium russia kiev armenia timurids'
LISTS = {
    frozenset(CATH.split()): ['religion catholic'],
    frozenset(ORTH.split()): ['religion orthodox', 'religion oriental'],
    frozenset(ISL.split()): ['religion islam', 'religion shia', 'religion ibadi'],
    frozenset('lit mongols'.split()): ['religion pagan', 'religion tengriism'],
    frozenset(ALL_NONPAGAN.split()): ['religion ' + r for r in 'catholic orthodox oriental islam shia ibadi'.split()],
    frozenset('papal_states teutons elo'.split()): ['factions { papal_states teutonic_order }'],
    frozenset(['papal_states']): ['factions { papal_states }'],
}
ORIENTAL_COPY = ['0058_P_Crusade_Attacks_Orthodox_General', '0059_P_Crusade_Attacks_Orthodox_Residence',
                 '0058_P_Jihad_Attacks_Orthodox_General']


def main(src, smf, rel, out):
    raw = open(src, 'rb').read().decode('ascii')
    nl = '\r\n' if '\r\n' in raw else '\n'
    lines = raw.replace('\r\n', '\n').split('\n')
    factions = set()
    for l in open(smf, encoding='latin-1'):
        w = l.split(';')[0].split()
        if len(w) >= 2 and w[0] == 'faction':
            factions.add(w[1].rstrip(','))
    relt = open(rel, encoding='latin-1').read()
    m = re.search(r'religions\s*\{([^}]*)\}', re.sub(r';[^\n]*', '', relt))
    faiths = set(m.group(1).split())
    stats = {'lists_mapped': 0, 'oriental_copies': 0, 'renamed': [], 'crusade_censure': 0}

    # pass 1: map faction lists
    seen = {}
    mapped = []
    for l in lines:
        code = l.split(';')[0]
        mt = re.match(r'^Trigger\s+(\S+)', code)
        if mt:
            name = mt.group(1)
            seen[name] = seen.get(name, 0) + 1
            if seen[name] > 1:
                new = '%s_%d' % (name, seen[name])
                l = l.replace(name, new, 1)
                stats['renamed'].append(new)
        ml = re.match(r'^(\s*FactionStanding\s+)factions\s*\{([^}]*)\}(.*)$', code)
        if ml:
            key = frozenset(ml.group(2).replace(',', ' ').split())
            if key not in LISTS:
                sys.exit('unknown faction list: %r' % l)
            for h in LISTS[key]:
                mapped.append(ml.group(1) + h + ml.group(3).rstrip())
            stats['lists_mapped'] += 1
            continue
        if re.match(r'^\s*and not TargetFactionReligion orthodox\s*$', code) and mapped and \
                any('0055c_T_Invasion_Crusade' in x for x in mapped[-8:]):
            mapped.append(l)
            mapped.append(l.replace('orthodox', 'oriental'))
            stats['crusade_censure'] += 1
            continue
        mapped.append(l)

    # pass 2: oriental copies of the crusade/jihad-attacks-orthodox triggers
    outl = []
    i = 0
    while i < len(mapped):
        l = mapped[i]
        mt = re.match(r'^Trigger\s+(\S+)', l)
        if mt and mt.group(1) in ORIENTAL_COPY:
            j = i + 1
            while j < len(mapped) and not mapped[j].startswith(';-----') and not re.match(r'^Trigger\s', mapped[j]):
                j += 1
            block = mapped[i:j]
            outl += block
            copy = [x.replace(mt.group(1), mt.group(1) + '_Oriental', 1) if k == 0 else
                    x.replace('TargetFactionReligion orthodox', 'TargetFactionReligion oriental') for k, x in enumerate(block)]
            if not any('TargetFactionReligion oriental' in x for x in copy):
                sys.exit('no orthodox condition in ' + mt.group(1))
            outl += [';------------------------------------------'] + copy
            stats['oriental_copies'] += 1
            i = j
            continue
        outl.append(l)
        i += 1

    # validate every name against the live mod
    bad = []
    for l in outl:
        code = l.split(';')[0]
        for g in re.findall(r'\{([^}]*)\}', code):
            if 'FactionStanding' in code:
                bad += [n for n in g.replace(',', ' ').split() if n not in factions]
        w = code.split()
        for k, x in enumerate(w):
            if x in ('TargetFactionType', 'FactionType') and k + 1 < len(w) and w[k + 1] not in factions:
                bad.append(w[k + 1])
            if x in ('TargetFactionReligion', 'FactionReligion') and k + 1 < len(w) and w[k + 1] not in faiths:
                bad.append(w[k + 1])
            if x == 'religion' and k == 1 and w[0] == 'FactionStanding' and w[2] not in faiths:
                bad.append(w[2])
    if bad:
        sys.exit('names missing from live mod: %s' % sorted(set(bad)))
    if len(stats['renamed']) != 2 or stats['oriental_copies'] != 3 or stats['crusade_censure'] != 1:
        sys.exit('unexpected shape: %s' % stats)
    text = nl.join(outl)
    open(out, 'w', encoding='ascii', newline='').write(text)
    stats['triggers'] = sum(1 for l in outl if re.match(r'^Trigger\s', l))
    stats['factions_live'] = len(factions)
    stats['faiths_live'] = len(faiths)
    print(stats)


if __name__ == '__main__':
    main(*sys.argv[1:5])
