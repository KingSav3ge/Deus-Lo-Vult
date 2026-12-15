"""Install batch 6 (court events) on the LIVE campaign_script, rebuilt from whatever is live.
Usage: python apply.py install | rollback <backup dir>. Refuses while the game runs."""
import sys, os, shutil, hashlib, subprocess, json, datetime
DATA = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data"
F = r'world\maps\campaign\imperial_campaign\campaign_script.txt'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    shutil.copy2(os.path.join(sys.argv[2], 'campaign_script.txt'), os.path.join(DATA, F)); print('restored', sha(os.path.join(DATA, F))[:8]); sys.exit()
ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S'); b = os.path.join(HERE, 'backup-events-' + ts); os.makedirs(b)
shutil.copy2(os.path.join(DATA, F), os.path.join(b, 'campaign_script.txt'))
before = sha(os.path.join(DATA, F)); out = os.path.join(b, 'patched')
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'tools', 'patch_events.py'), DATA, out], check=True)
shutil.copy2(os.path.join(out, F), os.path.join(DATA, F))
json.dump({'before': before, 'after': sha(os.path.join(DATA, F)), 'time': ts}, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1)
print('campaign_script', before[:8], '->', sha(os.path.join(DATA, F))[:8], 'backup', b)
