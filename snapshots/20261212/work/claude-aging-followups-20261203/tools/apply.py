"""Install aging follow-ups on the LIVE install, rebuilt from whatever is live.
Usage: python apply.py install vnv|career|vnv career  |  rollback <backup dir>
Refuses while medieval2.exe / M2EX.exe runs."""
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
        if os.path.exists(os.path.join(b, f)):
            shutil.copy2(os.path.join(b, f), os.path.join(DATA, f)); print('restored', f, sha(os.path.join(DATA, f))[:8])
    sys.exit()
what = sys.argv[2:] or ['vnv']
ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
b = os.path.join(HERE, 'backup-' + ts); out = os.path.join(b, 'patched')
for f in FILES:
    os.makedirs(os.path.dirname(os.path.join(b, f)), exist_ok=True)
    shutil.copy2(os.path.join(DATA, f), os.path.join(b, f))
before = {f: sha(os.path.join(DATA, f)) for f in FILES}
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'followups.py'), 'build', DATA, out] + what, check=True)
for f in FILES:
    if os.path.exists(os.path.join(out, f)): shutil.copy2(os.path.join(out, f), os.path.join(DATA, f))
after = {f: sha(os.path.join(DATA, f)) for f in FILES}
json.dump({'what': what, 'before': before, 'after': after, 'time': ts}, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1)
for f in FILES: print(f, before[f][:8], '->', after[f][:8])
print('backup', b)
