"""Install the feature-gaps stage (gunpowder, Tokus events, DLV historic events, campaign_db tags, event pictures).
usage: py -3.13 tools/install_gaps.py [--dry] | --rollback DIR    (game closed)"""
import sys, os, shutil, hashlib, json, subprocess, datetime
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'stage')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def running(): return any(n in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower() for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
if len(sys.argv) > 2 and sys.argv[1] == '--rollback':
    if running(): sys.exit('game is running')
    bk = sys.argv[2]; man = json.load(open(os.path.join(bk, 'FILES.json')))
    for p, (b, a) in man.items():
        if sha(p) != a: sys.exit('%s changed since install: restore by hand' % p)
    for p, (b, a) in man.items():
        if b is None: os.remove(p); print('removed', p)
        else: shutil.copy2(os.path.join(bk, b[:16] + '_' + os.path.basename(p)), p); print('rolled back', p)
    sys.exit(0)
base = json.load(open(os.path.join(ST, 'BASE.json')))
new = 0
for rel, want in base.items():
    if sha(os.path.join(GAME, rel)) != want: sys.exit('%s changed on live since the stage was built: rebuild' % rel)
    if want is None: new += 1
    else: print(rel, want[:8], '->', sha(os.path.join(ST, rel))[:8])
print('%d changed files, %d new pictures' % (len(base) - new, new))
if '--dry' in sys.argv: sys.exit(0)
if running(): sys.exit('game is running: close it first')
bk = os.path.join(HERE, 'backup-gaps-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk); man = {}
for rel in base:
    p = os.path.join(GAME, rel); b = sha(p)
    if b is not None: shutil.copy2(p, os.path.join(bk, b[:16] + '_' + os.path.basename(p)))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    shutil.copy2(os.path.join(ST, rel), p); man[p] = (b, sha(p))
json.dump(man, open(os.path.join(bk, 'FILES.json'), 'w'), indent=1)
print('installed %d files; rollback: py -3.13 tools/install_gaps.py --rollback %s' % (len(man), bk))
