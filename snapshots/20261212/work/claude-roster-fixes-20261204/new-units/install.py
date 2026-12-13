"""Install the 8 new units (EDU, EDB, text/export_units.txt + unit card/info pictures).

  py -3.13 install.py --dry-run    checks only
  py -3.13 install.py              install
  py -3.13 install.py --rollback   restore the 3 text files from the backup, delete the added pictures

Refuses if the game is running, if a live file no longer matches the hash the stage was built on
(BASE.json), or if any picture already exists in the mod.
"""
import os, sys, json, hashlib, shutil, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DST = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
SRC = os.path.join(HERE, 'stage', 'data')
RECEIPT = os.path.join(HERE, 'INSTALL-RECEIPT.json')
BASE = json.load(open(os.path.join(HERE, 'BASE.json')))

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def P(root, rel):
    return os.path.join(root, *rel.split('/'))

def game_running():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return any(x in out for x in ('medieval2.exe', 'kingdoms.exe', 'm2ex.exe'))

def ui_files():
    r = []
    for root, _, names in os.walk(os.path.join(SRC, 'ui')):
        for n in names:
            r.append(os.path.relpath(os.path.join(root, n), SRC).replace(os.sep, '/'))
    return sorted(r)

def check():
    bad = [f for f, v in BASE.items() if sha(P(DST, f)) != v['live_base']]
    if bad:
        sys.exit('REFUSED: live files changed since the stage was built: %s. Rebuild the stage on live.' % bad)
    bad = [f for f, v in BASE.items() if sha(P(SRC, f)) != v['stage']]
    if bad:
        sys.exit('REFUSED: stage files changed since BASE.json was written: %s' % bad)
    ui = ui_files()
    clash = [f for f in ui if os.path.exists(P(DST, f))]
    if clash:
        sys.exit('REFUSED: %d pictures already exist in the mod, e.g. %s' % (len(clash), clash[:5]))
    return ui

def install(dry):
    ui = check()
    print('OK: live hashes match; %d text files to replace, %d new pictures' % (len(BASE), len(ui)))
    if dry:
        print('dry run: nothing changed'); return
    if game_running():
        sys.exit('REFUSED: the game is running. Close it first.')
    if os.path.exists(RECEIPT):
        sys.exit('REFUSED: %s exists. Roll back or move it first.' % RECEIPT)
    bdir = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    for f in BASE:
        os.makedirs(os.path.dirname(P(bdir, f)), exist_ok=True)
        shutil.copy2(P(DST, f), P(bdir, f))
        assert sha(P(bdir, f)) == BASE[f]['live_base']
    rec = {'installed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': bdir,
           'replaced': {}, 'added': []}
    try:
        for f in BASE:
            shutil.copyfile(P(SRC, f), P(DST, f))
            h = sha(P(DST, f)); assert h == BASE[f]['stage'], f
            rec['replaced'][f] = {'before': BASE[f]['live_base'], 'after': h}
        for f in ui:
            os.makedirs(os.path.dirname(P(DST, f)), exist_ok=True)
            shutil.copyfile(P(SRC, f), P(DST, f))
            h = sha(P(DST, f)); assert h == sha(P(SRC, f)), f
            rec['added'].append({'path': f, 'sha256': h})
    finally:
        json.dump(rec, open(RECEIPT, 'w'), indent=1)
    print('installed: 3 files replaced, %d pictures added, hashes verified. backup %s' % (len(rec['added']), bdir))
    print('rollback: py -3.13 "%s" --rollback' % os.path.abspath(__file__))

def rollback():
    if game_running():
        sys.exit('REFUSED: the game is running. Close it first.')
    rec = json.load(open(RECEIPT))
    for f, v in rec['replaced'].items():
        if sha(P(DST, f)) != v['after']:
            print('WARNING: %s changed after install (another install on top?). Restoring backup anyway would undo that; skipped.' % f)
            continue
        shutil.copyfile(P(rec['backup'], f), P(DST, f))
        assert sha(P(DST, f)) == v['before']
    gone = 0
    for a in rec['added']:
        p = P(DST, a['path'])
        if os.path.exists(p) and sha(p) == a['sha256']:
            os.remove(p); gone += 1
    os.replace(RECEIPT, RECEIPT + '.rolledback-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    print('rollback done: text files restored, %d pictures deleted' % gone)

if __name__ == '__main__':
    a = sys.argv[1:]
    rollback() if '--rollback' in a else install('--dry-run' in a)
