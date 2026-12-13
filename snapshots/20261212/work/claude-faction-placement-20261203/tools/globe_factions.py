"""Globe faction plan (Ian approved 12-10 03:04Z):
- strip regions get their 1180 owner from strip_owners.tsv (ghurids, qara_khitai, rebels)
- northern_plains_communities re-homed to Middle Missouri, kilwa to Pemba
- 6 factions become held empty slots (dead_until_resurrected): wanka, upemba_communities, upper_xingu_communities,
  haida_communities, mowachaht_yuquot, musqueam_communities
Settlement blocks move between faction blocks. Characters standing on a moved seat are dropped. A faction gaining a
seat gets a captain with a garrison copied from one of its own armies, so every unit is ownable.
usage: globe_factions.py LIVE_DATA STRIP_OWNERS_TSV OUT_DATA"""
import re, sys, os, csv
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seats_live import seats
L, TSV, O = sys.argv[1:4]
C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
t = open(L + C, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'
lines = t.split(nl)
SEAT = seats(L)
HOLD = ['wanka', 'upemba_communities', 'upper_xingu_communities', 'haida_communities', 'mowachaht_yuquot', 'musqueam_communities']
REHOME = {'northern_plains_communities': 'DLVA8_Assiniboine_Interior_South_District_Region', 'kilwa': 'DLVA8_EA_Horn_11_Region'}
target = {r['region']: r['owner'] for r in csv.DictReader(open(TSV), delimiter='\t')}
for f, r in REHOME.items(): target[r] = f
log = []

# ---- parse: faction header ranges, settlement blocks, character blocks
end_fac = next(i for i, l in enumerate(lines) if l.startswith('; >>>> start of diplomacy section'))
facs = [(i, re.match(r'faction\s+([^\s,]+)', l).group(1)) for i, l in enumerate(lines[:end_fac]) if re.match(r'faction\s+[^\s,]+,', l)]
def fac_of(i):
    f = None
    for s, n in facs:
        if s <= i: f = n
        else: break
    return f
setts = {}   # region -> (start, end_inclusive, faction)
i = 0
while i < end_fac:
    if lines[i].rstrip() == 'settlement':
        j = i + 1; depth = 0
        while True:
            s = lines[j].strip()
            if s == '{': depth += 1
            elif s == '}':
                depth -= 1
                if depth == 0: break
            j += 1
        reg = next(re.match(r'\s*region\s+(\S+)', lines[k]).group(1) for k in range(i, j) if re.match(r'\s*region\s+\S+', lines[k]))
        setts[reg] = (i, j, fac_of(i)); i = j + 1; continue
    i += 1
CHSTART = re.compile(r'character\t')
STOP = re.compile(r'(character\t|character_record\t|relative\t|faction\s|settlement\s*$|; >>>>)')
chars = []   # (start, end_exclusive, faction, x, y, kind)
for i in range(end_fac):
    if CHSTART.match(lines[i]):
        j = i + 1
        while j < end_fac and not STOP.match(lines[j]): j += 1
        while j > i + 1 and not lines[j - 1].strip(): j -= 1
        m = re.search(r'x\s+(\d+),\s*y\s+(\d+)', lines[i]); k = re.match(r'character\t(?:sub_faction \w+, )?[^,]+,\s*([\w ]+?),', lines[i]).group(1)
        chars.append((i, j, fac_of(i), int(m.group(1)), int(m.group(2)), k))

# ---- plan moves
moves = [(r, setts[r][2], f) for r, f in target.items() if r in setts and setts[r][2] != f]
for f in HOLD:
    for r, (a, b, ff) in setts.items():
        if ff == f and r not in target: moves.append((r, f, 'slave'))
drop = set()       # line indices to delete
add = {}           # faction -> list of new lines appended after its last settlement block
def seat_chars(r):
    x, y = SEAT[r]
    return [c for c in chars if abs(c[3] - x) <= 0 and abs(c[4] - y) <= 0]
def garrison(f):
    for c in chars:
        if c[2] == f and c[5] in ('general', 'named character'):
            body = lines[c[0] + 1:c[1]]
            if any(x.startswith('army') for x in body):
                u = [x for x in body[body.index(next(x for x in body if x.startswith('army'))) + 1:] if x.startswith('unit')]
                if u: return u[:3]
    return None
pool = {}
dn = open(L + '/descr_names.txt', encoding='latin-1').read().replace('\r', '')
for blk in re.split(r'(?m)^faction:\s*', dn)[1:]:
    ff = blk.split('\n')[0].strip(); cur = None; ch = []
    for x in blk.split('\n')[1:]:
        s = x.strip()
        if s in ('characters', 'surnames', 'women'): cur = s; continue
        if cur == 'characters' and s and not s.startswith(';'): ch.append(s)
    pool[ff] = ch
seq = {}
for r, frm, to in moves:
    a, b, _ = setts[r]
    blk = lines[a:b + 1]
    blk = [re.sub(r'^(\s*faction_creator\s+)\S+', r'\g<1>' + (to if to != 'slave' else 'slave'), x) if to != 'slave' else x for x in blk]
    for k in range(a, b + 1): drop.add(k)
    add.setdefault(to, []).extend(blk)
    for c in seat_chars(r):
        if c[2] == to: continue
        if frm in REHOME and c[2] == frm: continue          # re-homed faction's own people are moved below
        for k in range(c[0], c[1]): drop.add(k)
        log.append('drop %s char at %s (%s)' % (c[2], r, lines[c[0]][:60].strip()))
    if to not in ('slave',) and to not in REHOME:
        g = garrison(to); x, y = SEAT[r]
        n = pool[to][seq.setdefault(to, 0) % len(pool[to])]; seq[to] += 1
        add[to].extend(['character\t%s, general, male, age 30, x %d, y %d' % (n, x, y), 'army'] + g)
    log.append('move %s: %s -> %s' % (r, frm, to))

# ---- held slots: drop every character, record and relative
for f in HOLD:
    for c in chars:
        if c[2] == f:
            for k in range(c[0], c[1]): drop.add(k)
    s = next(i for i, n in facs if n == f); e = next((i for i, n in facs if i > s), end_fac)
    for k in range(s, e):
        if re.match(r'(character_record|relative)\t', lines[k]): drop.add(k)
    log.append('hold %s' % f)

# ---- re-homes: move the faction's own characters to the new seat
for f, r in REHOME.items():
    x, y = SEAT[r]
    for c in chars:
        if c[2] == f:
            lines[c[0]] = re.sub(r'x\s+\d+,\s*y\s+\d+', 'x %d, y %d' % (x, y), lines[c[0]])
    log.append('rehome %s -> %s (%d, %d)' % (f, r, x, y))

# ---- rebuild
out = []
last_sett = {}
for r, (a, b, f) in setts.items():
    if a not in drop: last_sett[f] = max(last_sett.get(f, -1), b)
hdr = {n: i for i, n in facs}
for i, l in enumerate(lines):
    if i in drop: continue
    out.append(l)
    for f, li in add.items():
        anchor = last_sett.get(f)
        if anchor is None:               # faction lost every settlement it had: insert after its denari line
            s = hdr[f]; anchor = next(k for k in range(s, s + 12) if lines[k].startswith('denari'))
            last_sett[f] = anchor
        if i == anchor: out.extend(li)
    if l.startswith('ai_label') and fac_of(i) in HOLD and i < end_fac:
        f = fac_of(i)
        if not any(lines[k].startswith('dead_until_resurrected') for k in range(hdr[f], hdr[f] + 8)):
            out.append('dead_until_resurrected')
os.makedirs(os.path.dirname(O + C), exist_ok=True)
from order_fix import fix   # engine needs all settlements before any character
txt, _ = fix(nl.join(out))
open(O + C, 'w', encoding='latin-1', newline='').write(txt)
print('\n'.join(log))
