"""Early-recruitment fix: faction-gated recruit_pool lines for the 1180 start (EDB only; adds lines, removes or changes none).
Re-derives on the LIVE EDB, EDU, descr_strat and descr_regions every run (build.run), so it is safe after other threads' installs.
  py -3.13 -B install.py --check     rebuild on live and verify, writes nothing
  py -3.13 -B install.py             install (game closed, system.log ends with a clean shutdown)
  py -3.13 -B install.py --rollback  restore the backup taken by the last install"""
import os, sys, json, shutil, hashlib, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build, sim
G = str(sim.GAME); EDB = str(sim.MOD / 'export_descr_buildings.txt'); REC = os.path.join(HERE, 'RECEIPT.json')
BASE = '96f7785c'   # live EDB the stage was built on
sha = lambda b: hashlib.sha256(b).hexdigest()

def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = open(os.path.join(G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1').strip().splitlines()[-1]
    if 'sprites_close()' not in tail: sys.exit('REFUSED: system.log does not end with a clean shutdown')

if '--rollback' in sys.argv:
    game_closed(); r = json.load(open(REC))
    shutil.copyfile(r['backup'], EDB)
    ok = sha(open(EDB, 'rb').read()) == r['before']
    print('rolled back EDB to %s; hash %s' % (r['before'][:8], 'matches' if ok else 'MISMATCH')); sys.exit(0 if ok else 1)

raw = open(EDB, 'rb').read(); h = sha(raw)
if not h.startswith(BASE): print('note: live EDB %s differs from %s (stage base); rebuilding on live' % (h[:8], BASE))
new, rows, nums = build.run(raw.decode('latin-1')); out = new.encode('latin-1')
# verify: every live line kept in order, only tagged comment + recruit_pool pairs added
a, b = raw.decode('latin-1').split('\n'), new.split('\n'); i = 0; added = []
for line in b:
    if i < len(a) and line == a[i]: i += 1
    else: added.append(line)
if i != len(a): sys.exit('REFUSED: a live line was changed or lost')
tags = [x for x in added if x.strip().startswith(build.TAG)]; pools = [x for x in added if x.strip().startswith('recruit_pool')]
if len(tags) != len(pools) or len(tags) + len(pools) != len(added) or len(pools) != len(rows): sys.exit('REFUSED: unexpected added lines')
if any('factions {' not in p for p in pools): sys.exit('REFUSED: an added pool is not faction-gated')
if raw.count(b'rcg_') != out.count(b'rcg_'): sys.exit('REFUSED: rcg_ line count changed')
und = lambda k: sum(n[k] < build.TARGET for n in nums)
print('verified: %d pool lines added (step 1: %d, step 2: %d), all live lines kept, rcg_ lines %d unchanged' % (len(pools), sum(r['step'] == 1 for r in rows), sum(r['step'] == 2 for r in rows), raw.count(b'rcg_')))
print('early-core share by turn 6: mean %.2f -> %.2f; factions under 70%%: %d -> %d' % (sum(n['before'] for n in nums) / len(nums), sum(n['after'] for n in nums) / len(nums), und('before'), und('after')))
staged = os.path.join(HERE, 'stage', 'export_descr_buildings.txt')
if os.path.exists(staged): print('matches stage/:', sha(open(staged, 'rb').read()) == sha(out))
if '--check' in sys.argv: print('--check: nothing written'); sys.exit(0)
game_closed()
bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'), 'export_descr_buildings.txt')
os.makedirs(os.path.dirname(bk)); shutil.copyfile(EDB, bk)
open(EDB, 'wb').write(out)
after = sha(open(EDB, 'rb').read())
json.dump({'time': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': bk, 'before': h, 'after': after, 'lines': len(pools)}, open(REC, 'w'), indent=1)
print('installed: EDB %s -> %s (%s); backup %s' % (h[:8], after[:8], 'hash ok' if after == sha(out) else 'MISMATCH', bk))
print('rollback: py -3.13 -B "%s" --rollback' % os.path.abspath(__file__))
