"""Stage the BB-port realm module and its EDB hooks from live.
- stage/script/modules/dlva_realm.nut  (written by hand; copied as is)
- stage/mod/data/export_descr_buildings.txt: defence-spending lines on every level of
  core_building and core_castle_building, player only (is_the_ai 0):
    defence 3: +1 free upkeep, +1 recruitment slot; 4: +2, +1; 5: +3, +2
Writes BASE.json (full sha256 of each live file the stage replaces).
usage: py -3.13 tools/build_realm.py"""
import os, re, json, hashlib, shutil
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
EDB_REL = r'data\export_descr_buildings.txt'
NUT_REL = r'..\..\script\modules\dlva_realm.nut'   # relative to MOD
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
MARK = '; DLVA realm defence spending'
ADD = [(3, 1, 1), (4, 2, 1), (5, 3, 2)]
raw = open(os.path.join(MOD, EDB_REL), 'rb').read().decode('latin-1')
nl = '\r\n' if '\r\n' in raw else '\n'
if MARK in raw: raise SystemExit('live EDB already has the realm lines')
lines = raw.split(nl); out = []; chain = None; added = 0; depth = 0
for l in lines:
    m = re.match(r'\s*building\s+(\w+)', l)
    if m and depth == 0: chain = m.group(1)
    out.append(l)
    if chain in ('core_building', 'core_castle_building') and re.match(r'\s*recruitment_slots\s+\d+\s*$', l):
        ind = re.match(r'(\s*)', l).group(1)
        out.append(ind + MARK)
        for lvl, up, slots in ADD:
            out.append('%sfree_upkeep bonus %d requires event_counter is_the_ai 0 and event_counter dlva_defense_%d 1' % (ind, up, lvl))
            out.append('%srecruitment_slots %d requires event_counter is_the_ai 0 and event_counter dlva_defense_%d 1' % (ind, slots, lvl))
        added += 1
    depth += l.count('{') - l.count('}')
if added != 10: raise SystemExit('expected 10 wall/castle levels, found %d' % added)
p = os.path.join(ST, 'mod', EDB_REL); os.makedirs(os.path.dirname(p), exist_ok=True)
open(p, 'wb').write(nl.join(out).encode('latin-1'))
nut = os.path.join(ST, r'script\modules\dlva_realm.nut')
if not os.path.exists(nut): raise SystemExit('missing ' + nut)
base = {EDB_REL: sha(os.path.join(MOD, EDB_REL)), NUT_REL: sha(os.path.normpath(os.path.join(MOD, NUT_REL)))}
json.dump(base, open(os.path.join(ST, 'BASE.json'), 'w'), indent=1)
print('EDB levels hooked', added, (base[EDB_REL] or '-')[:8], '->', sha(p)[:8]); print('module', sha(nut)[:8], '(live: %s)' % (base[NUT_REL] or 'none'))
