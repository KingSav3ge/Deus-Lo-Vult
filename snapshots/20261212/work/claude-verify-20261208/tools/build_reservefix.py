"""Launch-test fix (12-08 log): dlva_building_reserve_pilot.nut maintenance() reads ::Battle, which is not a root
table in this M2EX build ("the index 'Battle' does not exist", 113 times). Cleanup never ran, so siege reserves
raised at Canterbury/Kerak would never be removed. Guard the read. Writes stage/script/modules/dlva_building_reserve_pilot.nut."""
import os, sys, hashlib
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
N = 'dlva_building_reserve_pilot.nut'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'stage2', 'script', 'modules')
os.makedirs(OUT, exist_ok=True)
raw = open(os.path.join(GAME, 'script', 'modules', N), 'rb').read()
t = raw.decode('utf-8')
old = '    if (::Battle.current() != null) return'
new = ('    local inBattle = false\n'
       '    try { inBattle = ("Battle" in getroottable()) && ::Battle.current() != null } catch (e) {}\n'
       '    if (inBattle) return')
if t.count(old) != 1:
    sys.exit('expected one match')
if '\r\n' in t:
    new = new.replace('\n', '\r\n')
b = t.replace(old, new).encode('utf-8')
open(os.path.join(OUT, N), 'wb').write(b)
print(N, hashlib.sha256(raw).hexdigest()[:8], '->', hashlib.sha256(b).hexdigest()[:8])
