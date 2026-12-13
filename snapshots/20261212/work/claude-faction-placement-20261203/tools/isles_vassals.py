"""Ian 12-13 00:33Z: Ireland and Wales already exist as England's vassals, but England holds most of their land.
Ulaid + Dublin -> ireland, Pembroke -> wales. No new factions; client_of lines already live.
- Dublin: Cathal Crobhdhearg. Ulaid: Ruaidhri Mac Duinn Sleibhe, king of Ulaid 1172-1201. Pembroke: Hywel Sais.
- Dafydd ab Owain, prince of Gwynedd, moves from beside Powys to the empty Gwynedd seat.
- de Courcy and de Lacy go back to England (Carlisle, Gloucester); the Pembroke captain is dropped.
usage: isles_vassals.py IN_STRAT LIVE_DATA OUT_DATA"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seats_live import seats
from strat_order import check
I, D, O = sys.argv[1:4]; C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
t = open(I, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'; L = t.split(nl); SE = seats(D)
MOVE = {'Ulster_Province': 'ireland', 'Meath_Province': 'ireland', 'Lancashire_Province': 'wales'}
def block(f):
    s = next(i for i, l in enumerate(L) if l.startswith('faction %s,' % f)); return s, next(i for i in range(s + 1, len(L)) if L[i].startswith('faction '))
def setts(f):
    s, e = block(f); out = {}; i = s
    while i < e:
        if L[i].strip() == 'settlement':
            j = i + 1; d = 0
            while True:
                d += (L[j].strip() == '{') - (L[j].strip() == '}')
                if d == 0: break
                j += 1
            out[next(re.match(r'\s*region\s+(\S+)', x)[1] for x in L[i:j] if re.match(r'\s*region\s', x))] = (i, j); i = j
        i += 1
    return out
for r, f in MOVE.items():
    i, j = setts('england')[r]; b = L[i:j + 1]; del L[i:j + 1]
    n = sum(bool(re.match(r'\s*faction_creator\s+england', x)) for x in b); assert n == 1
    b = [re.sub(r'(faction_creator\s+)england', r'\g<1>' + f, x) for x in b]
    k = max(v[1] for v in setts(f).values()); L[k + 1:k + 1] = [''] + b
def char(f, name):
    s, e = block(f); i = [k for k in range(s, e) if L[k].startswith('character\t%s,' % name)]; assert len(i) == 1, (name, i); i = i[0]
    j = i + 1
    while L[j].strip() and not re.match(r'(character|relative|faction)', L[j]): j += 1
    return i, j
def put(f, name, reg, title=None, units=None):
    i, j = char(f, name); L[i] = re.sub(r'x\s+\d+,\s*y\s+\d+', 'x %d, y %d' % SE[reg], L[i])
    b = [x for x in L[i:j] if not x.startswith('ancillaries dlva_title_')]
    if title: b.insert(2, 'ancillaries ' + title); assert b[1].startswith('traits')
    if units is not None: b = [x for x in b if not x.startswith('unit')] + units
    L[i:j] = b
BG = 'unit\t\tNE Bodyguard\t\t\t\texp 1 armour 0 weapon_lvl 0'; U = lambda n: 'unit\t\t%s\t\texp 0 armour 0 weapon_lvl 0' % n
put('england', 'John de_Courcy', 'Cumberland_Province'); put('england', 'Hugh de_Lacy', 'Gloucestershire_Province')
s, e = block('england'); x, y = SE['Lancashire_Province']
i = [k for k in range(s, e) if L[k].startswith('character\t') and L[k].rstrip().endswith('x %d, y %d' % (x, y))]; assert len(i) == 1
j = i[0] + 1
while L[j].strip() and not L[j].startswith('character'): j += 1
del L[i[0]:j]
put('ireland', 'Cathal Crobhdhearg', 'Meath_Province', 'dlva_title_Dublin', [BG] + [U(n) for n in ('Irish Spearmen', 'Irish Spearmen', 'Irish Archers', 'Irish Kerns')])
put('wales', 'Hywel Sais', 'Lancashire_Province', 'dlva_title_Lancaster', [BG] + [U(n) for n in ('Town Militia', 'Town Militia', 'Longbowmen')])
put('wales', 'Dafydd ab_Owain', 'Gwynedd_Province', 'dlva_title_Caernarvon', [BG] + [U(n) for n in ('Spear Militia', 'Spear Militia')])
_, k = char('ireland', 'Cathal Crobhdhearg')
L[k:k] = ['', 'character\tRuaidhri mac_Dhoinn_Slebe, named character, male, age 35, x %d, y %d' % SE['Ulster_Province'],
          'traits GoodCommander 2 , LoyaltyStarter 1 , ReligionStarter 1', 'ancillaries dlva_title_Belfast', 'army', BG, U('Irish Kerns'), U('Irish Kerns'), U('Irish Spearmen')]
for f in ('ireland', 'wales'):   # same vassal purse rule as the tribute fix: 1500 + 500 per extra town
    s, _ = block(f); k = next(i for i in range(s, s + 6) if L[i].startswith('denari')); L[k] = 'denari %d' % (1000 + 500 * len(setts(f)))
out = nl.join(L); n, bad = check(out); assert not bad, bad
os.makedirs(os.path.dirname(O + C), exist_ok=True); open(O + C, 'w', encoding='latin-1', newline='').write(out); print(n, 'factions;', {f: list(setts(f)) for f in ('ireland', 'wales')})
