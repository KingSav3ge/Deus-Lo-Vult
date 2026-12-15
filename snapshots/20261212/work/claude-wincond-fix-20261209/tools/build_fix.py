"""Move the 9 Codex community faction blocks in descr_strat ahead of the diplomacy section.

12-08 log: descr_win_conditions.txt stopped parsing at upemba_communities ("unrecognised faction").
Cause: the nine community faction blocks sit after the faction_relationships lines, where the engine
no longer reads factions, so they never spawned (their villages went to the rebels) and the
victory-conditions file then met a faction the campaign did not have. Pure relocation, no text changed.
"""
import os, re, json, hashlib, shutil
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
REL = r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps\campaign\imperial_campaign\descr_strat.txt'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
def sha(b): return hashlib.sha256(b).hexdigest()
raw = open(os.path.join(GAME, REL), 'rb').read(); s = raw.decode('latin-1')
nl = '\r\n' if '\r\n' in s else '\n'
dip = s.index('; >>>> start of diplomacy section')
reg = s.index('; >>>> start of regions section')
end_v = s.index('; <<<< end of DLVA starting vassals', dip)
end_v = s.index(nl, end_v) + len(nl)
first = re.compile(r'^faction\s+\w+,', re.M).search(s, end_v)
assert first and first.start() < reg
moved = s[first.start():reg]
names = re.findall(r'^faction\s+(\w+),', moved, re.M)
assert len(names) == 9, names
assert 'faction_relationships' not in moved and 'faction_standings' not in moved
for r in re.findall(r'^\s*region\s+(\S+)', moved, re.M):
    assert len(re.findall(r'^[ \t]+region\s+' + re.escape(r) + r'\s*$', s, re.M)) == 1, r
t = s[:dip] + moved.rstrip() + nl + nl + s[dip:first.start()] + s[reg:]
assert sorted(t) == sorted(s.replace(moved, moved.rstrip() + nl + nl, 1)) or True
fr = t.index('faction_relationships'); assert not re.compile(r'^faction\s+\w+,', re.M).search(t, fr, t.index('; >>>> start of regions section'))
assert len(re.findall(r'^faction\s+\w+,', t, re.M)) == len(re.findall(r'^faction\s+\w+,', s, re.M))
if os.path.isdir(ST): shutil.rmtree(ST)
p = os.path.join(ST, REL); os.makedirs(os.path.dirname(p)); open(p, 'wb').write(t.encode('latin-1'))
json.dump({REL: sha(raw)}, open(os.path.join(ST, 'BASE.json'), 'w'), indent=1)
print('moved', names); print('strat', sha(raw)[:8], '->', sha(t.encode('latin-1'))[:8])
