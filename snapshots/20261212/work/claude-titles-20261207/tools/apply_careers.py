"""Install careers x titles/offices/ancillaries + re-rendered title/office scripts, rebuilt on LIVE.
Usage: python apply_careers.py install | rollback <backup dir>. Refuses while the game runs."""
import sys, os, shutil, hashlib, subprocess, json, datetime
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
DATA = GAME + r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"; MOD = GAME + r"\script\modules"
FILES = ['export_descr_character_traits.txt', 'export_descr_ancillaries.txt']; NUTS = ['dlva_titles.nut', 'dlva_offices.nut']
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    for f in FILES: shutil.copy2(os.path.join(sys.argv[2], f), os.path.join(DATA, f)); print('restored', f)
    for n in NUTS: shutil.copy2(os.path.join(sys.argv[2], n), os.path.join(MOD, n)); print('restored', n)
    sys.exit()
b = os.path.join(HERE, 'backup-careers-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(b)
rec = {}
for f in FILES: shutil.copy2(os.path.join(DATA, f), os.path.join(b, f)); rec[f] = [sha(os.path.join(DATA, f))]
for n in NUTS: shutil.copy2(os.path.join(MOD, n), os.path.join(b, n)); rec[n] = [sha(os.path.join(MOD, n))]
out = os.path.join(b, 'patched')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'build_career_links.py'), DATA, out], check=True)
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'render_nuts.py'), DATA, out], check=True)
for f in FILES: shutil.copy2(os.path.join(out, f), os.path.join(DATA, f)); rec[f].append(sha(os.path.join(DATA, f)))
for n in NUTS: shutil.copy2(os.path.join(out, 'script', 'modules', n), os.path.join(MOD, n)); rec[n].append(sha(os.path.join(MOD, n)))
for k, v in rec.items(): print(k, v[0], '->', v[1])
json.dump(rec, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1); print('backup', b)
