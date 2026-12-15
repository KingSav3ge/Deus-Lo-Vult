"""Install / roll back the picker ownership maps.
usage: py install.py [--dry] | --rollback BACKUP_DIR
Refuses if the game is running or the live descr_strat/map_regions changed since build (rebuild with build.py)."""
import os, sys, json, shutil, hashlib, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__))
G = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MOD = 'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'; CAMP = 'world/maps/campaign/imperial_campaign'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if any(x in tl for x in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('game is running; close it first')
if sys.argv[1:2] == ['--rollback']:
    B = sys.argv[2]; rec = json.load(open(os.path.join(B, 'record.json')))
    for rel, had in rec.items():
        dst = os.path.join(G, rel)
        if had: shutil.copy2(os.path.join(B, rel), dst)
        elif os.path.exists(dst): os.remove(dst)
    print('rolled back', len(rec)); sys.exit()
man = json.load(open(os.path.join(HERE, 'MANIFEST.json')))
D = os.path.join(G, MOD)
if sha(os.path.join(D, CAMP, 'descr_strat.txt')) != man['strat'] or sha(os.path.join(D, 'world/maps/base/map_regions.tga')) != man['regions']:
    sys.exit('live strat or regions changed since build; run build.py again')
S = os.path.join(HERE, 'stage')
files = [os.path.relpath(os.path.join(r, f), S).replace(os.sep, '/') for r, _, fs in os.walk(S) for f in fs]
for rel in files: assert sha(os.path.join(S, rel)) == man['files'][rel.split('map_', 1)[1][:-4]]['sha'], rel
print(len(files), 'maps', '(dry run)' if '--dry' in sys.argv else '')
if '--dry' in sys.argv: sys.exit()
B = os.path.join(HERE, 'backup-' + time.strftime('%Y%m%d-%H%M%S')); rec = {}
for rel in files:
    dst = os.path.join(G, rel); rec[rel] = os.path.exists(dst)
    if rec[rel]: os.makedirs(os.path.dirname(os.path.join(B, rel)), exist_ok=True); shutil.copy2(dst, os.path.join(B, rel))
os.makedirs(B, exist_ok=True); json.dump(rec, open(os.path.join(B, 'record.json'), 'w'), indent=1)
for rel in files: shutil.copy2(os.path.join(S, rel), os.path.join(G, rel))
bad = [rel for rel in files if sha(os.path.join(G, rel)) != sha(os.path.join(S, rel))]
print('installed', len(files), 'backup', B, 'readback errors', bad or 'none')
print('rollback: py install.py --rollback "%s"' % B)
