"""Orders batch 1 stage: the dlva_orders squi module plus EDB gates on its counters.
usage: python build_orders_stage.py OUT
Build on the live EDB (set EDB_SRC to stack on an uninstalled stage; BASE.json still records the live hash).
- Teutonic chapter house levels also need event_counter dlva_teutonic_founded 1 (the order exists from 1198).
- Hashishim pools also need not event_counter dlva_nizari_end 1 (Alamut fallen to the Mongols).
"""
import sys, os, re, json, shutil, hashlib
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
EDB_P = '/export_descr_buildings.txt'
src = os.environ.get('EDB_SRC') or (LIVE + EDB_P)
edb = open(src, encoding='utf-8', errors='surrogateescape', newline='').read()
if 'dlva_teutonic_founded' in edb: sys.exit('already gated')
blocks = re.split(r'(?m)^(?=building\s)', edb)
n_lv = n_pool = 0
for i, b in enumerate(blocks):
    if b.startswith('building guild_teutonic_knights_chapter_house'):
        def lv(m):
            global n_lv; n_lv += 1
            return m.group(1) + ' and event_counter dlva_teutonic_founded 1' + m.group(2)
        b = re.sub(r'(?m)^(\s{8}teutonic_knights_\w+\s+requires\s+factions\s*\{[^}]*\}\s+and\s+event_counter\s+governor_present\s+1)([ \t]*\r?)$', lv, b)
    if 'recruit_pool "Hashishim"' in b:
        def pool(m):
            global n_pool; n_pool += 1
            return m.group(1).rstrip() + ' and not event_counter dlva_nizari_end 1' + m.group(2)
        b = re.sub(r'(?m)^(\s*recruit_pool\s+"Hashishim"[^\r\n]*?)([ \t]*\r?)$', pool, b)
    blocks[i] = b
if n_lv != 3: sys.exit('expected 3 Teutonic levels, got %d' % n_lv)
os.makedirs(OUT + '/data', exist_ok=True); os.makedirs(OUT + '/game-script/modules', exist_ok=True)
open(OUT + '/data' + EDB_P, 'w', encoding='utf-8', errors='surrogateescape', newline='').write(''.join(blocks))
shutil.copy2(os.path.join(HERE, 'script', 'dlva_orders.nut'), OUT + '/game-script/modules/dlva_orders.nut')
json.dump({'base': {EDB_P: sha(LIVE + EDB_P)}, 'new_files': [],
           'report': {'teutonic_levels_gated': n_lv, 'hashishim_pools_gated': n_pool, 'edb_source': src}},
          open(OUT + '/BASE.json', 'w'), indent=1)
print(json.load(open(OUT + '/BASE.json'))['report'])
