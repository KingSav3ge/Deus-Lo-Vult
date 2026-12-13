"""Install a data-folder stage into the Steam mod. Guards on base hashes, backs up, moves map.rwm aside, writes a receipt.
usage: install_stage.py STAGE_DATA BASE.json     (BASE.json: {"base": {"/world/...": sha256, ...}})
       install_stage.py --rollback BACKUP_DIR
Only the files listed in BASE.json are installed; each live file must still match its base hash."""
import sys, os, shutil, hashlib, json, subprocess, datetime
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('game is running: close it first')
now = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
RWM = os.path.join(MOD, 'world', 'maps', 'base', 'map.rwm')
if sys.argv[1] == '--rollback':
    bk = sys.argv[2]; files = json.load(open(os.path.join(bk, 'FILES.json')))
    for f in files:
        shutil.copy2(os.path.join(bk, 'data' + f), MOD + f); print('restored', f, sha(MOD + f)[:8])
    np_ = os.path.join(bk, 'NEW.json')
    for f in (json.load(open(np_)) if os.path.exists(np_) else []):
        if os.path.exists(MOD + f): os.remove(MOD + f); print('removed new file', f)
    if os.path.exists(RWM): shutil.move(RWM, os.path.join(bk, 'map.rwm.after-rollback-' + now))
    sys.exit(0)
ST, BJ = sys.argv[1], sys.argv[2]
base = json.load(open(BJ))['base']
bad = [f for f, h in base.items() if (os.path.exists(MOD + f) if h is None else (not os.path.exists(MOD + f) or sha(MOD + f) != h))]
if bad: sys.exit('live changed since base, rebuild first: ' + ', '.join(bad[:10]))
bk = os.path.join(HERE, 'backup-' + now); os.makedirs(bk)
rec = ['# Install receipt', '', '- Time: %s local' % now, '- Stage: %s' % os.path.abspath(ST), '', '| File | Before | After |', '|---|---|---|']
new = [f for f, h in base.items() if h is None]
for f in base:
    if base[f] is None: continue
    os.makedirs(os.path.dirname(bk + '/data' + f), exist_ok=True)
    shutil.copy2(MOD + f, bk + '/data' + f); assert sha(bk + '/data' + f) == base[f]
    shutil.copy2(ST + f, MOD + f); assert sha(MOD + f) == sha(ST + f)
    rec.append('| %s | %s | %s |' % (f, base[f][:8], sha(MOD + f)[:8]))
json.dump(new, open(os.path.join(bk, 'NEW.json'), 'w'))
for f in new:
    os.makedirs(os.path.dirname(MOD + f), exist_ok=True); shutil.copy2(ST + f, MOD + f); assert sha(MOD + f) == sha(ST + f)
if new: rec.append('| %d new files | - | added (rollback removes them) |' % len(new))
json.dump([f for f in base if base[f] is not None], open(os.path.join(bk, 'FILES.json'), 'w'))
if os.path.exists(RWM): shutil.move(RWM, os.path.join(bk, 'map.rwm')); rec.append('\nmap.rwm moved into the backup folder.')
else: rec.append('\nNo map.rwm was present.')
rec += ['', 'Rollback (game closed): `python tools/install_stage.py --rollback %s`' % bk]
open(os.path.join(bk, 'INSTALL-RECEIPT.md'), 'w').write('\n'.join(rec)); print('\n'.join(rec))
