"""After fix_stacks: a titled lord bumped off his seat by an untitled named character swaps tiles with him.
usage: seat_swap.py PRE_STRAT OUT_STRAT NOTABLES.json"""
import re, sys, json
pre, out, nj = sys.argv[1:4]
P = open(pre, encoding='latin-1', newline='').read().split('\n'); Q = open(out, encoding='latin-1', newline='').read().split('\n')
R = re.compile(r'character\t([^,]+),\s*(named character)([^\n]*?)x (\d+), y (\d+)')
def where(lines):
    d = {}; at = {}
    for i, l in enumerate(lines):
        m = R.match(l)
        if m: d[m.group(1)] = (i, (int(m.group(4)), int(m.group(5)))); at.setdefault((int(m.group(4)), int(m.group(5))), []).append(m.group(1))
    return d, at
pd, _ = where(P); qd, qat = where(Q); done = []
for x in json.load(open(nj)):
    if x[0] not in ('LORD', 'NEW_LORD'): continue
    n = x[2]; seat = pd[n][1]; i, now = qd[n]
    if now == seat: continue
    occ = [o for o in qat.get(seat, []) if o != n]
    occ = [o for o in occ if o in qd]; assert len(occ) == 1, (n, occ); o = occ[0]; j = qd[o][0]
    assert not re.search(r'\b(leader|heir)\b', Q[j]), Q[j]
    Q[i] = re.sub(r'x \d+, y \d+', 'x %d, y %d' % seat, Q[i]); Q[j] = re.sub(r'x \d+, y \d+', 'x %d, y %d' % now, Q[j])
    done.append((n, o, seat, now))
open(out, 'w', encoding='latin-1', newline='').write('\n'.join(Q))
for d in done: print('swap', d)
