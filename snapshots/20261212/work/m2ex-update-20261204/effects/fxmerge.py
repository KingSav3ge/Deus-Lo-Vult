"""Block-level 3-way merge of M2TW effect files (descr_*_effects.txt, descr_torch_fire.txt ...).

ours = live DLV file, base = old M2EX copy (Sources/M2EX/data, = vanilla for these files),
theirs = M2EX's current base data file. Blocks are top-level `effect NAME { }` / `effect_set NAME { }`,
keyed by their header line; a block's leading comments travel with it.
Rules: new in M2EX -> added; changed only by M2EX -> M2EX's; changed by DLV (or both) -> DLV's;
DLV-only -> kept; removed by M2EX -> kept (logged).
usage: python fxmerge.py ours base theirs out report
"""
import sys, re
from collections import OrderedDict

def read(p): return open(p, 'rb').read().decode('latin-1').replace('\r\n', '\n')

def norm(s):
    # compare ignoring comments, blank lines and whitespace runs
    out = []
    for l in s.split('\n'):
        l = l.split(';', 1)[0].strip()
        if l: out.append(' '.join(l.split()))
    return '\n'.join(out)

def parse(t):
    lines = t.split('\n'); blocks = OrderedDict(); pend = []; i = 0; tail = []
    while i < len(lines):
        l = lines[i]
        m = re.match(r'^(effect_set|effect)\s+(\S+)', l)
        if m:
            depth = 0; j = i; seen = False
            while True:
                code = lines[j].split(';', 1)[0]
                depth += code.count('{') - code.count('}')
                if '{' in code: seen = True
                if seen and depth == 0: break
                j += 1
            key = (m.group(1), ' '.join(l.split(';',1)[0].split()[1:]))
            if key in blocks: key = key + (i,)
            blocks[key] = (list(pend), '\n'.join(lines[i:j + 1])); pend = []; i = j + 1; continue
        pend.append(l); i += 1
    return blocks, list(pend)

def main(op, bp, tp, outp, rep):
    O, otail = parse(read(op)); B, _ = parse(read(bp)); T, _ = parse(read(tp)); log = []
    out = OrderedDict(O); tkeys = list(T)
    for idx, k in enumerate(tkeys):
        tv = T[k]
        if k not in B:
            if k in O: log.append('both have %s %s: kept DLV' % k[:2]); continue
            prev = next((pk for pk in reversed(tkeys[:idx]) if pk in out), None)
            items = list(out.items()); pos = len(items) if prev is None else [x[0] for x in items].index(prev) + 1
            items.insert(pos, (k, tv)); out = OrderedDict(items); log.append('added from M2EX: %s %s' % k[:2]); continue
        if norm(tv[1]) == norm(B[k][1]): continue
        if k not in O: log.append('changed by M2EX, absent in DLV, left out: %s %s' % k[:2]); continue
        if norm(O[k][1]) == norm(B[k][1]): out[k] = (O[k][0], tv[1]); log.append('updated from M2EX: %s %s' % k[:2])
        else: log.append('changed by DLV and M2EX, kept DLV: %s %s' % k[:2])
    for k in O:
        if k not in B and k not in T: log.append('DLV-only, kept: %s %s' % k[:2])
        elif k in B and norm(O[k][1]) != norm(B[k][1]) and not (k in T and norm(T[k][1]) != norm(B[k][1])):
            log.append('DLV edit kept: %s %s' % k[:2])
    for k in B:
        if k not in T and k in O: log.append('removed by M2EX, kept DLV: %s %s' % k[:2])
    parts = []
    for k, (pre, body) in out.items():
        parts.extend(pre)
        parts.append(body)
    parts.extend(otail)
    open(outp, 'wb').write('\n'.join(parts).replace('\n', '\r\n').encode('latin-1'))
    open(rep, 'w').write('\n'.join(log) + '\n')
    return log

if __name__ == '__main__':
    log = main(*sys.argv[1:6])
    from collections import Counter
    print(dict(Counter(l.split(':')[0] for l in log)))
