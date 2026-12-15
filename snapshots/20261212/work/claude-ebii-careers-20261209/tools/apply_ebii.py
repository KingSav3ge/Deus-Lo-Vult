"""Install the EBII-idea stage (climes + provincial great offices), rebuilt on LIVE.
Usage: python apply_ebii.py install | rollback <backup dir>. Refuses while the game runs."""
import sys, os, shutil, hashlib, subprocess, json, datetime
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
DATA = GAME + r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"; MOD = GAME + r"\script\modules"
FILES = ['export_descr_character_traits.txt', 'export_descr_ancillaries.txt', r'text\english\export_VnVs.txt', r'text\english\export_ancillaries.txt']
NUTS = ['dlva_climes.nut', 'dlva_provinces.nut']; TITLES = 'dlva_titles.nut'   # titles nut re-rendered: slave faction skip (12-09 log)
TT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'claude-titles-20261207', 'tools', 'render_nuts.py')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else 'none'
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    for f in FILES: shutil.copy2(os.path.join(sys.argv[2], os.path.basename(f)), os.path.join(DATA, f)); print('restored', f)
    shutil.copy2(os.path.join(sys.argv[2], TITLES), os.path.join(MOD, TITLES)); print('restored', TITLES)
    for n in NUTS:
        p = os.path.join(MOD, n)
        if os.path.exists(p): os.remove(p); print('removed', n)
    sys.exit()
b = os.path.join(HERE, 'backup-ebii-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(b)
rec = {}
for f in FILES: shutil.copy2(os.path.join(DATA, f), os.path.join(b, os.path.basename(f))); rec[f] = [sha(os.path.join(DATA, f))]
out = os.path.join(b, 'patched')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'build_ebii.py'), DATA, out], check=True)
for f in FILES: shutil.copy2(os.path.join(out, f), os.path.join(DATA, f)); rec[f].append(sha(os.path.join(DATA, f)))
shutil.copy2(os.path.join(MOD, TITLES), os.path.join(b, TITLES)); rec[TITLES] = [sha(os.path.join(MOD, TITLES))]
subprocess.run([sys.executable, '-I', TT, DATA, out], check=True)
shutil.copy2(os.path.join(out, 'script', 'modules', TITLES), os.path.join(MOD, TITLES)); rec[TITLES].append(sha(os.path.join(MOD, TITLES)))
for n in NUTS: rec[n] = [sha(os.path.join(MOD, n))]; shutil.copy2(os.path.join(out, 'script', 'modules', n), os.path.join(MOD, n)); rec[n].append(sha(os.path.join(MOD, n)))
for k, v in rec.items(): print(k, v[0], '->', v[1])
json.dump(rec, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1); print('backup', b)
