"""Faction blocks after the diplomacy section (faction_relationships) are not indexed by the engine.
Move every faction block found after the first faction_relationships line to just above the diplomacy
section header. usage: move_factions_above_diplomacy.py STRAT (in place)"""
import re, sys
p = sys.argv[1]; t = open(p, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
L = t.split(nl)
fr = next(i for i, l in enumerate(L) if l.startswith('faction_relationships'))
hdr = next(i for i in range(fr, 0, -1) if L[i].startswith('; >>>> start of diplomacy section'))
fac = [i for i in range(fr, len(L)) if re.match(r'faction\s+\w', L[i])]
if not fac: print('nothing to move'); sys.exit()
s = fac[0]
while L[s - 1].startswith(';;;;') or not L[s - 1].strip(): s -= 1   # take the separator rule with it
end = next(i for i in range(fac[-1], len(L)) if re.match(r'(; >>>> start of regions section|region\s|settlement_\w|script|^\w)', L[i]) and not re.match(r'(faction|ai_label|army|unit|denari|settlement|character|traits|ancillaries|character_record|relative|dead_until|re_emergent|undiscovered|denari_kings_purse|building|type|level|plan_set|faction_creator|population|year_founded|region|x |y )', L[i]) and i > fac[-1])
assert L[end].startswith('; >>>> start of regions section'), L[end][:80]
assert all(not L[i].startswith('faction_relationships') for i in range(s, end))
blk = L[s:end]
L = L[:s] + L[end:]
L[hdr:hdr] = blk + ['']
open(p, 'w', encoding='latin-1', newline='').write(nl.join(L))
print('moved', len(fac), 'faction blocks,', len(blk), 'lines, above line', hdr + 1)
