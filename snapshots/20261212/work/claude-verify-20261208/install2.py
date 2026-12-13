"""Install the launch-test fix: dlva_building_reserve_pilot.nut ::Battle guard (85500412 -> 4e9748d2).
  py -3.13 install2.py --check | --install | --rollback"""
import os, sys, shutil, hashlib, subprocess, datetime, glob
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
N = 'dlva_building_reserve_pilot.nut'
LIVE = os.path.join(GAME, 'script', 'modules', N)
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'stage2', 'script', 'modules', N)
BASE = '85500412'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
mode = sys.argv[1] if len(sys.argv) > 1 else '--check'
print('live', sha(LIVE), 'built on', BASE, 'stage', sha(SRC))
if mode == '--check':
    sys.exit(0)
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl:
    sys.exit('game is running: close it first')
if mode == '--rollback':
    b = sorted(glob.glob(os.path.join(HERE, 'backup2-*')))[-1]
    shutil.copy2(os.path.join(b, N), LIVE)
    sys.exit('restored ' + sha(LIVE))
if sha(LIVE) != BASE:
    sys.exit('live changed since staging: rerun tools/build_reservefix.py and update BASE')
b = os.path.join(HERE, 'backup2-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
os.makedirs(b)
shutil.copy2(LIVE, os.path.join(b, N))
shutil.copy2(SRC, LIVE)
print('installed', sha(LIVE), 'OK' if sha(LIVE) == sha(SRC) else 'MISMATCH', '| backup', b)
