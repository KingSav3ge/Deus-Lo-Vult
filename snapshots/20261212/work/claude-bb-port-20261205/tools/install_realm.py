"""Install the BB-port realm stage on live: hash-guarded, backup + rollback.
usage: py -3.13 tools/install_realm.py [--dry] | --rollback DIR    (game closed)"""
import sys, os, shutil, hashlib, json, subprocess, datetime
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
SRC = {r'data\export_descr_buildings.txt': os.path.join(ST, r'mod\data\export_descr_buildings.txt'),
       r'..\..\script\modules\dlva_realm.nut': os.path.join(ST, r'script\modules\dlva_realm.nut')}
# the Religious War panel version of the module (same systems, kit screen) when it has been built
PANEL = os.path.join(os.path.dirname(HERE), r'claude-panels-20261205\stage\script\modules\dlva_realm.nut')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
# only once the panel kit is live (install_panels.py), else the old-style screen
KIT = os.path.join(os.path.dirname(HERE), r'claude-panels-20261205\stage\script\modules\dlva_00_ui_compat.nut')
if os.path.exists(PANEL) and sha(KIT) == sha(os.path.join(GAME, r'script\modules\dlva_00_ui_compat.nut')):
    SRC[r'..\..\script\modules\dlva_realm.nut'] = PANEL; print('realm module: panel version')
def running(): return any(n in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower() for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
def live(rel): return os.path.normpath(os.path.join(MOD, rel))
if len(sys.argv) > 2 and sys.argv[1] == '--rollback':
    if running(): sys.exit('game is running')
    bk = sys.argv[2]; man = json.load(open(os.path.join(bk, 'FILES.json')))
    for p, (b, a) in man.items():
        if sha(p) != a: sys.exit('%s changed since install: restore by hand' % p)
    for p, (b, a) in man.items():
        if b is None: os.remove(p)
        else: shutil.copy2(os.path.join(bk, b[:16] + '_' + os.path.basename(p)), p)
        print('rolled back', p)
    sys.exit(0)
base = json.load(open(os.path.join(ST, 'BASE.json')))
for rel, want in base.items():
    if sha(live(rel)) != want: sys.exit('%s changed on live since the stage was built: rebuild' % rel)
for rel in base: print(rel, (sha(live(rel)) or '-')[:8], '->', sha(SRC[rel])[:8])
if '--dry' in sys.argv: sys.exit(0)
if running(): sys.exit('game is running: close it first')
bk = os.path.join(HERE, 'backup-realm-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk); man = {}
for rel in base:
    p = live(rel); b = sha(p)
    if b: shutil.copy2(p, os.path.join(bk, b[:16] + '_' + os.path.basename(p)))
    os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copy2(SRC[rel], p); man[p] = (b, sha(p))
json.dump(man, open(os.path.join(bk, 'FILES.json'), 'w'), indent=1)
print('installed %d files; rollback: py -3.13 tools/install_realm.py --rollback %s' % (len(man), bk))
