"""Install the campaign-reference fix for dlva_local_names.nut and dlva_family_names.nut (verify pass 12-08, bugs 8 and 9).
  py -3.13 install.py --check      show live vs stage hashes, change nothing
  py -3.13 install.py --install    refuse if the game runs or live changed since staging; back up, copy, verify hashes
  py -3.13 install_scriptfix.py --rollback   restore the newest backup-* folder
Both used ::campaign, which M2EX does not have; they now use ::Campaign.current()."""
import os, sys, shutil, hashlib, subprocess, datetime, glob, json
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
LIVE = os.path.join(GAME, 'script', 'modules')
HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(HERE, 'stage-scriptfix', 'script', 'modules')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
# live hash each stage file was built on; install refuses if live moved
BASE = {'dlva_local_names.nut': 'e26cee4d', 'dlva_family_names.nut': '93298624'}
SRC = {n: os.path.join(STAGE, n) for n in BASE}

def running():
    tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return 'medieval2.exe' in tl or 'm2ex.exe' in tl

mode = sys.argv[1] if len(sys.argv) > 1 else '--check'
if mode == '--check':
    for n in BASE:
        print('%-22s live %s (built on %s) stage %s' % (n, sha(os.path.join(LIVE, n)), BASE[n], sha(SRC[n])))
    sys.exit(0)
if running():
    sys.exit('game is running: close it first')
if mode == '--rollback':
    bs = sorted(glob.glob(os.path.join(HERE, 'backup-scriptfix-*')))
    if not bs:
        sys.exit('no backup')
    for n in BASE:
        shutil.copy2(os.path.join(bs[-1], n), os.path.join(LIVE, n))
        print('restored', n, sha(os.path.join(LIVE, n)))
    sys.exit(0)
if mode != '--install':
    sys.exit(__doc__)
moved = [n for n in BASE if sha(os.path.join(LIVE, n)) not in (BASE[n], sha(SRC[n]))]
if moved:
    sys.exit('live changed since staging, rebuild first (tools/fix_campaign_refs.py on fresh live copies): ' + ', '.join(moved))
b = os.path.join(HERE, 'backup-scriptfix-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
os.makedirs(b)
rec = {}
for n in BASE:
    shutil.copy2(os.path.join(LIVE, n), os.path.join(b, n))
for n in BASE:
    shutil.copy2(SRC[n], os.path.join(LIVE, n))
    ok = sha(os.path.join(LIVE, n)) == sha(SRC[n])
    rec[n] = {'before': BASE[n], 'after': sha(os.path.join(LIVE, n)), 'verified': ok}
    print('%-22s %s -> %s %s' % (n, BASE[n], rec[n]['after'], 'OK' if ok else 'MISMATCH'))
json.dump(rec, open(os.path.join(b, 'RECEIPT.json'), 'w'), indent=1)
print('backup', b, '| rollback: py -3.13 install_scriptfix.py --rollback')
