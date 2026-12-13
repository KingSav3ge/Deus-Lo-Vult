"""Install careers v2 on the LIVE Steam install (rebuilds from whatever is live).
Usage: python apply.py install | rollback <backup dir>
Refuses if medieval2.exe / M2EX.exe is running, or if careers v2 is already live."""
import sys, os, shutil, hashlib, subprocess, json, datetime
DATA = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
FILES = ['export_descr_character_traits.txt', r'text\export_VnVs.txt', r'text\english\export_VnVs.txt']
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    b = sys.argv[2]
    for f in FILES:
        shutil.copy2(os.path.join(b, f), os.path.join(DATA, f)); print('restored', f, sha(os.path.join(DATA, f))[:8])
    sys.exit()
if sha(os.path.join(DATA, FILES[1])) != sha(os.path.join(DATA, FILES[2])):
    sys.exit('text\\export_VnVs.txt and text\\english\\export_VnVs.txt differ: reconcile first')
ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
b = os.path.join(HERE, 'backup-' + ts)
for f in FILES:
    os.makedirs(os.path.dirname(os.path.join(b, f)), exist_ok=True)
    shutil.copy2(os.path.join(DATA, f), os.path.join(b, f))
before = {f: sha(os.path.join(DATA, f)) for f in FILES}
out = os.path.join(b, 'patched')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'patch_careers.py'), DATA, out], check=True)
shutil.copy2(os.path.join(out, FILES[0]), os.path.join(DATA, FILES[0]))
shutil.copy2(os.path.join(out, 'text', 'export_VnVs.txt'), os.path.join(DATA, FILES[1]))
shutil.copy2(os.path.join(out, 'text', 'english', 'export_VnVs.txt'), os.path.join(DATA, FILES[2]))
after = {f: sha(os.path.join(DATA, f)) for f in FILES}
json.dump({'before': before, 'after': after, 'time': ts}, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1)
for f in FILES: print(f, before[f][:8], '->', after[f][:8])
print('backup', b)
