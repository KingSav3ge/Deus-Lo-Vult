"""Static checks for dlva_ai_armies.nut: no base/delete identifiers, every local function defined before first use."""
import re, sys
t = open(sys.argv[1], encoding='utf-8').read()
code = re.sub(r'"(?:\.|[^"\\n])*"', '""', t)
code = re.sub(r'//[^\n]*', '', code)
L = code.splitlines()
defs = {}
for i, l in enumerate(L):
    m = re.match(r'\s*local function (\w+)', l)
    if m: defs.setdefault(m.group(1), i)
bad = [(n, i + 1, d + 1) for n, d in defs.items() for i, l in enumerate(L[:d]) if re.search(r'\b%s\s*\(' % n, l)]
b, dl = len(re.findall(r'\bbase\b', code)), len(re.findall(r'\bdelete\b', code))
print('local functions', len(defs), '| used before defined', bad, '| base', b, '| delete', dl)
sys.exit(1 if bad or b or dl else 0)
