"""EBII recruitment fix (EDB only). Rebuilds on the LIVE EDB every run.
  py -3.13 -B install.py --check     dry run, writes nothing
  py -3.13 -B install.py             install: only after Ian's typed approval, game closed; backs up first
  py -3.13 -B install.py --rollback  restore that backup (refuses if the EDB changed since)"""
import os, sys, re, json, shutil, hashlib, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fix
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
LIVE = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data', 'export_descr_buildings.txt'); REC = os.path.join(HERE, 'RECEIPT.json')
sha = lambda b: hashlib.sha256(b).hexdigest(); R = lambda p: open(p, 'rb').read()
def game_closed():
    o = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in o for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    if 'sprites_close()' not in R(os.path.join(G, 'system.log.txt'))[-4000:].decode('latin-1').strip().splitlines()[-1]: sys.exit('REFUSED: system.log does not end with a clean shutdown')
if '--rollback' in sys.argv:
    game_closed(); r = json.load(open(REC))
    if sha(R(LIVE)) != r['after']: sys.exit('REFUSED: the live EDB changed since this install; undo the later install first')
    shutil.copyfile(r['backup'], LIVE); ok = sha(R(LIVE)) == r['before']; print('rolled back:', 'hash ok' if ok else 'MISMATCH'); sys.exit(not ok)
raw = R(LIVE); old = raw.decode('latin-1'); new, add = fix.patch(old); out = new.encode('latin-1'); n = sum(map(len, add.values()))
if not n: sys.exit('nothing to add: every level already has the lines')
it = iter(new.split('\n'))
if not all(any(a == b for b in it) for a in old.split('\n')): sys.exit('REFUSED: a live line was lost or changed')
if new.count('\n') - old.count('\n') != n + len(add): sys.exit('REFUSED: line count is wrong')
if fix.patch(new)[1]: sys.exit('REFUSED: a second pass still adds lines')
if len(re.findall(r'rcg_\w+', new)) != len(re.findall(r'rcg_\w+', old)): sys.exit('REFUSED: rcg_ lines changed')
print('live EDB %s -> %s: %d units, %d recruit lines at %d later levels; every live line kept' % (sha(raw)[:8], sha(out)[:8], len(fix.UNITS), n, len(add)))
if '--check' in sys.argv: print('--check: nothing written'); sys.exit(0)
game_closed(); bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'), 'export_descr_buildings.txt'); os.makedirs(os.path.dirname(bk)); shutil.copyfile(LIVE, bk)
json.dump({'backup': bk, 'before': sha(raw), 'after': sha(out)}, open(REC, 'w'), indent=1)
open(LIVE, 'wb').write(out); print('installed: %s; backup %s' % ('hash ok' if sha(R(LIVE)) == sha(out) else 'MISMATCH', bk))
