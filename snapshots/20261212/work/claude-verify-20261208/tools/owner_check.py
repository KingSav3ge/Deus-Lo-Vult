"""Second pass: names that exist in api.d.nut only as members of a global table (::game, ::stratMap, ::events...)
or only on one class, used on a receiver that is not that table. Catches f.religionName (only game.religionName).
usage: py owner_check.py API.d.nut FILE.nut..."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strip import strip
import collections
src = open(sys.argv[1], encoding='utf-8', errors='replace').read()
owners = collections.defaultdict(set)
cur = None
for l in src.split('\n'):
    m = re.match(r'^class (\w+)', l) or re.match(r'^::([\w.]+) <- \{', l)
    if m:
        cur = m.group(1); continue
    if cur is None:
        continue
    m = re.match(r'^\s+(?:static\s+)?function (\w+)\s*\(', l) or re.match(r'^\s+(\w+) = ', l)
    if m:
        owners[m.group(1)].add(cur)
GLOBAL = lambda o: o[0].islower() or o in ('Enum',)
STR = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
for p in sys.argv[2:]:
    t = open(p, encoding='utf-8', errors='replace').read()
    lines = strip(t).split(chr(10))
    hits = collections.OrderedDict()
    for i, l in enumerate(lines):
        for m in re.finditer(r'(::)?([A-Za-z_][\w]*)((?:\.[A-Za-z_]\w*)*)\.([A-Za-z_]\w*)', l):
            recv = (m.group(2) + m.group(3)).lstrip(':')
            name = m.group(4)
            o = owners.get(name)
            if not o:
                continue
            if all(GLOBAL(x) for x in o):
                tables = {x for x in o}
                if recv in tables or any(recv.endswith(x.split('.')[-1]) for x in tables) or recv in ('getroottable()',):
                    continue
                hits.setdefault('%s.%s (only on %s)' % (recv, name, ','.join(sorted(o))), []).append(i + 1)
    print('== %s: %d' % (p.replace('\\', '/').split('/')[-1], len(hits)))
    for k, ls in hits.items():
        print('   %-60s %s' % (k, ls[:5]))
