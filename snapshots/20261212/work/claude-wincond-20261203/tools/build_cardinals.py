"""Starting prelates so the College of Cardinals is not empty (Ian's 12-05 recording: 13 empty seats).
DLVA's descr_strat has 0 starting priests (DLV 6.0 had 25). Adds one priest to every Catholic faction with land,
inside its capital, with piety enough for a seat (min_cardinal_piety 5):
  NaturalPriestSkill 2, StrongFaith 2, PriestLevel 2 (Cardinal), CharacterAges 1, PriestTurnsAlive 2  (DLV 6.0 style)
Name: the forename of a character the faction already has in descr_strat (always a valid name for it).
Also sets end_date (Ian decides; default leaves it) via --end YEAR.
usage: py -3.13 build_cardinals.py OUTDIR [--end 1530]"""
import sys, os, re, json, hashlib
import numpy as np
from PIL import Image
sys.path.insert(0, r'C:\Users\ian_c\Documents\DLVA\work\claude-reveal-20261205\tools')
import build_reveal as br
from pathlib import Path
D = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
STRAT = D / 'world/maps/campaign/imperial_campaign/descr_strat.txt'
OUT = Path(sys.argv[1]); END = sys.argv[sys.argv.index('--end') + 1] if '--end' in sys.argv else None
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:8]
raw = STRAT.read_bytes().decode('latin-1'); nl = '\r\n' if '\r\n' in raw else '\n'
regs = br.parse_regions(D / 'world/maps/base/descr_regions.txt'); byname = {r['name']: r for r in regs}
own, leaders, lvl = br.parse_strat(STRAT)
rel = br.parse_religion(D / 'descr_sm_factions.txt')
im = np.array(Image.open(D / 'world/maps/base/map_regions.tga').convert('RGB')).astype(np.int64)
H, W = im.shape[:2]; key = (im[:, :, 0] << 16) | (im[:, :, 1] << 8) | im[:, :, 2]
blk = np.argwhere(key == 0)
RANK = {"huge_city": 6, "large_city": 5, "city": 4, "large_town": 3, "town": 2, "village": 1}
def city_xy(region):
    rgb = byname[region]['rgb']
    for y, x in blk:
        n = [key[yy, xx] for yy, xx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)) if 0 <= yy < H and 0 <= xx < W]
        if n.count(rgb) >= 2: return int(x), int(H - 1 - y)
    return None
lines = raw.split(nl)
fac_at = {}
for i, l in enumerate(lines):
    m = re.match(r'faction\s+(\w+)\s*,', l)
    if m: fac_at[m.group(1)] = i
order = sorted(fac_at.items(), key=lambda kv: kv[1])
inserts, rep = {}, []
for k, (f, start) in enumerate(order):
    if rel.get(f) != 'catholic' or not own.get(f): continue
    end = order[k + 1][1] if k + 1 < len(order) else len(lines)
    body = lines[start:end]
    if any(re.match(r'\s*character\b[^\n]*\bpriest\b', l) for l in body): rep.append('%s: already has a priest' % f); continue
    names = [re.match(r'\s*character\s+([^,]+),', l).group(1).strip() for l in body if re.match(r'\s*character\s+[^,]+,\s*(named character|general)', l)]
    if not names: rep.append('%s: no character to borrow a name from' % f); continue
    fore = names[min(1, len(names) - 1)].split()[0]
    cap = max(own[f], key=lambda r: RANK.get(lvl.get(r), 0))
    xy = city_xy(cap) if cap in byname else None
    if not xy: rep.append('%s: no city pixel for %s' % (f, cap)); continue
    at = next((start + j for j, l in enumerate(body) if re.match(r'\s*(character_record|relative)\b', l)), end)
    while at > start and lines[at - 1].strip() == '': at -= 1
    inserts.setdefault(at, []).extend(['', 'character\t%s, priest, male, age 45, x %d, y %d' % (fore, xy[0], xy[1]),
        'traits NaturalPriestSkill 2 , StrongFaith 2 , PriestLevel 2 , CharacterAges 1 , PriestTurnsAlive 2   ; DLVA 2026-12-05 starting prelate'])
    rep.append('%-22s %-14s in %s (%d,%d)' % (f, fore, cap, xy[0], xy[1]))
new = []
for i, l in enumerate(lines):
    if i in inserts: new += inserts[i]
    new.append(l)
txt = nl.join(new)
if END: txt = re.sub(r'(?m)^(end_date\s+)\d+(\s+\w+)', lambda m: m.group(1) + END + m.group(2), txt); rep.append('end_date -> %s' % END)
p = OUT / 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'; p.parent.mkdir(parents=True, exist_ok=True)
p.write_bytes(txt.encode('latin-1'))
json.dump({'data/world/maps/campaign/imperial_campaign/descr_strat.txt': hashlib.sha256(STRAT.read_bytes()).hexdigest()}, open(OUT / 'BASE.json', 'w'), indent=1)
open(OUT / 'REPORT.txt', 'w', encoding='utf-8').write('\n'.join(rep) + '\n')
print('\n'.join(rep)); print('priests', sum(len(v) // 3 for v in inserts.values()), 'strat', sha(STRAT), '->', sha(p))
