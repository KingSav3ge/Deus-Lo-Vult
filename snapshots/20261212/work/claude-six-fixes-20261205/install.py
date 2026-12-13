"""Install or roll back the six-fault fix.

  py -3.13 install.py            install (game must be closed; live files must match BASE.json)
  py -3.13 install.py --check    dry run: report what would change, write nothing
  py -3.13 install.py --rollback restore the backup named in INSTALL-RECEIPT.json and verify it
"""
import os, sys, json, shutil, hashlib, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
B = json.load(open(os.path.join(HERE, 'BASE.json')))
D = os.path.join(B['mod'], 'data')
RECEIPT = os.path.join(HERE, 'INSTALL-RECEIPT.json')

def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()

def game_running():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return 'm2ex.exe' in out or 'medieval2.exe' in out

def die(msg): print('REFUSED:', msg); sys.exit(1)

def install(dry):
    if game_running(): die('Medieval II / M2EX is running. Close it first.')
    drift = [r for r, h in B['base'].items() if sha(os.path.join(D, r)) != h]
    if drift: die('live files changed since the stage was built, rebuild with build.py: ' + ', '.join(drift))
    for r, h in B['stage'].items():
        if sha(os.path.join(HERE, 'stage', 'data', r)) != h: die('stage file does not match BASE.json: ' + r)
    if dry:
        for r in B['base']: print('would replace', r, B['base'][r][:8], '->', B['stage'][r][:8])
        print('check OK'); return
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    bak = os.path.join(HERE, 'backup-' + stamp)
    for r in B['base']:
        dst = os.path.join(bak, 'data', r); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(D, r), dst)
        if sha(dst) != B['base'][r]: die('backup copy failed hash check: ' + r)
    for r in B['base']:
        shutil.copyfile(os.path.join(HERE, 'stage', 'data', r), os.path.join(D, r))
    bad = [r for r, h in B['stage'].items() if sha(os.path.join(D, r)) != h]
    json.dump(dict(installed=stamp, backup=bak, files=B['stage'], base=B['base'], verified=not bad),
              open(RECEIPT, 'w'), indent=1)
    if bad: print('WARNING hash mismatch after copy:', bad, '- run --rollback'); sys.exit(2)
    for r in B['stage']: print('installed', r, B['stage'][r][:8])
    print('all', len(B['stage']), 'files verified. Backup:', bak)
    print('Rollback: py -3.13 "' + os.path.join(HERE, 'install.py') + '" --rollback')

def rollback():
    if game_running(): die('Medieval II / M2EX is running. Close it first.')
    R = json.load(open(RECEIPT))
    for r, h in R['files'].items():
        if sha(os.path.join(D, r)) != h:
            print('note:', r, 'changed after the install; restoring the backup anyway')
    for r in R['base']:
        shutil.copyfile(os.path.join(R['backup'], 'data', r), os.path.join(D, r))
    bad = [r for r, h in R['base'].items() if sha(os.path.join(D, r)) != h]
    if bad: print('WARNING rollback hash mismatch:', bad); sys.exit(2)
    print('rolled back', len(R['base']), 'files; all match their pre-install hashes')

if __name__ == '__main__':
    a = sys.argv[1:]
    if '--rollback' in a: rollback()
    else: install('--check' in a)
