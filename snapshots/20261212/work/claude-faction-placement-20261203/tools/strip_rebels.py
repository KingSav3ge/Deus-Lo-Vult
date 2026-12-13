"""Give the rebel garrisons standing in eastern-strip regions a local look: the globe move carried their American
sub_faction (apachean), names and Native units into Central Asia and the Indus.
- sub_faction: ghurids for the Afghan/Indus/Kashmir/Pamir bands, qara_khitai for the steppe and Uyghur bands
- name: next unused name from that faction's descr_names pool
- units: Native Warriors -> ME Town Militia; Native (Levy) Archers / Archer Militia -> Turkomans on the steppe,
  ME Town Militia elsewhere
Also garrisons any strip seat left empty with a 2-unit rebel band.
usage: strip_rebels.py LIVE_DATA STRIP_OWNERS_TSV STAGE_DATA   (edits STAGE strat in place)"""
import re, sys, os, csv
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from seats_live import seats
L, TSV, S = sys.argv[1:4]
C = '/world/maps/campaign/imperial_campaign/descr_strat.txt'
t = open(S + C, encoding='latin-1', newline='').read(); nl = '\r\n' if '\r\n' in t else '\n'; lines = t.split(nl)
rows = {r['region']: r for r in csv.DictReader(open(TSV), delimiter='\t')}
STEPPE = ('Kazakh', 'Uyghur', 'Fergana', 'Kashgar')
def band(why): return 'qara_khitai' if why.startswith(STEPPE) else 'ghurids'
# region lookup by tile
dr = [l.split(';')[0].rstrip() for l in open(L + '/world/maps/base/descr_regions.txt', encoding='latin-1').read().splitlines()]; dr = [l for l in dr if l.strip()]
col = {}
for j in range(len(dr) - 6):
    if dr[j].startswith((' ', '\t')): continue
    o = 1 if dr[j + 1].strip().startswith('legion') else 0
    if re.match(r'^\s*\d+\s+\d+\s+\d+\s*$', dr[j + 4 + o]):
        r, g, b = map(int, dr[j + 4 + o].split()); col[(r << 16) | (g << 8) | b] = dr[j].strip()
bb = open(L + '/world/maps/base/map_regions.tga', 'rb').read(); w = bb[12] | bb[13] << 8; h = bb[14] | bb[15] << 8
a = np.frombuffer(bb, np.uint8, offset=18 + bb[0], count=w * h * 3).reshape(h, w, 3)
if bb[17] & 0x20: a = a[::-1]
K = (a[..., 2].astype(np.int64) << 16) | (a[..., 1].astype(np.int64) << 8) | a[..., 0]
def region_at(x, y):
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        rr = col.get(int(K[y + dy, x + dx]))
        if rr: return rr
# name pools
dn = open(L + '/descr_names.txt', encoding='latin-1').read().replace('\r', '')
pool = {}
for blk in re.split(r'(?m)^faction:\s*', dn)[1:]:
    ff = blk.split('\n')[0].strip(); cur = None; ch = []
    for x in blk.split('\n')[1:]:
        s = x.strip()
        if s in ('characters', 'surnames', 'women'): cur = s; continue
        if cur == 'characters' and s and not s.startswith(';'): ch.append(s)
    pool[ff] = ch
used = {f: set() for f in pool}
for l in lines:
    m = re.match(r'character\t(?:sub_faction (\w+), )?([^,]+),', l)
    if m and m.group(1): used.setdefault(m.group(1), set()).add(m.group(2).split()[0])
def nxt(f):
    for n in pool[f]:
        if n not in used[f]: used[f].add(n); return n
    return pool[f][len(used[f]) % len(pool[f])]
UNIT = re.compile(r'^(unit\t+)(Native Warriors|Native Levy Archers|Native Archers|Archer Militia)(\s+exp.*)$')
cur = None; n = 0; occupied = set()
for i, l in enumerate(lines):
    m = re.match(r'character\tsub_faction (\w+), ([^,]+),(.*x (\d+), y (\d+).*)$', l)
    if m:
        x, y = int(m.group(4)), int(m.group(5)); r = region_at(x, y)
        cur = None
        if r in rows and rows[r]['owner'] == 'slave':
            occupied.add((x, y))
            f = band(rows[r]['why']); cur = f
            if m.group(1) != f or m.group(1) == 'apachean':
                lines[i] = 'character\tsub_faction %s, %s,%s' % (f, nxt(f), m.group(3)); n += 1
        continue
    if l.startswith(('character\t', 'character_record', 'faction ')): cur = None; continue
    if cur:
        u = UNIT.match(l)
        if u:
            new = 'ME Town Militia' if u.group(2) == 'Native Warriors' or cur == 'ghurids' else 'Turkomans'
            lines[i] = u.group(1) + new + u.group(3)
# garrison empty strip rebel seats
SE = seats(L)
for kk, ln in enumerate(lines):
    m = re.match(r'character\t(?:sub_faction \w+, )?[^,]+,.*x (\d+), y (\d+)', ln)
    if m: occupied.add((int(m.group(1)), int(m.group(2))))
slave_start = next(i for i, l in enumerate(lines) if l.startswith('faction slave,'))
slave_end = next(i for i in range(slave_start + 1, len(lines)) if lines[i].startswith(('faction ', '; >>>>')))
ins = []
for r, row in rows.items():
    if row['owner'] != 'slave' or r not in SE or SE[r] in occupied: continue
    f = band(row['why']); x, y = SE[r]
    ins += ['character\tsub_faction %s, %s, general, male, age 30, x %d, y %d' % (f, nxt(f), x, y),
            'traits LoyaltyStarter 1 , ReligionStarter 1', 'army',
            'unit\t\tME Town Militia\t\texp 0 armour 0 weapon_lvl 0', 'unit\t\tME Town Militia\t\texp 0 armour 0 weapon_lvl 0', '']
    print('garrison', r, f, x, y)
lines[slave_end:slave_end] = ins
open(S + C, 'w', encoding='latin-1', newline='').write(nl.join(lines))
print('relabelled', n)

# rebel strip settlements: creator apachean (nativeindian culture) -> the band's faction, so the culture fits
lines = open(S + C, encoding='latin-1', newline='').read().split(nl); reg = None; nc = 0
for i, l in enumerate(lines):
    if l.startswith('; >>>> start of regions'): break
    m = re.match(r'\s*region\s+(\S+)', l)
    if m: reg = m.group(1)
    m = re.match(r'(\s*faction_creator\s+)apachean\s*$', l)
    if m and reg in rows and rows[reg]['owner'] == 'slave':
        lines[i] = m.group(1) + band(rows[reg]['why']); nc += 1
open(S + C, 'w', encoding='latin-1', newline='').write(nl.join(lines))
print('creators set', nc)
