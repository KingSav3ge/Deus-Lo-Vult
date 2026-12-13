"""Run after build_region_tags.py. EDB half of the region-tag stage, on the LIVE EDB.
1. 14 level lines `F and governor ... or X [or Y]` that name metropolis: repeat `and F and governor` after each `or` term, so the
   culture and governor checks hold under any evaluation order. No parentheses: no M2TW mod here uses them.
2. stage-region-tags-b2 also cuts the 15 america +8 bonuses to +2. stage-region-tags keeps +8."""
import re, itertools, hashlib, json, shutil, os, sys
sys.path.insert(0, 'tools'); import metropolis_survey as m
REL = '/export_descr_buildings.txt'; raw = open(m.M + REL, 'rb').read(); T = raw.decode('latin-1').splitlines(keepends=True)
h = lambda b: hashlib.sha256(b).hexdigest()
def parse(c):  # tokens joined by and/or
    return re.split(r'\s+(and|or)\s+', c.strip())
def ev(tok, env, mode):
    v = [env[x] for x in tok[0::2]]; o = tok[1::2]
    if mode == 'ltr':
        r = v[0]
        for op, x in zip(o, v[1:]): r = (r and x) if op == 'and' else (r or x)
        return r
    if mode == 'rtl':
        r = v[-1]
        for op, x in zip(reversed(o), reversed(v[:-1])): r = (x and r) if op == 'and' else (x or r)
        return r
    r = False; a = v[0]
    for op, x in zip(o, v[1:]):
        if op == 'and': a = a and x
        else: r = r or a; a = x
    return r or a
n = 0
for i, l in enumerate(T):
    if i < 10 or 'metropolis' not in l or not re.search(r'\bor\b', l): continue
    x = re.match(r'(\s*\S+ (?:city |castle )?\s*requires )(factions \{[^}]*\})(.*?)(\s*)$', l, re.S); F = x[2]; body = re.sub(r'\s+', ' ', x[3]).strip()
    G = 'event_counter governor_present 1'; assert body.startswith('and ' + G + ' and '), l
    terms = re.split(r' or ', body[len('and ' + G + ' and '):]); assert all(' and ' not in t for t in terms), terms
    guard = ' and ' + F + ' and ' + G
    cond = F + ' and ' + G + ' and ' + terms[0] + ''.join(' or ' + t + guard for t in terms[1:])
    old = parse(F + ' ' + body); tok = parse(cond); names = sorted(set(tok[0::2])); bad_old = set()
    for vals in itertools.product([0, 1], repeat=len(names)):
        env = dict(zip(names, vals)); want = bool(env[F] and env[G] and any(env[t] for t in terms))
        for mode in ('ltr', 'rtl', 'andfirst'):
            got = bool(ev(tok, env, mode))  # 3-term lines: a right-to-left engine may only be too strict, never too loose
            assert got == want or (mode == 'rtl' and len(terms) == 3 and want and not got), (l, mode, env)
            if bool(ev(old, env, mode)) != want: bad_old.add(mode)
    T[i] = x[1] + cond + x[4]; n += 1; print(i + 1, l.split()[0], 'terms', len(terms), 'old line wrong under', sorted(bad_old))
assert n == 14, n
base = ''.join(T); low, k = re.subn(r'(?m)^(\s*(?:happiness|law|population_loyalty)_bonus bonus )8(\s+requires factions \{[^}]*\}\s+and hidden_resource america\s*)$', r'\g<1>2\2', base); assert k == 15, k
if os.path.isdir('stage-region-tags-b2'): shutil.rmtree('stage-region-tags-b2')
shutil.copytree('stage-region-tags', 'stage-region-tags-b2')
for st, t in (('stage-region-tags', base), ('stage-region-tags-b2', low)):
    b = t.encode('latin-1'); open(st + '/data' + REL, 'wb').write(b); B = json.load(open(st + '/BASE.json')); B['base'][REL] = h(raw); json.dump(B, open(st + '/BASE.json', 'w'), indent=1)
    print(st, 'EDB', h(raw)[:8], '->', h(b)[:8])
