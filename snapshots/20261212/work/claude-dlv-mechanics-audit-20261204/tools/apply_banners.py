"""Install batch 8 (royal banners for every faction) on LIVE, rebuilt from whatever is live.
Usage: python apply_traits.py install | rollback <backup dir>. Refuses while the game runs."""
import sys, os, shutil, hashlib, subprocess, json, datetime
DATA = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
FILES = ['export_descr_ancillaries.txt', r'text\export_ancillaries.txt', r'text\english\export_ancillaries.txt']
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    for f in FILES: shutil.copy2(os.path.join(sys.argv[2], f), os.path.join(DATA, f)); print('restored', f, sha(os.path.join(DATA, f)))
    sys.exit()
ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S'); b = os.path.join(HERE, 'backup-banners-' + ts); os.makedirs(b)
rec = {'time': ts}
os.makedirs(os.path.join(b, 'text', 'english'))
for f in FILES: shutil.copy2(os.path.join(DATA, f), os.path.join(b, f)); rec[f] = [sha(os.path.join(DATA, f))]
out = os.path.join(b, 'patched')
os.makedirs(out)
for f in FILES[:1]: shutil.copy2(os.path.join(DATA, f), os.path.join(out, f))
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'patch_banners.py'), out, DATA, out], check=True)
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'patch_balance.py'), out], check=True)
for f in FILES:
    shutil.copy2(os.path.join(out, f), os.path.join(DATA, f)); rec[f].append(sha(os.path.join(DATA, f)))
    print(f, rec[f][0], '->', rec[f][1])
json.dump(rec, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1)
print('backup', b)
