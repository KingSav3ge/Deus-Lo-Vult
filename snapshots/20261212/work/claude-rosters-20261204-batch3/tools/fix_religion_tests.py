"""Rewrite EDB region_religion tests on lines gated to a faction whose faith changed.
usage: python fix_religion_tests.py EDB_IN EDB_OUT
Lines listing only moved factions get the new faith test; mixed lists are split into the unmoved factions'
line plus one twin line per moved faction."""
import sys, re
MOVES = {'cilicia': ('orthodox', 'oriental', 40), 'mongols': ('pagan', 'tengriism', 60), 'cumans': ('pagan', 'tengriism', 60),
         'makuria': ('orthodox', 'oriental', 50), 'zagwe': ('orthodox', 'oriental', 50)}
src, dst = sys.argv[1:3]
t = open(src, encoding='utf-8', errors='surrogateescape', newline='').read()
NL = '\r\n' if '\r\n' in t else '\n'
cnt = {'n': 0, 'mixed': 0}
def rel_sub(line, old, new, thr):
    return re.sub(r'(?<!not )region_religion\s+%s\s+\d+' % old, 'region_religion %s %d' % (new, thr), line)
def fix(m):
    line = m.group(0)
    cr = '\r' if line.endswith('\r') else ''
    body = line[:-1] if cr else line
    fm = re.search(r'requires\s+factions\s*\{([^}]*)\}', body)
    if not fm: return line
    fs = [x.strip() for x in fm.group(1).split(',') if x.strip()]
    moved = [f for f in fs if f in MOVES]
    if not moved: return line
    if not any(re.search(r'(?<!not )region_religion\s+%s\s+\d+' % MOVES[f][0], body) for f in moved): return line
    if len(moved) == len(fs) and len({MOVES[f] for f in moved}) == 1:
        cnt['n'] += 1
        return rel_sub(body, *MOVES[moved[0]]) + cr
    cnt['mixed'] += 1
    keep = [f for f in fs if f not in MOVES]
    out = []
    if keep: out.append(body.replace(fm.group(0), 'requires factions { ' + ', '.join(keep) + ', }', 1))
    for f in moved:
        out.append(rel_sub(body.replace(fm.group(0), 'requires factions { ' + f + ', }', 1), *MOVES[f]))
    return (cr + '\n').join(out) + cr
t = re.sub(r'(?m)^[^\n]*requires[^\n]*', fix, t)
open(dst, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(t)
print('rewritten', cnt['n'], 'split', cnt['mixed'])
