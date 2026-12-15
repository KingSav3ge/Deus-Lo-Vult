"""Install settlement + ruler/heir titles on LIVE, rebuilt from whatever is live.
Usage: python apply_titles.py install | rollback <backup dir>. Refuses while the game runs."""
import sys, os, shutil, hashlib, subprocess, json, datetime
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
DATA = GAME + r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
FILES = ['export_descr_ancillaries.txt', r'text\english\export_ancillaries.txt']
NUT = GAME + r"\script\modules\dlva_titles.nut"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    for f in FILES: shutil.copy2(os.path.join(sys.argv[2], f), os.path.join(DATA, f)); print('restored', f, sha(os.path.join(DATA, f)))
    if os.path.exists(NUT): os.remove(NUT); print('removed', NUT)
    sys.exit()
ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S'); b = os.path.join(HERE, 'backup-titles-' + ts)
os.makedirs(os.path.join(b, 'text', 'english'))
rec = {'time': ts}
for f in FILES: shutil.copy2(os.path.join(DATA, f), os.path.join(b, f)); rec[f] = [sha(os.path.join(DATA, f))]
out = os.path.join(b, 'patched')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'build_titles.py'), DATA, out], check=True)
for f in FILES:
    shutil.copy2(os.path.join(out, f), os.path.join(DATA, f)); rec[f].append(sha(os.path.join(DATA, f))); print(f, rec[f][0], '->', rec[f][1])
shutil.copy2(os.path.join(out, 'script', 'modules', 'dlva_titles.nut'), NUT); rec['dlva_titles.nut'] = sha(NUT); print('nut', rec['dlva_titles.nut'])
json.dump(rec, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1)
print('backup', b)
