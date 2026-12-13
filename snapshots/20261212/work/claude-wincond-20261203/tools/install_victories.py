"""Install the prestige-victories stage: mod data files (hash-guarded) + <game>/script/modules/dlva_victories.nut.
usage: install_victories.py STAGE_DIR        (STAGE_DIR has data/, game-script/, BASE.json)
       install_victories.py --rollback BACKUP_DIR"""
import sys, os, shutil, hashlib, json, subprocess, datetime
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def gp(f): return os.path.join(GAME, *f.strip('/').split('/'))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('game is running: close it first')
now = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
if sys.argv[1] == '--rollback':
    bk = sys.argv[2]; man = json.load(open(os.path.join(bk, 'FILES.json')))
    for f in man['data']: shutil.copy2(os.path.join(bk, 'data' + f), MOD + f); print('restored', f, sha(MOD + f)[:8])
    for f in man['new_game_files']:
        p = gp(f)
        if os.path.exists(p): os.remove(p); print('removed', p)
    sys.exit(0)
ST = sys.argv[1]; B = json.load(open(os.path.join(ST, 'BASE.json')))
bad = [f for f, h in B['base'].items() if sha(MOD + f) != h]
if bad: sys.exit('live changed since build, rebuild first: ' + ', '.join(bad))
for f in B['new_game_files']:
    if os.path.exists(gp(f)): sys.exit('already present: ' + f + ' (roll back or remove first)')
bk = os.path.join(HERE, 'backup-victories-' + now); os.makedirs(bk)
rec = ['# Victories install receipt', '', '- Time: %s local' % now, '', '| File | Before | After |', '|---|---|---|']
for f in B['base']:
    os.makedirs(os.path.dirname(bk + '/data' + f), exist_ok=True)
    shutil.copy2(MOD + f, bk + '/data' + f)
    shutil.copy2(ST + '/data' + f, MOD + f)
    rec.append('| %s | %s | %s |' % (f, B['base'][f][:8], sha(MOD + f)[:8]))
for f in B['new_game_files']:
    dst = gp(f); shutil.copy2(os.path.join(ST, 'game-script', 'modules', os.path.basename(f)), dst)
    rec.append('| <game>%s | new | %s |' % (f, sha(dst)[:8]))
json.dump({'data': list(B['base']), 'new_game_files': B['new_game_files']}, open(os.path.join(bk, 'FILES.json'), 'w'))
rec += ['', 'Text/script stage: map.rwm left in place.', '', 'Rollback (game closed): `python tools/install_victories.py --rollback %s`' % bk]
open(os.path.join(bk, 'INSTALL-RECEIPT.md'), 'w').write('\n'.join(rec)); print('\n'.join(rec))
