"""Install the re-rendered dlva_titles.nut + dlva_offices.nut (script only). install | rollback <backup dir>."""
import sys, os, shutil, hashlib, subprocess, datetime
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
DATA = GAME + r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"; MOD = GAME + r"\script\modules"
N = ['dlva_titles.nut', 'dlva_offices.nut']
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    for n in N: shutil.copy2(os.path.join(sys.argv[2], n), os.path.join(MOD, n)); print('restored', n)
    sys.exit()
b = os.path.join(HERE, 'backup-nuts-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(b)
for n in N: shutil.copy2(os.path.join(MOD, n), os.path.join(b, n))
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'render_nuts.py'), DATA, os.path.join(b, 'patched')], check=True)
for n in N:
    old = sha(os.path.join(MOD, n)); shutil.copy2(os.path.join(b, 'patched', 'script', 'modules', n), os.path.join(MOD, n)); print(n, old, '->', sha(os.path.join(MOD, n)))
print('backup', b)
