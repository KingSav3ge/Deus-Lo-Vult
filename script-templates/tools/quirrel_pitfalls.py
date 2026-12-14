"""Static check for the Quirrel/M2EX mistakes that broke DLVA modules at compile or run time.
usage: python quirrel_pitfalls.py FILE.nut [...]      exit 1 if anything is found.
Not a parser: it reports lines to look at. Run nut_lint.py and freevars.py too.
Checks:
  base       'base' as identifier, parameter or table key (reserved word; the whole module fails to compile;
             DLVA's grain v4 died on 'base = ...' inside a table, which older checks missed)
  find       .find( on a string or array (Quirrel has .indexof; .find throws, often silently inside try)
  seaaccess  Faction.hasSeaAccess (read false for every faction in DLVA; test the settlements for a port)
  onestring  runScriptCommand("one string") (it takes two: the command, and the rest of the line)
  delete     'delete t[k]' (refused by M2EX; use t.$rawdelete(k))
  campaign   ::campaign.<x> (there is no root campaign table; use ::Campaign.current())
  unitname   writing <unitType>.name = ... (the EDU key the save stores; write displayName)
  hoist      a local function called above the line that defines it (no hoisting)
"""
import re, sys
bad = 0
def strip(line):
    out, q, i = [], None, 0
    while i < len(line):
        c = line[i]
        if q:
            if c == '\\': i += 2; continue
            if c == q: q = None
            out.append(' '); i += 1; continue
        if c in '"\'': q = c; out.append(' '); i += 1; continue
        if line.startswith('//', i): break
        out.append(c); i += 1
    return ''.join(out)
for path in sys.argv[1:]:
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n')
    code = [strip(l) for l in lines]
    defined = {}
    for n, l in enumerate(code, 1):
        m = re.search(r'\blocal\s+function\s+(\w+)', l) or re.search(r'\blocal\s+(\w+)\s*=\s*(?:function|@\()', l)
        if m: defined.setdefault(m.group(1), n)
    for n, l in enumerate(code, 1):
        hits = []
        if re.search(r'(?<![\w.$])base\b(?!\s*\.)', l) and not re.search(r'\bbase_\w', l): hits.append('base')
        if re.search(r'\.find\s*\(', l): hits.append('find')
        if re.search(r'\bhasSeaAccess\b', lines[n - 1].split('//')[0]): hits.append('seaaccess')
        if re.search(r'runScriptCommand\s*\([^(),]*\)', l): hits.append('onestring')
        if re.search(r'(?<![\w$])delete\s', l): hits.append('delete')
        if re.search(r'::campaign\.', l): hits.append('campaign')
        if re.search(r'\b(?:ut|unitType|utype|type|t)\.name\s*=(?!=)', l): hits.append('unitname')
        for name, dn in defined.items():
            if dn > n and re.search(r'(?<![\w.])' + name + r'\s*\(', l) and not re.search(r'function\s+' + name, l):
                # top-level call before definition (calls inside later-called functions are fine; check by eye)
                hits.append('hoist?' + name)
        for h in hits:
            print('%s:%d: %s: %s' % (path, n, h, lines[n - 1].strip()[:120])); bad += 1
sys.exit(1 if bad else 0)
