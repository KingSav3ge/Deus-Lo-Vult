"""Hotfix: dlva_titles.nut 'delete H[key]' -> H.$rawdelete(key) (Quirrel has no delete). Re-renders on live, copies titles nut only.
Usage: python apply_nutfix.py install | rollback <backup dir>. Refuses while the game runs."""
import sys, os, shutil, hashlib, subprocess, datetime
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
DATA = GAME + r"\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"; MOD = GAME + r"\script\modules"; N = 'dlva_titles.nut'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    shutil.copy2(os.path.join(sys.argv[2], N), os.path.join(MOD, N)); sys.exit('restored ' + N)
b = os.path.join(HERE, 'backup-nutfix-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(b)
shutil.copy2(os.path.join(MOD, N), os.path.join(b, N)); before = sha(os.path.join(MOD, N))
out = os.path.join(b, 'patched')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'render_nuts.py'), DATA, out], check=True)
new = open(os.path.join(out, 'script', 'modules', N), encoding='utf-8').read()
if 'delete ' in new: sys.exit('render still has delete')
shutil.copy2(os.path.join(out, 'script', 'modules', N), os.path.join(MOD, N))
print(N, before, '->', sha(os.path.join(MOD, N))); print('backup', b)
