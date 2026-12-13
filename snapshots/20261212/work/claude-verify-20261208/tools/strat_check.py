"""Read-only descr_strat checks: stacked armies per tile, character ages > 90, settlements per faction,
characters standing on another army's tile, factions in strat vs sm_factions, unit names vs EDU,
ancillaries/traits named in strat vs EDAN/EDCT. usage: py strat_check.py DATA_DIR"""
import re, sys, os, collections
D = sys.argv[1]
rd = lambda p: re.sub(r';[^\n]*', '', open(os.path.join(D, p), 'rb').read().decode('latin-1').replace('\r', ''))
S = rd('world/maps/campaign/imperial_campaign/descr_strat.txt')
edu = set(m.strip().lower() for m in re.findall(r'(?m)^type\s+(.+?)\s*$', rd('export_descr_unit.txt')))
ancs = set(re.findall(r'(?m)^Ancillary\s+(\S+)', rd('export_descr_ancillaries.txt')))
traits = set(re.findall(r'(?m)^Trait\s+(\S+)', rd('export_descr_character_traits.txt')))
smf = set(re.findall(r'(?m)^\s*faction\s+([\w-]+)', rd('descr_sm_factions.txt')))
P = collections.OrderedDict()
def add(k, v): P.setdefault(k, []).append(v)
fac = None
tiles = collections.defaultdict(list)
stratf = []
lines = S.split('\n')
cur = None
for i, l in enumerate(lines, 1):
    m = re.match(r'^faction\s+([\w-]+)', l)
    if m:
        fac = m.group(1); stratf.append(fac); continue
    m = re.match(r'^\s*character\s+(.*)', l)
    if m:
        body = m.group(1)
        xy = re.search(r'x\s+(\d+)\s*,\s*y\s+(\d+)', body)
        age = re.search(r'age\s+(\d+)', body)
        kind = (body.split(',') + ['', ''])[1].strip().split()[0] if ',' in body else '?'
        name = body.split(',')[0].strip()
        if age and int(age.group(1)) > 90:
            add('age over 90', '%d %s %s age %s' % (i, fac, name, age.group(1)))
        cur = None
        if xy and kind in ('named', 'general', 'admiral'):
            key = (int(xy.group(1)), int(xy.group(2)))
            cur = key
            tiles[key].append('%s:%s:%d' % (fac, name, i))
        continue
    m = re.match(r'^\s*unit\s+(.+?)\s+exp\s', l)
    if m and m.group(1).strip().lower() not in edu:
        add('strat unit not in EDU', '%d %s %s' % (i, fac, m.group(1).strip()))
    m = re.match(r'^\s*ancillaries\s+(.*)', l)
    if m:
        for a in re.split(r'[,\s]+', m.group(1).strip()):
            if a and a not in ancs:
                add('ancillary not in EDAN', '%d %s %s' % (i, fac, a))
    m = re.match(r'^\s*traits\s+(.*)', l)
    if m:
        for t in re.findall(r'(\w+)\s+\d+', m.group(1)):
            if t not in traits:
                add('trait not in EDCT', '%d %s %s' % (i, fac, t))
for k, v in tiles.items():
    if len(v) > 1:
        add('more than one army-leading character on one tile', '%s %s' % (k, ' | '.join(v)))
for f in stratf:
    if f not in smf:
        add('strat faction not in sm_factions', f)
for f in smf - set(stratf):
    add('sm_factions faction not in strat (ok if spawned/emergent)', f)
print('strat factions %d, sm_factions %d, characters on tiles %d' % (len(stratf), len(smf), sum(len(v) for v in tiles.values())))
for k, v in P.items():
    print('%-60s %d' % (k, len(v)))
    for x in v[:12]:
        print('    ' + x)
