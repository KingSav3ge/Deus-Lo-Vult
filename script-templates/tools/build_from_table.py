"""TEMPLATE: generate a Squirrel data table from a human-edited pipe table, validated against the live mod.
DLVA builds formable_nations / colonies_and_revolts / technology_spread / prestige_victories this way: people edit a .txt table,
the tool checks every faction and region name against the live data files, and writes the module from a
.template.nut that holds the logic and a /*DATA*/ marker. Nobody hand-edits the generated data.

usage: python build_from_table.py TABLE.txt MODULE.template.nut OUT.nut MOD_DATA_DIR

TABLE.txt, one row per line, '#' comments, '|' separated. Example columns (formables):
  id | display name | formers (comma list) | required region groups "Label: R1, R2; Label2: R3" | money
  spain | Spain | castile, aragon | Castile: Burgos_Province, Toledo_Province; Aragon: Zaragoza_Province | 5000
"""
import sys, os, re, unicodedata
TABLE, TPL, OUT, D = sys.argv[1:5]
CAMPAIGN = r'world\maps\campaign\imperial_campaign'          # <your campaign folder>
def rd(p):
    b = open(p, 'rb').read()
    if b[:2] in (b'\xff\xfe', b'\xfe\xff'): return b.decode('utf-16')
    try: return b.decode('utf-8-sig')
    except UnicodeDecodeError: return b.decode('latin-1')
# names reach the engine as literal text: keep them ASCII
def asc(t): return unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
strat = rd(os.path.join(D, CAMPAIGN, 'descr_strat.txt'))
owner, cur = {}, None                       # region -> faction that holds it at the start
for l in strat.splitlines():
    if 'start of regions section' in l: break
    m = re.match(r'^faction\s+(\w+)', l)
    if m: cur = m.group(1)
    m = re.match(r'^\s*region\s+(\S+)', l)
    if m and cur: owner[m.group(1)] = cur
FACTIONS = set(re.findall(r'(?m)^faction\s+(\w+)', rd(os.path.join(D, 'descr_sm_factions.txt'))))
def sq(s): return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'
def sql(xs): return '[' + ', '.join(sq(x) for x in xs) + ']'
err, rows = [], []
for n, l in enumerate(open(TABLE, encoding='utf-8'), 1):
    if l.startswith('#') or not l.strip(): continue
    c = [x.strip() for x in l.rstrip('\n').split('|')]
    if len(c) != 5: err.append('line %d: expected 5 columns' % n); continue
    fid, name, formers, req, money = c
    formers = [x.strip() for x in formers.split(',') if x.strip()]
    for x in formers:
        if x not in FACTIONS: err.append('line %d: faction %s not in descr_sm_factions' % (n, x))
    groups = []
    for g in req.split(';'):
        lab, rs = g.split(':', 1); rs = [r.strip() for r in rs.split(',') if r.strip()]
        for r in rs:
            if r not in owner: err.append('line %d: region %s not a settled region in descr_strat' % (n, r))
        groups.append((asc(lab.strip()), rs))
    rows.append((fid, asc(name), formers, groups, int(money)))
if err: print('\n'.join('ERROR ' + e for e in err)); sys.exit(1)
data = ['local TABLE = [']
for fid, name, formers, groups, money in rows:
    gs = ', '.join('{ label = %s, regions = %s }' % (sq(a), sql(b)) for a, b in groups)
    data.append('    { id = %s, name = %s, formers = %s, groups = [%s], money = %d },' % (sq(fid), sq(name), sql(formers), gs, money))
data.append(']')
tpl = open(TPL, encoding='utf-8').read(); assert '/*DATA*/' in tpl, 'template needs a /*DATA*/ marker'
open(OUT, 'w', encoding='utf-8', newline='\n').write(tpl.replace('/*DATA*/', '\n'.join(data)))
print('wrote %s: %d rows' % (OUT, len(rows)))
