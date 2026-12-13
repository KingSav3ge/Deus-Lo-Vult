"""Install the Religious War panels on live: hash-guarded, backup + rollback.
usage: py -3.13 tools/install_panels.py [--dry] | --rollback DIR    (game closed)
Installs the panel art (mod data/ui_hd/dlva_panels), the UI layer (script/modules/dlva_00_ui_compat.nut,
script/ui/dlva_ui_compat.nut) and the Faiths, Victories and Technology modules. The Realm module is
installed only when the BB port's dlva_realm.nut is already live (install_realm.py takes the panel
version itself when run later)."""
import sys, os, shutil, hashlib, json, subprocess, datetime, glob
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def running(): return any(n in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower() for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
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
base = json.load(open(os.path.join(HERE, 'BASE.json')))
plan = {}   # live path -> (stage path, expected live sha or None)
for rel in ['script/modules/dlva_faiths.nut', 'script/modules/dlva_victories.nut', 'script/modules/dlva_tech.nut',
            'script/modules/dlva_00_ui_compat.nut', 'script/ui/dlva_ui_compat.nut']:
    plan[os.path.join(GAME, rel)] = (os.path.join(ST, rel), base[rel])
realm_live = os.path.join(GAME, r'script\modules\dlva_realm.nut')
if sha(realm_live) == base['bbport/dlva_realm.nut']:
    plan[realm_live] = (os.path.join(ST, r'script\modules\dlva_realm.nut'), base['bbport/dlva_realm.nut'])
elif sha(realm_live) is not None:
    sys.exit('dlva_realm.nut on live is not the BB-port stage: rebuild')
else: print('realm not installed: its panel goes in with install_realm.py')
for png in sorted(glob.glob(os.path.join(ST, r'data\ui_hd\dlva_panels\*.png'))):
    plan[os.path.join(MOD, r'data\ui_hd\dlva_panels', os.path.basename(png))] = (png, 'any')
bad = [p for p, (s, want) in plan.items() if want != 'any' and sha(p) != want]
if bad: sys.exit('changed on live since the stage was built (rebuild with tools/build_panels.py):\n  ' + '\n  '.join(bad))
for p, (s, want) in plan.items():
    if not p.endswith('.png'): print(os.path.relpath(p, GAME), (sha(p) or '-')[:8], '->', sha(s)[:8])
print(sum(p.endswith('.png') for p in plan), 'panel images ->', os.path.join(MOD, r'data\ui_hd\dlva_panels'))
if '--dry' in sys.argv: sys.exit(0)
if running(): sys.exit('game is running: close it first')
bk = os.path.join(HERE, 'backup-panels-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk); man = {}
for p, (s, want) in plan.items():
    b = sha(p)
    if b: shutil.copy2(p, os.path.join(bk, b[:16] + '_' + os.path.basename(p)))
    os.makedirs(os.path.dirname(p), exist_ok=True); shutil.copy2(s, p); man[p] = (b, sha(p))
json.dump(man, open(os.path.join(bk, 'FILES.json'), 'w'), indent=1)
print('installed %d files; rollback: py -3.13 tools/install_panels.py --rollback %s' % (len(man), bk))
