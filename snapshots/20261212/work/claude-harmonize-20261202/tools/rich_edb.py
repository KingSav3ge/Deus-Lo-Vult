"""Add the rich_res_1..3 hidden resources and a trade bonus that grows with settlement size to every level of
core_building (wooden_pallisade .. huge_stone_wall) and core_castle_building (motte_and_bailey .. citadel).
Bonus = tier + level index: tier 1 gives +1..+5, tier 2 +2..+6, tier 3 +3..+7 from the smallest to the largest level.
usage: rich_edb.py EDB_IN EDB_OUT"""
import sys, re, hashlib
I, O = sys.argv[1:3]
t = open(I, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
assert 'rich_res_1' not in t
m = re.search(r'(?m)^hidden_resources[^\r\n]*', t)
line = m.group(0).rstrip()
assert len(line.split()) - 1 + 3 <= 64, 'hidden resource limit'
t = t[:m.start()] + line + ' rich_res_1 rich_res_2 rich_res_3' + t[m.end():]
CAP = re.compile(r'(capability[ \t]*\r?\n[ \t]*\{[ \t]*\r?\n)')
n = 0
for tree in ('core_building', 'core_castle_building'):
    s = re.search(r'(?m)^building\s+%s\s*$' % tree, t).start()
    e = re.search(r'(?m)^building\s+\S+', t[s + 10:]).start() + s + 10
    seg = t[s:e]
    lvl = [0]
    def ins(mm):
        i = lvl[0]; lvl[0] += 1
        txt = ''.join('                trade_base_income_bonus bonus %d requires hidden_resource rich_res_%d%s' % (k + i, k, nl) for k in (1, 2, 3))
        return mm.group(1) + '                ; DLVA merged-resource abundance, grows with settlement size' + nl + txt
    seg, k = CAP.subn(ins, seg)
    print(tree, 'levels', k); n += k; t = t[:s] + seg + t[e:]
open(O, 'w', encoding='latin-1', newline='').write(t)
print('levels patched', n, 'out', hashlib.sha256(open(O, 'rb').read()).hexdigest()[:8])
