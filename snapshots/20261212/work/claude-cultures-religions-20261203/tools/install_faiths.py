"""Install a build_faiths.py stage: guarded on BASE.json hashes, backs up, copies changed files, new files (pips),
the game-wide script module, moves map.rwm aside (descr_regions changes), writes a receipt.
usage: python install_faiths.py STAGE_DIR          (game closed)
       python install_faiths.py --rollback BACKUP_DIR
"""
import sys, os, shutil, hashlib, json, subprocess, datetime
MOD = os.environ.get('MODDATA') or r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
GAME_MODULES = os.environ.get('GAME_MODULES') or r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\script\modules'
HERE = os.environ.get('BACKUP_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RWM = os.path.join(MOD, 'world', 'maps', 'base', 'map.rwm')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('game is running: close it first')
now = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
if sys.argv[1] == '--rollback':
    bk = sys.argv[2]; r = json.load(open(os.path.join(bk, 'RECEIPT.json')))
    for f in r['replaced']: shutil.copy2(os.path.join(bk, 'data' + f), MOD + f); print('restored', f)
    for f in r['added']:
        p = MOD + f if not f.startswith('GAME:') else os.path.join(GAME_MODULES, f[5:])
        if os.path.exists(p): os.remove(p); print('removed', p)
    for f in r.get('deleted', []): os.makedirs(os.path.dirname(MOD + f), exist_ok=True); shutil.copy2(os.path.join(bk, 'deleted' + f), MOD + f); print('restored deleted', f)
    if r.get('map_rwm') and os.path.exists(RWM): shutil.move(RWM, os.path.join(bk, 'map.rwm.after-rollback-' + now))
    sys.exit(0)
ST = sys.argv[1]; B = json.load(open(os.path.join(ST, 'BASE.json')))
bad = [f for f, h in B['base'].items() if sha(MOD + f) != h]
if bad: sys.exit('live changed since build, rebuild first: ' + ', '.join(bad))
bk = os.path.join(HERE, 'backup-faiths-' + now); os.makedirs(bk)
rec = {'time': now, 'stage': os.path.abspath(ST), 'replaced': [], 'added': [], 'hashes': {}}
for f in B['base']:
    os.makedirs(os.path.dirname(bk + '/data' + f), exist_ok=True)
    shutil.copy2(MOD + f, bk + '/data' + f)
    shutil.copy2(ST + '/data' + f, MOD + f); rec['replaced'].append(f); rec['hashes'][f] = [B['base'][f][:8], sha(MOD + f)[:8]]
for f in B.get('new_files', []):
    if os.path.exists(MOD + f): sys.exit('new file already exists, not overwriting: ' + f)
    os.makedirs(os.path.dirname(MOD + f), exist_ok=True); shutil.copy2(ST + '/data' + f, MOD + f); rec['added'].append(f)
rec['deleted'] = []
for f in B.get('delete_files', []):
    if os.path.exists(MOD + f):
        os.makedirs(os.path.dirname(bk + '/deleted' + f), exist_ok=True); shutil.copy2(MOD + f, bk + '/deleted' + f); os.remove(MOD + f); rec['deleted'].append(f)
gs = os.path.join(ST, 'game-script', 'modules')
if os.path.isdir(gs):
    for fn in os.listdir(gs):
        dst = os.path.join(GAME_MODULES, fn)
        if os.path.exists(dst): shutil.copy2(dst, os.path.join(bk, fn + '.before'))
        shutil.copy2(os.path.join(gs, fn), dst); rec['added'].append('GAME:' + fn)
if os.path.exists(RWM) and any('descr_regions' in f for f in B['base']): shutil.move(RWM, os.path.join(bk, 'map.rwm')); rec['map_rwm'] = 'moved into backup'
json.dump(rec, open(os.path.join(bk, 'RECEIPT.json'), 'w'), indent=1)
print(json.dumps(rec, indent=1)); print('rollback: python tools/install_faiths.py --rollback', bk)
