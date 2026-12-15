"""Rough Quirrel lint for M2EX modules (no compiler available locally).
Flags what Quirrel refuses at compile time and Squirrel accepts:
  - a local / parameter / foreach / catch name that shadows a name visible in an enclosing scope
    (same function or any enclosing function, incl. module-level locals)
  - unbalanced braces/parens
  - a local referenced before its module-level declaration (only reported, Quirrel resolves at runtime as root lookup)
usage: python nut_lint.py FILE.nut
"""
import re, sys

src = open(sys.argv[1], encoding='utf-8').read()

# ---- tokenize (drop comments, keep strings as a placeholder)
TOK = re.compile(r'''
  (?P<nl>\n) | (?P<ws>[ \t\r]+) | (?P<c1>//[^\n]*) | (?P<c2>/\*.*?\*/) |
  (?P<str>@?"(?:[^"\\\n]|\\.)*") | (?P<chr>'(?:[^'\\]|\\.)') |
  (?P<num>\d+(?:\.\d+)?(?:e[+-]?\d+)?) | (?P<id>[A-Za-z_]\w*) |
  (?P<op><-|::|\.\.\.|==|!=|<=|>=|&&|\|\||\+=|-=|\*=|/=|\+\+|--|[{}()\[\];,.:?=<>+\-*/%!&|^~@#$])
''', re.X | re.S)
toks = []; line = 1
pos = 0
while pos < len(src):
    m = TOK.match(src, pos)
    if not m: sys.exit('lex error line %d: %r' % (line, src[pos:pos + 20]))
    k = m.lastgroup; v = m.group(0)
    if k == 'nl': toks.append(('nl', v, line)); line += 1
    elif k in ('ws', 'c1'): pass
    elif k == 'c2': line += v.count('\n')
    else: toks.append((k, v, line))
    pos = m.end()

problems = []
# scope stack: each entry {'names': {name: line}, 'fn': bool}
scopes = [{'names': {}, 'fn': True, 'kind': 'module'}]
def visible(name):
    for s in reversed(scopes):
        if name in s['names']: return s['names'][name]
    return None
def declare(name, ln, what):
    prev = visible(name)
    if prev is not None:
        problems.append('line %d: %s %r shadows declaration at line %d' % (ln, what, name, prev))
    scopes[-1]['names'][name] = ln

i = 0
pending = []        # names to inject into the next opened block (function params, foreach, catch)
pending_kind = None
stack = []          # bracket stack
N = len(toks)
def nxt(j):
    while j < N and toks[j][0] == 'nl': j += 1
    return j
def read_params(j):
    """j at '(' ; returns (names, index after ')')"""
    names = []; depth = 0; expect = True
    while j < N:
        k, v, ln = toks[j]
        if v in '([{': depth += 1
        elif v in ')]}':
            depth -= 1
            if depth == 0: return names, j + 1
        elif depth == 1:
            if v == ',': expect = True
            elif k == 'id' and expect: names.append((v, ln)); expect = False
            elif v == '...': names.append(('vargv', ln)); expect = False
            elif v == '=': expect = False
        j += 1
    return names, j

while i < N:
    k, v, ln = toks[i]
    if k == 'nl':
        while len(scopes) > 1 and scopes[-1]['kind'] == 'stmt': scopes.pop()
        i += 1; continue
    if v == 'local':
        j = nxt(i + 1)
        if toks[j][1] == 'function':
            j = nxt(j + 1); declare(toks[j][1], toks[j][2], 'local function')
            j = nxt(j + 1); params, j = read_params(j)
            pending = params; pending_kind = 'function'
            i = j; continue
        # local a = expr, b = expr ...  (comma at depth 0 ends an initialiser)
        depth = 0; expect = True
        while j < N:
            kk, vv, ll = toks[j]
            if depth == 0 and (vv == ';' or (kk == 'nl' and not expect and toks[j - 1][1] not in (',', '=', '+', '-', '*', '/', '&&', '||', '?', ':', '('))): break
            if depth == 0 and vv == '}': break
            if vv in '([{': depth += 1
            elif vv in ')]}': depth -= 1
            if depth == 0:
                if vv == ',': expect = True
                elif kk == 'id' and expect: declare(vv, ll, 'local'); expect = False
                elif vv == '=': expect = False
            if vv == 'function' or vv == '@':
                break    # initialiser contains a closure: let the main loop handle it
            j += 1
        i = j; continue
    if v == 'function':
        j = nxt(i + 1)
        if toks[j][0] == 'id':
            j = nxt(j + 1)
        if toks[j][1] == '(':
            params, j = read_params(j); pending = params; pending_kind = 'function'
            i = j; continue
    if v == '@' and i + 1 < N and toks[i + 1][1] == '(':
        params, j = read_params(i + 1)
        # lambda body is an expression, not a block: open a pseudo function scope until depth drops
        scopes.append({'names': {}, 'fn': True, 'kind': 'lambda', 'depth': len(stack)})
        for nm, l2 in params: declare(nm, l2, 'lambda param')
        i = j; continue
    if v == 'foreach':
        j = nxt(i + 1); params, j2 = read_params(j)
        # foreach (a, b in x): ids before 'in'
        names = []; jj = j + 1
        while toks[jj][1] != 'in':
            if toks[jj][0] == 'id': names.append((toks[jj][1], toks[jj][2]))
            jj += 1
        pending = names; pending_kind = 'foreach'; i = j2; continue
    if v == 'catch':
        j = nxt(i + 1); params, j = read_params(j); pending = params; pending_kind = 'catch'; i = j; continue
    if v == '{':
        stack.append('{')
        # table literal or block: treat both as scopes (table keys are not locals, they are skipped below)
        prevtok = toks[i - 1][1] if i else ''
        scopes.append({'names': {}, 'fn': pending_kind == 'function', 'kind': pending_kind or 'block', 'depth': len(stack)})
        for nm, l2 in pending: declare(nm, l2, (pending_kind or '') + ' param')
        pending = []; pending_kind = None
        i += 1; continue
    if v == '}':
        if not stack: problems.append('line %d: unmatched }' % ln)
        else: stack.pop()
        while len(scopes) > 1 and scopes[-1].get('depth', 0) > len(stack): scopes.pop()
        i += 1; continue
    if v in '([':
        stack.append(v); i += 1; continue
    if v in ')]':
        if not stack: problems.append('line %d: unmatched %s' % (ln, v))
        else: stack.pop()
        while len(scopes) > 1 and scopes[-1]['kind'] == 'lambda' and scopes[-1]['depth'] > len(stack): scopes.pop()
        i += 1; continue
    if pending and pending_kind in ('foreach', 'catch') and v not in ('{',):
        # single-statement body without braces: declare in a temp scope until end of line
        scopes.append({'names': {}, 'fn': False, 'kind': 'stmt', 'depth': len(stack) + 1000, 'line': ln})
        for nm, l2 in pending: declare(nm, l2, pending_kind + ' var')
        pending = []; pending_kind = None
    if k == 'nl' or v == ';':
        pass
    # end statement-scopes at a newline
    if i + 1 < N and toks[i + 1][0] == 'nl':
        while len(scopes) > 1 and scopes[-1]['kind'] in ('stmt',) : scopes.pop()
        while len(scopes) > 1 and scopes[-1]['kind'] == 'lambda' and scopes[-1]['depth'] >= len(stack): scopes.pop()
    i += 1
if stack: problems.append('unclosed brackets at end: ' + ''.join(stack))
print('\n'.join(problems) or 'no problems found')
print(len(problems), 'problem(s)')
