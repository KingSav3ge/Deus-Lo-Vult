"""Install a harmonize stage into the Steam mod, with hash guard, backup, map.rwm move-aside and receipt.
usage: install.py STAGE_DIR            (install)
       install.py --rollback BACKUP_DIR"""
import sys, os, shutil, hashlib, json, subprocess, datetime
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps'
DEST = {'map_ground_types.tga': 'base', 'map_heights.hgt': 'base', 'map_heights.tga': 'base',
        'descr_strat.txt': r'campaign\imperial_campaign'}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def game_running():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
if game_running(): sys.exit('game is running: close it first')
now = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
if sys.argv[1] == '--rollback':
    bk = sys.argv[2]
    for f, d in DEST.items():
        if not os.path.exists(os.path.join(bk, f)): continue
        shutil.copy2(os.path.join(bk, f), os.path.join(MOD, d, f)); print('restored', f, sha(os.path.join(MOD, d, f))[:8])
    rwm = os.path.join(MOD, 'base', 'map.rwm')
    if os.path.exists(rwm): shutil.move(rwm, os.path.join(bk, 'map.rwm.after-rollback-' + now))
    sys.exit(0)
ST = sys.argv[1]
BASEDIR = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else os.path.join(HERE, 'baseline')
if '--files' in sys.argv: DEST = {f: DEST[f] for f in sys.argv[sys.argv.index('--files') + 1].split(',')}
base = {f: sha(os.path.join(BASEDIR, f)) for f in DEST}
live = {f: sha(os.path.join(MOD, d, f)) for f, d in DEST.items()}
bad = [f for f in DEST if base[f] != live[f]]
if bad: sys.exit('live files changed since the baseline, rebuild first: ' + ', '.join('%s live %s' % (f, live[f][:8]) for f in bad))
bk = os.path.join(HERE, 'backup-' + now); os.makedirs(bk)
rec = ['# Harmonize install receipt', '', '- Time: %s local' % now, '- Stage: %s' % os.path.abspath(ST), '',
       '| File | Before | After |', '|---|---|---|']
for f, d in DEST.items():
    tgt = os.path.join(MOD, d, f); shutil.copy2(tgt, os.path.join(bk, f))
    assert sha(os.path.join(bk, f)) == live[f]
    shutil.copy2(os.path.join(ST, f), tgt)
    assert sha(tgt) == sha(os.path.join(ST, f))
    rec.append('| %s | %s | %s |' % (f, live[f][:8], sha(tgt)[:8]))
rwm = os.path.join(MOD, 'base', 'map.rwm')
if os.path.exists(rwm): shutil.move(rwm, os.path.join(bk, 'map.rwm')); rec.append('\nmap.rwm moved into the backup folder.')
else: rec.append('\nNo map.rwm was present.')
rec += ['', 'Rollback (game closed): `python tools/install.py --rollback %s`' % bk]
open(os.path.join(bk, 'INSTALL-RECEIPT.md'), 'w').write('\n'.join(rec)); print('\n'.join(rec))
