"""Install the re-projection stage. Guards on base hashes, backs up, moves map.rwm aside, writes a receipt.
usage: install_stage.py            (from the stage folder's parent; uses stage/ and stage/BASE.json)
       install_stage.py --rollback BACKUP_DIR
Keys '/world/...' live under the mod data folder; '@game/script/...' under the game folder."""
import sys, os, shutil, hashlib, json, subprocess, datetime
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def live(k): return os.path.join(GAME, k[6:]) if k.startswith('@game/') else MOD + k
def staged(k): return os.path.join(HERE, 'stage', k[6:]) if k.startswith('@game/') else os.path.join(HERE, 'stage', 'data') + k
def bkp(bk, k): return os.path.join(bk, 'game', k[6:]) if k.startswith('@game/') else os.path.join(bk, 'data') + k
out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('game is running: close it first')
now = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
RWM = os.path.join(MOD, 'world', 'maps', 'base', 'map.rwm')
if len(sys.argv) > 2 and sys.argv[1] == '--rollback':
    bk = sys.argv[2]
    for k in json.load(open(os.path.join(bk, 'FILES.json'))): shutil.copy2(bkp(bk, k), live(k)); print('restored', k, sha(live(k))[:8])
    for k in json.load(open(os.path.join(bk, 'NEW.json'))):
        if os.path.exists(live(k)): os.remove(live(k)); print('removed new file', k)
    if os.path.exists(RWM): shutil.move(RWM, os.path.join(bk, 'map.rwm.after-rollback-' + now))
    sys.exit(0)
B = json.load(open(os.path.join(HERE, 'stage', 'BASE.json'))); base, stg = B['base'], B['stage']
bad = [k for k, h in base.items() if (os.path.exists(live(k)) if h is None else (not os.path.exists(live(k)) or sha(live(k)) != h))]
if bad: sys.exit('live changed since base, rebuild first: ' + ', '.join(bad[:10]))
bad = [k for k in base if sha(staged(k)) != stg[k]]
if bad: sys.exit('stage changed since BASE.json was written: ' + ', '.join(bad[:10]))
bk = os.path.join(HERE, 'backup-' + now); os.makedirs(bk)
rec = ['# Install receipt', '', '- Time: %s local' % now, '', '| File | Before | After |', '|---|---|---|']
for k, h in base.items():
    if h is None: continue
    os.makedirs(os.path.dirname(bkp(bk, k)), exist_ok=True); shutil.copy2(live(k), bkp(bk, k)); assert sha(bkp(bk, k)) == h
for k, h in base.items():
    os.makedirs(os.path.dirname(live(k)), exist_ok=True); shutil.copy2(staged(k), live(k)); assert sha(live(k)) == stg[k]
    rec.append('| %s | %s | %s |' % (k, (h or 'new')[:8], stg[k][:8]))
json.dump([k for k, h in base.items() if h is not None], open(os.path.join(bk, 'FILES.json'), 'w'))
json.dump([k for k, h in base.items() if h is None], open(os.path.join(bk, 'NEW.json'), 'w'))
if os.path.exists(RWM): shutil.move(RWM, os.path.join(bk, 'map.rwm')); rec.append('\nmap.rwm moved into the backup folder.')
rec += ['', 'Rollback (game closed): `py -3.13 tools/install_stage.py --rollback %s`' % bk]
open(os.path.join(bk, 'INSTALL-RECEIPT.md'), 'w').write('\n'.join(rec)); print('\n'.join(rec))
