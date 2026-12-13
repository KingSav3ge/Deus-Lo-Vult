"""new9 community FE buttons (72 files). Install this folder's stage/data into the DLVA Steam mod.
  py -3.13 install.py --dry-run | (install) | --rollback
Files listed in BASE.json replace live files: their live hash must still match BASE.json, and they are backed up first.
Every other staged file must be new (refuses if it exists). Refuses while the game runs. Receipt: INSTALL-RECEIPT.json."""
import os, sys, json, hashlib, shutil, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
DST = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
SRC = os.path.join(HERE, 'stage', 'data'); RECEIPT = os.path.join(HERE, 'INSTALL-RECEIPT.json')
BASE = json.load(open(os.path.join(HERE, 'BASE.json'))) if os.path.exists(os.path.join(HERE, 'BASE.json')) else {}
BASE = {k.lower(): v for k, v in BASE.items()}
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
P = lambda root, rel: os.path.join(root, *rel.split('/'))
def running():
    o = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(x in o for x in ('medieval2', 'kingdoms.exe', 'm2ex')): return True
    tail = open(os.path.join(DST, '..', '..', '..', 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1')
    return 'sprites_close()' not in tail.strip().splitlines()[-1]   # not a clean shutdown: treat as running
def plan():
    files = []
    for root, _, names in os.walk(SRC):
        for n in names:
            files.append(os.path.relpath(os.path.join(root, n), SRC).replace(os.sep, '/'))
    rep, new, bad = [], [], []
    for f in sorted(files):
        live = P(DST, f)
        if f.lower() in BASE:
            if not os.path.exists(live) or sha(live) != BASE[f.lower()]: bad.append(f + ' (live changed since stage)')
            else: rep.append(f)
        elif os.path.exists(live): bad.append(f + ' (exists, not in BASE)')
        else: new.append(f)
    return rep, new, bad
def install(dry):
    rep, new, bad = plan()
    if bad: sys.exit('REFUSED: %d problems, e.g. %s. Rebuild the stage on live.' % (len(bad), bad[:5]))
    print('%d files replace live (backed up), %d new files' % (len(rep), len(new)))
    if dry: print('dry run: nothing changed'); return
    if running(): sys.exit('REFUSED: the game is running or system.log does not end with a clean shutdown.')
    if os.path.exists(RECEIPT): sys.exit('REFUSED: receipt exists; roll back or move it first.')
    bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    rec = {'installed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': bk, 'replaced': [], 'added': []}
    try:
        for f in rep:
            os.makedirs(os.path.dirname(P(bk, f)), exist_ok=True); shutil.copy2(P(DST, f), P(bk, f))
            shutil.copyfile(P(SRC, f), P(DST, f)); h = sha(P(DST, f)); assert h == sha(P(SRC, f)), f
            rec['replaced'].append({'path': f, 'before': BASE[f.lower()], 'after': h})
        for f in new:
            os.makedirs(os.path.dirname(P(DST, f)), exist_ok=True)
            shutil.copyfile(P(SRC, f), P(DST, f)); h = sha(P(DST, f)); assert h == sha(P(SRC, f)), f
            rec['added'].append({'path': f, 'sha256': h})
    finally:
        json.dump(rec, open(RECEIPT, 'w'), indent=1)
    print('installed: %d replaced, %d added, hashes verified. Rollback: py -3.13 "%s" --rollback' % (len(rec['replaced']), len(rec['added']), __file__))
def rollback():
    if running(): sys.exit('REFUSED: the game is running or system.log does not end with a clean shutdown.')
    rec = json.load(open(RECEIPT)); kept = 0
    for r in rec['replaced']:
        if sha(P(DST, r['path'])) != r['after']: print('kept (changed after install):', r['path']); kept += 1; continue
        shutil.copyfile(P(rec['backup'], r['path']), P(DST, r['path']))
    gone = 0
    for a in rec['added']:
        p = P(DST, a['path'])
        if os.path.exists(p) and sha(p) == a['sha256']: os.remove(p); gone += 1
    os.replace(RECEIPT, RECEIPT + '.rolledback-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    print('rollback: %d restored, %d deleted, %d kept' % (len(rec['replaced']) - kept, gone, kept))
if __name__ == '__main__':
    a = sys.argv[1:]
    rollback() if '--rollback' in a else install('--dry-run' in a)
