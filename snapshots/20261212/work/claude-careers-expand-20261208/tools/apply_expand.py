"""Install the careers expansion, rebuilt on LIVE EDCT/EDAN/VnVs.
Usage: python apply_expand.py install | rollback <backup dir>. Refuses while the game runs."""
import sys, os, shutil, hashlib, subprocess, json, datetime
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
DATA = GAME + r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
FILES = ['export_descr_character_traits.txt', 'export_descr_ancillaries.txt', os.path.join('text', 'english', 'export_VnVs.txt')]
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    for f in FILES: shutil.copy2(os.path.join(sys.argv[2], os.path.basename(f)), os.path.join(DATA, f)); print('restored', f)
    sys.exit()
b = os.path.join(HERE, 'backup-expand-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(b)
rec = {}
for f in FILES: shutil.copy2(os.path.join(DATA, f), os.path.join(b, os.path.basename(f))); rec[f] = [sha(os.path.join(DATA, f))]
out = os.path.join(b, 'patched')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'build_careers_expand.py'), DATA, out], check=True)
for f in FILES: shutil.copy2(os.path.join(out, f), os.path.join(DATA, f)); rec[f].append(sha(os.path.join(DATA, f)))
for k, v in rec.items(): print(k, v[0], '->', v[1])
json.dump(rec, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1); print('backup', b)
