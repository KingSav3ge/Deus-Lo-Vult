"""Give every nameless strat character a name (e.g. 'character<TAB>sub_faction norway, general, ...' has none).
Names come from other characters of the same faction / sub_faction, used least first. usage: fix_nameless.py STRAT_IN STRAT_OUT
Exit 1 with no STRAT_OUT if any nameless character is found (check mode)."""
import sys, re, collections
SIN = sys.argv[1]; SOUT = sys.argv[2] if len(sys.argv) > 2 else None
st = open(SIN, encoding='latin-1', newline='').read()
TYPES = ('general', 'named character', 'admiral', 'spy', 'assassin', 'diplomat', 'merchant', 'priest', 'princess', 'heretic', 'witch', 'inquisitor')
L = re.compile(r'(?m)^character\t(?:(sub_faction\s+\w+),\s*)?([^,\r\n]+),')
fac = None; pool = collections.defaultdict(collections.Counter); bad = []
for m in re.finditer(r'(?m)^faction\s+(\w+)|^character\t[^\r\n]*', st):
    if m.group(1): fac = m.group(1); continue
    c = L.match(m.group(0))
    if not c: continue
    who = c.group(1) or fac; nm = c.group(2).strip()
    if nm in TYPES: bad.append((m.start(), who))
    else: pool[who][nm.split()[0]] += 1
print('nameless characters:', len(bad))
if not SOUT: sys.exit(1 if bad else 0)
used = collections.Counter()
for pos, who in reversed(bad):
    names = pool.get(who, collections.Counter()) + pool.get(who.split()[-1], collections.Counter()) or pool.get('slave') or collections.Counter({'Ivar': 1})
    nm = min(names, key=lambda n: (used[(who, n)], -names[n], n)); used[(who, nm)] += 1
    line_end = st.index('\n', pos); line = st[pos:line_end]
    if line.startswith('character\tsub_faction'):
        new = re.sub(r'^(character\tsub_faction\s+\w+,\s*)', r'\g<1>%s, ' % nm, line)
    else:
        new = line.replace('character\t', 'character\t%s, ' % nm, 1)
    print(' ', line.strip()[:60], '->', new.strip()[:70]); st = st[:pos] + new + st[line_end:]
open(SOUT, 'w', encoding='latin-1', newline='').write(st)
