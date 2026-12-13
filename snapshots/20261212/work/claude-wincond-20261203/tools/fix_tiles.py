"""Move strat characters off impassable start tiles (high mountains / dense forest), the cause of the
'you have chosen an invalid tile ... (slave)' fatal at campaign load. Each goes to the nearest tile in the same
region on passable ground, not a settlement and not used by another character.
usage: fix_tiles.py OUT_STRAT"""
import sys, re, hashlib
from PIL import Image
M = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps'
S = M + r'\campaign\imperial_campaign\descr_strat.txt'
g = Image.open(M + r'\base\map_ground_types.tga').convert('RGB'); GW, GH = g.size
r = Image.open(M + r'\base\map_regions.tga').convert('RGB'); W, H = r.size
BAD = {(98, 65, 65), (0, 64, 0), (0, 0, 0)}
def bad(x, y):
    return any(g.getpixel((2 * x + dx, GH - 1 - (2 * y + dy))) in BAD for dx in (0, 1, 2) for dy in (0, 1, 2))
def reg(x, y): return r.getpixel((x, H - 1 - y))
raw = open(S, 'rb').read(); txt = raw.decode('latin1'); lines = txt.split('\n')
pat = re.compile(r'x\s+(\d+),\s*y\s+(\d+)')
used = set()
for l in lines:
    if l.strip().startswith('character') and pat.search(l):
        m = pat.search(l); used.add((int(m.group(1)), int(m.group(2))))
moves = []
for i, l in enumerate(lines):
    if not (l.strip().startswith('character') and pat.search(l)): continue
    m = pat.search(l); x, y = int(m.group(1)), int(m.group(2))
    p = g.getpixel((2 * x + 1, GH - 1 - (2 * y + 1)))
    if p not in ((98, 65, 65), (0, 64, 0)): continue
    home = reg(x, y); best = None
    for d in range(1, 40):
        for nx in range(x - d, x + d + 1):
            for ny in (y - d, y + d) if abs(nx - x) != d else range(y - d, y + d + 1):
                if 0 <= nx < W and 0 <= ny < H and reg(nx, ny) == home and (nx, ny) not in used and not bad(nx, ny):
                    best = (nx, ny); break
            if best: break
        if best: break
    if not best: sys.exit('no tile for line %d' % (i + 1))
    used.add(best)
    lines[i] = l[:m.start()] + 'x %d, y %d' % best + l[m.end():]
    moves.append('line %d: %s (%d,%d) -> (%d,%d)' % (i + 1, l.strip()[:60], x, y, *best))
out = '\n'.join(lines).encode('latin1')
open(sys.argv[1], 'wb').write(out)
print('\n'.join(moves)); print('base', hashlib.sha256(raw).hexdigest()[:8], '-> stage', hashlib.sha256(out).hexdigest()[:8])
