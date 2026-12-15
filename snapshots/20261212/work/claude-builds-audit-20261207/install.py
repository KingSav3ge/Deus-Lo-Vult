"""Install the 12-07 builds-audit stage: EDB non-owner recruit cleanup (needs live EDB d190dd07), modeldb 82 texture
entries (needs live modeldb ac65f97d), 58 unit cards/info pics (add-only).
  py -3.13 install.py   |   py -3.13 install.py --rollback
Refuses unless: no medieval2/kingdoms/m2ex process, system.log ends with a clean shutdown, every replaced live file
still has the hash recorded in BASE.json, and no added file already exists. Backs up replaced files, verifies hashes,
writes INSTALL-RECEIPT.json. Rollback restores the backup and deletes the added files."""
import os, sys, json, shutil, hashlib, subprocess, datetime
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
HERE = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(HERE, 'stage', 'data')
REC = os.path.join(HERE, 'INSTALL-RECEIPT.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
L = lambda rel: os.path.join(D, *rel.split('/'))

def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = open(os.path.join(G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1')
    if 'sprites_close()' not in tail.strip().splitlines()[-1]: sys.exit('REFUSED: system.log does not end with a clean shutdown')

if '--rollback' in sys.argv:
    game_closed(); r = json.load(open(REC))
    for rel in r['replaced']: shutil.copyfile(os.path.join(r['backup'], *rel.split('/')), L(rel))
    for rel in r['added']:
        if os.path.exists(L(rel)): os.remove(L(rel))
    bad = [rel for rel, h in r['before'].items() if sha(L(rel)) != h]
    print('rolled back; mismatches:', bad or 'none'); sys.exit(1 if bad else 0)

game_closed()
base = json.load(open(os.path.join(HERE, 'BASE.json'))); adds = json.load(open(os.path.join(HERE, 'ADDS.json')))
stale = [rel for rel, h in base.items() if sha(L(rel)) != h]
if stale: sys.exit('REFUSED: live changed since staging (rebuild the stage on live): %s' % stale)
exist = [a for a in adds if os.path.exists(L(a))]
if exist: sys.exit('REFUSED: added files already exist: %s' % exist[:5])
bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
for rel in base:
    os.makedirs(os.path.dirname(os.path.join(bk, *rel.split('/'))), exist_ok=True)
    shutil.copyfile(L(rel), os.path.join(bk, *rel.split('/')))
after = {}
for rel in list(base) + adds:
    os.makedirs(os.path.dirname(L(rel)), exist_ok=True)
    shutil.copyfile(os.path.join(ST, *rel.split('/')), L(rel))
    after[rel] = sha(L(rel))
bad = [rel for rel, h in after.items() if h != sha(os.path.join(ST, *rel.split('/')))]
json.dump({'time': datetime.datetime.utcnow().isoformat() + 'Z', 'backup': bk, 'replaced': list(base), 'added': adds,
           'before': base, 'after': after}, open(REC, 'w'), indent=1)
print('installed %d replaced + %d added; backup %s; hash mismatches: %s' % (len(base), len(adds), bk, bad or 'none'))
print('rollback: py -3.13 "%s" --rollback' % os.path.abspath(__file__))
