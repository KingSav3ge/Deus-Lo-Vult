"""descr_strat grammar check: inside each faction the engine wants all settlements, then characters, then
character_record, then relative. A settlement after a character ends the WHOLE file parse: every later faction is lost
(12-10 globefac bug, 102 factions). usage: strat_order.py STRAT   exit 1 on any violation"""
import re, sys
RANK = {'settlement': 1, 'character': 2, 'character_record': 3, 'relative': 4}
def check(text):
    L = text.replace('\r', '').split('\n'); fac = None; hi = 0; bad = []; n = 0; depth = 0
    for i, l in enumerate(L, 1):
        s = l.split(';')[0].strip()
        if l.startswith('faction_relationships') or l.startswith('; >>>> start of diplomacy'): break
        m = re.match(r'faction\s+([^\s,]+),', l)
        if m:
            if depth: bad.append((i, fac, 'unbalanced braces'))
            fac = m.group(1); hi = 0; n += 1; depth = 0; continue
        if not fac: continue
        depth += (s == '{') - (s == '}')
        k = s.split()[0] if s else ''
        if k in RANK and depth == 0:
            if RANK[k] < hi: bad.append((i, fac, k + ' after a later section'))
            hi = max(hi, RANK[k])
    return n, bad
if __name__ == '__main__':
    n, bad = check(open(sys.argv[1], encoding='latin-1', newline='').read())
    print(n, 'factions,', len(bad), 'order errors', bad[:8]); sys.exit(bool(bad))
