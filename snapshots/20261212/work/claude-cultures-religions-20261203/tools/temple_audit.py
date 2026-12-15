"""Which faith-pushing trees can each faction build, and which faith do they push?
usage: python temple_audit.py [DATA_DIR]"""
import re, sys, os, collections
D = sys.argv[1] if len(sys.argv) > 1 else r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
edb = open(os.path.join(D, 'export_descr_buildings.txt'), encoding='utf-8', errors='surrogateescape').read()
sm = open(os.path.join(D, 'descr_sm_factions.txt'), encoding='utf-8', errors='surrogateescape').read()
fac = {}
for b in re.split(r'(?m)^(?=faction\s)', sm):
    m = re.match(r'faction\s+(\S+)', b)
    if not m: continue
    c = re.search(r'(?m)^\s*culture\s+(\S+)', b); r = re.search(r'(?m)^\s*religion\s+(\S+)', b)
    fac[m.group(1)] = (c.group(1) if c else '?', r.group(1) if r else '?')
cultures = set(c for c, _ in fac.values())
trees = {}
for b in re.split(r'(?m)^(?=building\s)', edb):
    m = re.match(r'building\s+(\S+)', b)
    if not m: continue
    rel = re.search(r'(?m)^\s*religion\s+(\S+)', b)
    if 'religion_level' not in b: continue
    who = set()
    for lm in re.finditer(r'(?m)^\s{8}\S+\s+(?:city|castle)\s+requires\s+factions\s*\{([^}]*)\}', b):
        who |= {x.strip() for x in lm.group(1).split(',') if x.strip()}
    trees[m.group(1)] = (rel.group(1) if rel else '-', who)
def can(f, who):
    c = fac[f][0]
    return f in who or c in who or 'all' in who
by = collections.defaultdict(list)
for f, (c, r) in sorted(fac.items()):
    pushes = sorted({(t, tr[0]) for t, tr in trees.items() if can(f, tr[1])})
    bad = [x for x in pushes if x[1] != r]
    good = [x for x in pushes if x[1] == r]
    if bad or not good:
        print('%-36s %-18s %-10s pushes own: %s | other: %s' % (f, c, r, ','.join(t for t, _ in good) or 'NONE', ', '.join('%s(%s)' % x for x in bad)))
