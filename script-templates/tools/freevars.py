"""Rough Quirrel free-variable check (Quirrel refuses unknown names at compile time).
Reports identifiers that are never declared anywhere in the file (local/let/const/function/param/
foreach/catch/enum) and are not keywords, builtins, or reached through '.' / '::' / table keys.
usage: python freevars.py [--strict] FILE.nut [...]
--strict accepts only println, getroottable and require as root names: the ones DLVA's modules are known to use in game.
It also lists names that may well exist (type, assert, the UI constants), so read it as a list to check, not of errors."""
import re, sys
KW = set("""base break case catch class clone const constructor continue default delete else enum extends false for
foreach function if in instanceof let local null resume return static switch this throw true try typeof while yield
__FILE__ __LINE__ rawcall""".split())
BUILTIN = set("""println print getroottable require assert type array callee getconsttable setroottable
ROBJ_SOLID ROBJ_TEXT ROBJ_BOX ROBJ_IMAGE ROBJ_TEXTAREA S_HOVER S_ACTIVE FLOW_HORIZONTAL FLOW_VERTICAL ALIGN_CENTER
SIZE_TO_CONTENT FMT_KEEP_SPACES FMT_IGNORE_TAGS FFT_SHADOW FFT_GLOW MR_AREA vargv""".split())
TOK = re.compile(r'''(?P<nl>\n)|(?P<ws>[ \t\r]+)|(?P<c1>//[^\n]*)|(?P<c2>/\*.*?\*/)|(?P<str>[@$]?"(?:[^"\\]|\\.)*")|
(?P<chr>'(?:[^'\\]|\\.)')|(?P<num>0x[0-9a-fA-F]+|\d+(?:\.\d+)?(?:e[+-]?\d+)?)|(?P<id>[A-Za-z_]\w*)|(?P<op>::|\?\.|\S)''', re.X | re.S)
args = [a for a in sys.argv[1:] if a != '--strict']
if '--strict' in sys.argv: BUILTIN = {'println', 'getroottable', 'require'}
bad = 0
for path in args:
    src = open(path, encoding='utf-8').read()
    toks, line = [], 1
    for m in TOK.finditer(src):
        k, v = m.lastgroup, m.group(0)
        if k == 'nl': line += 1; toks.append(('nl', 'NL', line)); continue
        if k in ('ws', 'c1'): continue
        if k == 'c2': line += v.count('\n'); continue
        if k == 'str': line += v.count('\n')
        toks.append((k, v, line))
    decl = set()
    for i, (k, v, ln) in enumerate(toks):
        if k != 'id': continue
        p = toks[i - 1][1] if i else ''
        if p in ('local', 'let', 'const', 'function', 'enum', 'class', 'foreach_var'): decl.add(v)
        if p == 'function' or (p == '(' and i > 1 and toks[i - 2][1] == 'function'): decl.add(v)
    # local a = 1, b = 2 / let { a, b } = ...
    for i, (k, v, ln) in enumerate(toks):
        if v in ('local', 'let'):
            depth, j = 0, i + 1
            while j < len(toks) and not (depth <= 0 and toks[j][1] in ('NL', ';')):
                t = toks[j][1]
                if t in '([{': depth += 1
                elif t in ')]}': depth -= 1
                if toks[j][0] == 'id' and ((depth == 0 and toks[j - 1][1] == ',') or (depth == 1 and toks[i + 1][1] == '{' and toks[j - 1][1] in ('{', ','))): decl.add(toks[j][1])
                j += 1
    # params: identifiers inside "function name? ( ... )" and "@( ... )"; foreach (a, b in); catch (e)
    for i, (k, v, ln) in enumerate(toks):
        if v in ('function', '@', 'catch', 'foreach'):
            j = i + 1
            if j < len(toks) and toks[j][0] == 'id' and v == 'function': j += 1
            if j < len(toks) and toks[j][1] == '(':
                depth, j = 0, j
                while j < len(toks):
                    t = toks[j][1]
                    if t == '(': depth += 1
                    elif t == ')':
                        depth -= 1
                        if depth == 0: break
                    elif depth == 1 and toks[j][0] == 'id' and toks[j - 1][1] in ('(', ','):
                        decl.add(toks[j][1])
                    if v == 'foreach' and t == 'in': break
                    j += 1
    for i, (k, v, ln) in enumerate(toks):
        if k != 'id' or v in KW or v in BUILTIN or v in decl: continue
        p = toks[i - 1][1] if i else ''
        n = toks[i + 1][1] if i + 1 < len(toks) else ''
        if p in ('.', '::', '$') or (p == '?' and toks[i - 2][1] == '.'): continue
        if n in ('=', '<-') and p in ('{', ',', 'NL') : continue   # table slot
        if n == '=' and p not in ('(', '[', 'return', '?', ':'):  # slot or assignment to a declared name
            # inside table literals keys are 'x = ...'; outside it is an assignment to an undeclared name
            pass
        if n == '=' : continue
        if p == '?.' : continue
        print('%s:%d: free name %s' % (path, ln, v)); bad += 1
sys.exit(1 if bad else 0)
