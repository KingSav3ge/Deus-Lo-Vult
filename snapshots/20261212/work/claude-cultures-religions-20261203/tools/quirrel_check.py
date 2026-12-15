"""Quirrel (M2EX squirrel) compile-trap checker. usage: python tools/quirrel_check.py FILE.nut [...]
Flags: use of a top-level function/local before its definition (Quirrel: 'Unknown variable' at compile),
::rand() outside a try-fallback helper, 'base' used as an identifier (reserved), 'delete' statement (removed)."""
import re, sys

STR_D = re.compile(r'"(?:\\.|[^"\\])*"')
STR_S = re.compile(r"'(?:\\.|[^'\\])*'")


def strip(t):
    t = re.sub(r'/\*.*?\*/', lambda m: '\n' * m.group(0).count('\n'), t, flags=re.S)
    out = []
    for l in t.split('\n'):
        l = STR_D.sub('""', l)
        l = STR_S.sub("''", l)
        out.append(re.sub(r'//.*', '', l))
    return out


bad = 0
for p in sys.argv[1:]:
    L = strip(open(p, encoding='utf-8', errors='replace').read().replace('\r\n', '\n'))
    defs = {}
    for i, l in enumerate(L):
        m = re.match(r'^(?:local\s+)?function\s+(\w+)\s*\(', l) or re.match(r'^local\s+(\w+)\s*=', l)
        if m and m.group(1) not in defs:
            defs[m.group(1)] = i
    for name, d in defs.items():
        for i in range(d):
            if re.search(r'(?<![\w.:"])' + name + r'\b(?!\s*(?:=(?!=)|<-|:))', L[i]) and not re.search(r'\bin\s+\[[^\]]*\b' + name + r'\b', L[i]):
                print('%s:%d forward use of %s (defined %d)' % (p, i + 1, name, d + 1)); bad += 1; break
    for i, l in enumerate(L):
        if re.search(r'(?<![\w.])base\b(?!\s*[:=])', l):
            print('%s:%d identifier base (reserved)' % (p, i + 1)); bad += 1
        if re.search(r'(?<![\w.])delete\s', l):
            print('%s:%d delete statement' % (p, i + 1)); bad += 1
        if '::rand()' in l and 'try' not in l:
            print('%s:%d ::rand() without fallback' % (p, i + 1)); bad += 1
print(bad, 'finding(s)')
