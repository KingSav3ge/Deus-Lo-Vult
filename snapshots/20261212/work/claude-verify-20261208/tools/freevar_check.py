"""Quirrel resolves bare identifiers at compile time: a name that is not a local, parameter, const, enum or
declared function fails the module ('Unknown variable'). Flags bare names never declared in the file
(ordering not checked; quirrel_check.py does forward use). usage: py freevar_check.py FILE.nut..."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from strip import strip
KW = set('''local function return if else while for foreach in do break continue switch case default try catch throw
class extends constructor null true false typeof instanceof this static const enum yield resume clone delete
base let rawcall __FILE__ __LINE__ not'''.split())
BUILTIN = set('''print println error getroottable getconsttable setroottable array seterrorhandler setdebughook assert
type callee getstackinfos newthread suspend collectgarbage resurrectunreachable getobjflags min max abs floor
ceil sqrt sin cos rand srand format regexp blob vargv'''.split())
STR = re.compile(r'@"(?:""|[^"])*"|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
for p in sys.argv[1:]:
    t = open(p, encoding='utf-8', errors='replace').read()
    t = strip(t)
    decl = set()
    decl |= set(re.findall(r'\blocal\s+function\s+(\w+)', t))
    decl |= set(re.findall(r'\bfunction\s+(\w+)\s*\(', t))
    for m in re.finditer(r'\b(?:local|let)\s+([^;\n=]+?)(?:=|;|\n|$)', t):
        decl |= set(re.findall(r'(?:^|,)\s*(\w+)', m.group(1)))
    for m in re.finditer(r'\blocal\s+(\w+(?:\s*=[^,\n]*)?(?:\s*,\s*\w+\s*(?:=[^,\n]*)?)*)', t):
        decl |= set(re.findall(r'(?:^|,)\s*(\w+)', m.group(1)))
    for m in re.finditer(r'(?:function\s*\w*|@)\s*\(([^)]*)\)', t):
        decl |= set(re.findall(r'(\w+)\s*(?:=[^,]*)?(?:,|$)', m.group(1)))
    for m in re.finditer(r'\bforeach\s*\(\s*(\w+)\s*(?:,\s*(\w+))?\s+in', t):
        decl |= {x for x in m.groups() if x}
    decl |= set(re.findall(r'\bcatch\s*\(\s*(\w+)', t))
    decl |= set(re.findall(r'\b(?:const|enum|class)\s+(\w+)', t))
    decl |= set(re.findall(r'\bfor\s*\(\s*local\s+(\w+)', t))
    bad = {}
    for i, line in enumerate(t.split('\n')):
        for m in re.finditer(r'(?<![\w.$:])([A-Za-z_]\w*)\b', line):
            n = m.group(1)
            if n in KW or n in BUILTIN or n in decl:
                continue
            rest = line[m.end():]
            if re.match(r'\s*(=(?!=)|<-|:(?!:))', rest):
                continue  # table key / slot creation
            pre = line[:m.start()]
            if re.search(r'\d$', pre):
                continue
            bad.setdefault(n, []).append(i + 1)
    print('== %s: %d' % (p.replace('\\', '/').split('/')[-1], len(bad)))
    for n, ls in sorted(bad.items()):
        print('   %-30s %s' % (n, ls[:6]))
