"""Settlements whose faction_creator is apachean (nativeindian culture) but whose owner is not a
nativeindian-culture faction get the owner as creator: the creator sets the settlement's culture and models.
Includes norse_greenland's 3 Norse farms (Map thread report) and African, Andean, Caribbean, Russian holdings.
usage: greenland_creator.py LIVE_DATA OUT_DATA"""
import re, sys, os
L, O = sys.argv[1:3]
C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
sm = open(L + '/descr_sm_factions.txt', encoding='latin-1').read()
cul = {}
for blk in re.split(r'(?m)^faction\s+', sm)[1:]:
    f = blk.split()[0]; m = re.search(r'(?m)^\s*culture\s+(\S+)', blk)
    if m: cul[f] = m.group(1)
assert cul['apachean'] == 'nativeindian'
t = open(L + C, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
lines = t.split(nl); fac = None; out = []
for i, l in enumerate(lines):
    m = re.match(r'faction\s+([^\s,]+)', l)
    if m: fac = m.group(1)
    m = re.match(r'(\s*faction_creator\s+)apachean\s*$', l)
    if m and fac != 'slave' and cul.get(fac) != 'nativeindian':
        assert fac in cul, fac
        lines[i] = m.group(1) + fac; out.append('%s (%s)' % (fac, cul[fac]))
os.makedirs(os.path.dirname(O + C), exist_ok=True)
open(O + C, 'w', encoding='latin-1', newline='').write(nl.join(lines))
from collections import Counter
print(len(out), dict(Counter(out)))
