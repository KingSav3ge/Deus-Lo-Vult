"""Launch-test fix 1 (12-05): UI kit compile fix ('base' is reserved in Quirrel), realm RNG + capital-fee guard,
and reveal v3 (waters off known coasts). Hash-guarded, backup + rollback.
usage: py -3.13 tools/install_fix1.py [--dry] | --rollback DIR    (game closed)"""
import sys, os, shutil, hashlib, json, subprocess, datetime
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ST = os.path.join(HERE, 'fix1')
REVEAL = os.path.join(os.path.dirname(HERE), 'claude-reveal-20261205', 'tools', 'apply_reveal.py')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def running(): return any(n in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower() for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
if len(sys.argv) > 2 and sys.argv[1] == '--rollback':
    if running(): sys.exit('game is running')
    bk = sys.argv[2]; man = json.load(open(os.path.join(bk, 'FILES.json')))
    for p, (b, a) in man.items():
        if sha(p) != a: sys.exit('%s changed since install: restore by hand' % p)
    for p, (b, a) in man.items():
        shutil.copy2(os.path.join(bk, b[:16] + '_' + os.path.basename(p)), p); print('rolled back', p)
    print('reveal: python', REVEAL, 'rollback <its backup dir>'); sys.exit(0)
base = json.load(open(os.path.join(ST, 'BASE.json')))
for rel, want in base.items():
    if sha(os.path.join(GAME, rel)) != want: sys.exit('%s changed on live since the fix was built: rebuild' % rel)
    print(rel, want[:8], '->', sha(os.path.join(ST, rel))[:8])
if '--dry' in sys.argv: sys.exit(0)
if running(): sys.exit('game is running: close it first')
bk = os.path.join(HERE, 'backup-fix1-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk); man = {}
for rel in base:
    p = os.path.join(GAME, rel); b = sha(p)
    shutil.copy2(p, os.path.join(bk, b[:16] + '_' + os.path.basename(p))); shutil.copy2(os.path.join(ST, rel), p); man[p] = (b, sha(p))
json.dump(man, open(os.path.join(bk, 'FILES.json'), 'w'), indent=1)
print('installed %d files; rollback: py -3.13 tools/install_fix1.py --rollback %s' % (len(man), bk))
r = subprocess.run([sys.executable, REVEAL, 'install'], capture_output=True, text=True); print(r.stdout[-600:], r.stderr[-600:])
