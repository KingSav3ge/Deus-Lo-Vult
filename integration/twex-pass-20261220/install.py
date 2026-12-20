"""Deus Lo Vult: Ascendance - TWEX pass of 20 December 2026: install, check and roll back.

    python install.py check   [MOD]      what would change, and whether the installed files are the ones this
                                         pass was built from (the 15 December snapshot)
    python install.py install [MOD]      back up the installed files, then copy the staged ones in
    python install.py rollback BACKUP    put a backup back

MOD is the mod folder (the one with data inside it). Without it, the usual Steam path is tried.
Python 3, standard library only. Nothing is written by 'check'. Close the game first.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.join(HERE, 'stage')
DEFAULT_MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180'


def sha(p):
    if not os.path.isfile(p):
        return None
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def manifest():
    return json.load(open(os.path.join(HERE, 'MANIFEST.json')))


def running():
    if os.name != 'nt':
        return False
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout
    return 'M2EX.exe' in out


def check(mod):
    m = manifest()
    rows = []
    for rel, rec in sorted(m['files'].items()):
        live = sha(os.path.join(mod, rel))
        state = ('already installed' if live == rec['new'] else
                 'as built from' if live == rec['old'] else
                 'missing' if live is None else 'DIFFERENT from the 15 December snapshot')
        rows.append((rel, state))
    return rows


def install(mod, force=False):
    if running():
        sys.exit('M2EX.exe is running: close the game first.')
    rows = check(mod)
    bad = [r for r, s in rows if s.startswith('DIFFERENT')]
    if bad and not force:
        print('These installed files differ from the ones this pass was built from:')
        for r in bad:
            print('  ' + r)
        sys.exit('Nothing was changed. Compare them first, or run again with --force to replace them anyway '
                 '(they are backed up either way).')
    b = os.path.join(HERE, 'backup-' + time.strftime('%Y%m%d-%H%M%S'))
    for rel, _s in rows:
        src = os.path.join(mod, rel)
        if os.path.isfile(src):
            d = os.path.join(b, rel)
            os.makedirs(os.path.dirname(d), exist_ok=True)
            shutil.copy2(src, d)
    json.dump({'mod': mod, 'files': [r for r, _ in rows], 'time': time.strftime('%Y-%m-%d %H:%M:%S')},
              open(os.path.join(b if os.path.isdir(b) else HERE, 'BACKUP.json'), 'w'), indent=1)
    for rel, _s in rows:
        d = os.path.join(mod, rel)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(os.path.join(STAGE, rel), d)
    left = [r for r, s in check(mod) if s != 'already installed']
    print(f'Installed {len(rows) - len(left)} of {len(rows)} files. Backup: {b}')
    if left:
        print('Not in place:', left)


def rollback(b):
    if running():
        sys.exit('M2EX.exe is running: close the game first.')
    info = json.load(open(os.path.join(b, 'BACKUP.json')))
    for rel in info['files']:
        src = os.path.join(b, rel)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(info['mod'], rel))
    print('Put back', len(info['files']), 'files from', b)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] not in ('check', 'install', 'rollback'):
        sys.exit(__doc__)
    if a[0] == 'rollback':
        rollback(a[1])
    else:
        mod = next((x for x in a[1:] if not x.startswith('--')), DEFAULT_MOD)
        if a[0] == 'check':
            for r, s in check(mod):
                print(f'{s:45} {r}')
        else:
            install(mod, force='--force' in a)
