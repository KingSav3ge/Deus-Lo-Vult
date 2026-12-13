"""The 17 EBII units have pools only at the first level of each chain; repeat them at every later level of the same chain.
Owners and any extra checks are copied from each unit's own first-level line. New blocks go at the TOP of a level's capability list,
the VKU stage adds at the bottom and the `or` fix edits level headers, so the order of installs does not matter."""
import re
TAG = 'DLVA EBII units, later levels 12-13'
UNITS = ['Bedouin Camel Archers', 'Bedouin Horsemen', 'Bedouin Archers', 'Bedouin Axemen', 'Yemeni Highlanders', 'Yemeni Archers', 'Habesha Archers', 'Habesha Spearmen',
         'Highland Javelinmen', 'Saharan Horsemen', 'Saharan Javelinmen', 'Zenata Horsemen', 'Berber Javelinmen', 'Alan Horse Archers', 'Kipchak Tribal Horse Archers', 'Turkmen Tribesmen', 'Circassian Foot']
CHAINS = ('barracks', 'castle_barracks', 'equestrian', 'urban_equestrian')
def scan(t):
    """-> {chain: [levels]}, {(chain, level): line index of the capability's opening brace}, {(chain, level): {unit: 'requires ...'}}"""
    LV, cap, have, chain, cur, depth = {}, {}, {}, None, None, 0
    for i, l in enumerate(t.split('\n')):
        s = l.split(';')[0].strip(); m = re.match(r'^building\s+(\S+)$', s)
        if m: chain, cur = m[1], None; continue
        if chain not in CHAINS: continue
        m = re.match(r'^levels\s+(.+)', s)
        if m: LV[chain] = m[1].split(); continue
        m = re.match(r'^(\S+)\s+(?:(?:city|castle)\s+)?requires\b', s)
        if m and cur is None and m[1] in LV.get(chain, []): cur, depth, want = (chain, m[1]), 0, False; have[cur] = {}; continue
        if cur:
            if s == 'capability': want = True
            elif want and s == '{': cap[cur] = i; want = False
            m = re.match(r'^recruit_pool\s+"([^"]+)"\s+[\d.\s-]+?(requires\s.*)$', s)
            if m and m[1] in UNITS: have[cur].setdefault(m[1], []).append(m[2])
            depth += s.count('{') - s.count('}')
            if depth == 0 and '}' in s: cur = None
    return LV, cap, have
def patch(t):
    LV, cap, have = scan(t); new, seen = {}, set()
    for ch in CHAINS:
        first = have[(ch, LV[ch][0])]
        for u in UNITS:
            if u not in first: continue
            if len(first[u]) != 1 or ' or ' in first[u][0]: raise SystemExit('REFUSED: unexpected first-level line for ' + u)
            seen.add(u)
            for lv in LV[ch][1:]:
                if u in have[(ch, lv)]: continue
                new.setdefault((ch, lv), []).append('recruit_pool "%s"  %s  %s' % (u, '1   0.3   3  0' if 'Camel' in u else '1   0.7   6  0', first[u][0].rstrip()))
    if seen != set(UNITS): raise SystemExit('REFUSED: no first-level line for %s' % sorted(set(UNITS) - seen))
    L = t.split('\n'); cr = '\r' if t.count('\r\n') * 2 > t.count('\n') else ''
    for k in sorted(new, key=lambda k: -cap[k]): L[cap[k] + 1:cap[k] + 1] = [' ' * 16 + x + cr for x in ['; ' + TAG] + new[k]]
    return '\n'.join(L), new
