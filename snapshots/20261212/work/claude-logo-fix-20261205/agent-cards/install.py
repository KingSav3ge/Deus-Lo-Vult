"""Install the agent-card stage (spy, assassin, diplomat, admiral, merchant, priest, princess) into the DLVA Steam mod (add-only).

  py -3.13 install.py --dry-run     list what would be copied, change nothing
  py -3.13 install.py               copy OUT/stage/data -> MOD/data (new files only)
  py -3.13 install.py --rollback    delete exactly the files in INSTALL-RECEIPT.json

Only adds files. Refuses to start if any target already exists or the game is running.
"""
import os, sys, json, hashlib, shutil, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180'
SRC = os.path.join(HERE, 'stage', 'data')
DST = os.path.join(MOD, 'data')
RECEIPT = os.path.join(HERE, 'INSTALL-RECEIPT.json')

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def game_running():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return any(x in out for x in ('medieval2.exe', 'kingdoms.exe', 'm2ex.exe'))

def install(dry):
    files = []
    for root, _, names in os.walk(SRC):
        for n in names:
            s = os.path.join(root, n)
            rel = os.path.relpath(s, SRC)
            files.append((rel, s, os.path.join(DST, rel)))
    clash = [rel for rel, _, d in files if os.path.exists(d)]   # Windows paths are case-insensitive
    if clash:
        sys.exit('REFUSED: %d target files already exist in MOD, e.g. %s. Nothing copied.' % (len(clash), clash[:5]))
    print('%d new files -> %s' % (len(files), DST))
    if dry:
        for rel, _, _ in files[:20]:
            print('  ', rel)
        print('dry run: nothing copied')
        return
    if game_running():
        sys.exit('REFUSED: the game is running. Close it first.')
    if os.path.exists(RECEIPT):
        sys.exit('REFUSED: %s exists (already installed?). Roll back or move it first.' % RECEIPT)
    rec = {'installed_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'mod_data': DST, 'files': []}
    try:
        for rel, s, d in files:
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copyfile(s, d)
            h = sha(d)
            if h != sha(s):
                raise RuntimeError('hash mismatch after copy: ' + rel)
            rec['files'].append({'path': rel.replace(os.sep, '/'), 'sha256': h})
    finally:
        json.dump(rec, open(RECEIPT, 'w'), indent=1)
    print('installed %d files, hashes verified; receipt %s' % (len(rec['files']), RECEIPT))
    print('rollback: py -3.13 "%s" --rollback' % os.path.abspath(__file__))

def rollback():
    if game_running():
        sys.exit('REFUSED: the game is running. Close it first.')
    rec = json.load(open(RECEIPT))
    gone = changed = 0
    for f in rec['files']:
        p = os.path.join(DST, f['path'].replace('/', os.sep))
        if not os.path.exists(p):
            continue
        if sha(p) != f['sha256']:
            print('kept (changed since install):', f['path']); changed += 1
            continue
        os.remove(p); gone += 1
    os.replace(RECEIPT, RECEIPT + '.rolledback-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
    print('rollback: deleted %d files, kept %d changed files' % (gone, changed))

if __name__ == '__main__':
    a = sys.argv[1:]
    if '--rollback' in a:
        rollback()
    else:
        install('--dry-run' in a)
