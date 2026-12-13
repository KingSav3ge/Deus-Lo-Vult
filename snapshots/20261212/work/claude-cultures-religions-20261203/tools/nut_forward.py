"""List module-level locals that are used on a line before their declaration (runtime 'index does not exist').
usage: python nut_forward.py FILE.nut"""
import re, sys
lines = open(sys.argv[1], encoding='utf-8').read().split('\n')
STR = re.compile(r'"(?:[^"\\]|\\.)*"')
clean = [STR.sub('""', re.sub(r'//.*', '', l)) for l in lines]
decl = {}
for n, l in enumerate(clean, 1):
    if l.startswith(' ') or l.startswith('\t'): continue
    m = re.match(r'local\s+function\s+(\w+)', l)
    if m: decl.setdefault(m.group(1), n); continue
    if l.startswith('local '):
        depth = 0; cur = ''; parts = []
        for ch in l[6:]:
            if ch in '([{': depth += 1
            elif ch in ')]}': depth -= 1
            if ch == ',' and depth == 0: parts.append(cur); cur = ''
            else: cur += ch
        parts.append(cur)
        for p in parts:
            mm = re.match(r'\s*(\w+)', p)
            if mm: decl.setdefault(mm.group(1), n)
hits = 0
for n, l in enumerate(clean, 1):
    for m in re.finditer(r'(?<![\.\w:])(\w+)\b', l):
        w = m.group(1)
        if w in decl and n < decl[w]:
            after = l[m.end():].lstrip()
            if after.startswith('=') and not after.startswith('=='): continue   # table key
            print('%d: %s used before its declaration on line %d | %s' % (n, w, decl[w], l.strip()[:110])); hits += 1
print(hits, 'forward use(s)')
