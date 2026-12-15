"""Install the roster-parity EDB recruit additions (units the factions already own).
  py -3.13 install.py   |   py -3.13 install.py --rollback
Re-applies build_stage.transform() to the LIVE EDB. Refuses unless the game is closed (no process, system.log ends with a
clean shutdown) and the live EDB is one of the bases in BASES.json (d190dd07, or the builds-audit EDB if that installs
first); the result must hash to the expected value for that base. Backs up the live EDB; --rollback restores it."""
import os, sys, json, shutil, hashlib, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_stage as B
G = B.G; LIVE = os.path.join(B.D, 'export_descr_buildings.txt'); REC = os.path.join(HERE, 'INSTALL-RECEIPT.json')
sha = lambda b: hashlib.sha256(b).hexdigest()

def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = open(os.path.join(G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1')
    if 'sprites_close()' not in tail.strip().splitlines()[-1]: sys.exit('REFUSED: system.log does not end with a clean shutdown')

if __name__ == '__main__':
    game_closed()
    if '--rollback' in sys.argv:
        r = json.load(open(REC)); shutil.copyfile(r['backup'], LIVE)
        ok = sha(open(LIVE, 'rb').read()) == r['before']; print('rolled back:', 'hash OK' if ok else 'HASH MISMATCH'); sys.exit(0 if ok else 1)
    raw = open(LIVE, 'rb').read(); h = sha(raw); bases = json.load(open(os.path.join(HERE, 'BASES.json')))
    if h not in bases: sys.exit('REFUSED: live EDB %s is not a known base (%s); rerun build_stage.py + rebuild BASES.json' % (h[:8], [k[:8] for k in bases]))
    plan = json.load(open(os.path.join(HERE, 'PLAN.json')))
    new, log = B.transform(raw.decode('latin-1'), plan['adds'], B.load_ctx()); nb = new.encode('latin-1')
    if sha(nb) != bases[h]['expect']: sys.exit('REFUSED: transform result differs from the staged expectation')
    bk = os.path.join(HERE, 'backup-%s-export_descr_buildings.txt' % datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    shutil.copyfile(LIVE, bk); open(LIVE, 'wb').write(nb)
    ok = sha(open(LIVE, 'rb').read()) == bases[h]['expect']
    json.dump({'time': datetime.datetime.utcnow().isoformat() + 'Z', 'backup': bk, 'before': h, 'after': bases[h]['expect'],
               'base': bases[h]['from']}, open(REC, 'w'), indent=1)
    print('installed on %s; %s; backup %s' % (bases[h]['from'], 'hash OK' if ok else 'HASH MISMATCH', bk))
    print('rollback: py -3.13 "%s" --rollback' % os.path.abspath(__file__))
