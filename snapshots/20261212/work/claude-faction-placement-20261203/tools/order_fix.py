"""Put every faction's blocks back in engine order (settlements, then characters, records, relatives), changing only
factions that break it. Nothing is added, removed or edited: lines are only moved.
usage: order_fix.py LIVE_DATA OUT_DATA"""
import re, sys, os
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strat_order import check
def fix(t):
    nl = '\r\n' if '\r\n' in t else '\n'; L = t.split(nl)
    _, bad = check(t); fixed = []
    for f in dict.fromkeys(b[1] for b in bad):
        s = next(i for i, l in enumerate(L) if re.match(r'faction\s+%s,' % re.escape(f), l))
        e = next(i for i in range(s + 1, len(L)) if re.match(r'(faction\s|; >>>>)', L[i]))
        first = next(i for i in range(s, e) if L[i].rstrip() == 'settlement')
        setts, rest = [], []; i = first
        while i < e:
            if L[i].rstrip() == 'settlement':
                j = i + 1; d = 0
                while True:
                    d += (L[j].strip() == '{') - (L[j].strip() == '}')
                    if d == 0: break
                    j += 1
                setts += L[i:j + 1]; i = j + 1
            else: rest.append(L[i]); i += 1
        L[first:e] = setts + [''] * 0 + rest; fixed.append(f)
    out = nl.join(L)
    assert Counter(out.split(nl)) == Counter(t.split(nl)), 'lines changed'
    n, bad = check(out); assert not bad, bad
    return out, fixed
if __name__ == '__main__':
    C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'; L, O = sys.argv[1:3]
    out, fixed = fix(open(L + C, encoding='latin-1', newline='').read())
    os.makedirs(os.path.dirname(O + C), exist_ok=True); open(O + C, 'w', encoding='latin-1', newline='').write(out); print('reordered', fixed)
