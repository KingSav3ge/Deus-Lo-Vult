"""Economy balance after the 12-09 launch test.

1. descr_settlement_mechanics.xml: income factors about a quarter lower.
   The 12-08 log shows every logged realm earning 1,600-2,000 florins per town per turn at
   4 turns a year, gross income 3-9x army upkeep (England 35,040 vs 10,179).
   taxes 0.9 -> 0.7 (castles 0.9 -> 0.7), trade 1.0 -> 0.75 (castles 0.5 -> 0.4),
   farms 0.75 -> 0.6, mining 1.0 -> 0.75.
2. campaign_script.txt: remove the TOKUS-ECONOMY block (12-07). dlva_realm's sector events
   already drive the same tokus_* counters, so the two systems fought over them.
Reads live, writes stage/ + BASE.json. Install with tools/install_balance.py.
"""
import os, json, hashlib, shutil
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
SM = D + r'\descr_settlement_mechanics.xml'
CS = D + r'\world\maps\campaign\imperial_campaign\campaign_script.txt'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
def sha(b): return hashlib.sha256(b).hexdigest()
def once(s, a, b, what):
    assert s.count(a) == 1, (what, s.count(a)); return s.replace(a, b)

out, base = {}, {}
raw = open(os.path.join(GAME, SM), 'rb').read(); s = raw.decode('latin-1'); base[SM] = sha(raw)
nl = '\r\n' if '\r\n' in s else '\n'
def fac(name, body): return '      <factor name="%s">%s%s      </factor>' % (name, nl, ''.join('         %s%s' % (l, nl) for l in body))
s = once(s, fac('SIF_FARMS', ['<pip_modifier value="0.75"/>']), fac('SIF_FARMS', ['<pip_modifier value="0.6"/>']), 'farms')
s = once(s, fac('SIF_TAXES', ['<pip_modifier value="0.9"/>', '<castle_modifier value="0.9"/>']),
         fac('SIF_TAXES', ['<pip_modifier value="0.7"/>', '<castle_modifier value="0.7"/>']), 'taxes')
s = once(s, fac('SIF_MINING', ['<pip_modifier value="1.0"/>']), fac('SIF_MINING', ['<pip_modifier value="0.75"/>']), 'mining')
s = once(s, fac('SIF_TRADE', ['<pip_modifier value="1.0"/>', '<castle_modifier value="0.5"/>']),
         fac('SIF_TRADE', ['<pip_modifier value="0.75"/>', '<castle_modifier value="0.4"/>']), 'trade')
s = once(s, '<!-- DLVA economic brake', '<!-- DLVA income -25% after the 12-09 launch (claude-econ-balance-20261209): taxes 0.7, trade 0.75/0.4, farms 0.6, mining 0.75 -->' + nl + '   <!-- DLVA economic brake', 'note')
out[SM] = s.encode('latin-1')

raw = open(os.path.join(GAME, CS), 'rb').read(); c = raw.decode('latin-1'); base[CS] = sha(raw)
a = c.index('; DLVA TOKUS-ECONOMY BEGIN'); e = c.index('; DLVA TOKUS-ECONOMY END')
e = c.index('\n', e) + 1
assert c.count('; DLVA TOKUS-ECONOMY BEGIN') == 1
c = c[:a] + c[e:]
assert 'dlva_tk_' not in c
out[CS] = c.encode('latin-1')

if os.path.isdir(ST): shutil.rmtree(ST)
for rel, b in out.items():
    p = os.path.join(ST, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b)
    print(rel, base[rel][:8], '->', sha(b)[:8])
json.dump(base, open(os.path.join(ST, 'BASE.json'), 'w'), indent=1)
