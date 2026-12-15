"""Combined batch-1 install: placement slots + families + rosters + logos.
usage: install_combined.py STAGE_ROOT BASE.json [--dry-run]
       install_combined.py --rollback BACKUP_DIR
STAGE_ROOT mirrors the game folder (mods/<mod>/data/..., script/modules/...).
BASE.json: {"game": G, "files": {relpath: {"base": live sha8 or null for new, "staged": sha8}}}
Refuses if the game is running, any live base differs, or any staged hash differs.
Backs up every replaced file, moves map.rwm aside if present, reads back, writes RECEIPT.json.
Cards are a separate step (rosters' install_cards_b1.py)."""
import sys, os, json, hashlib, shutil, subprocess, time

def h(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]

def running():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return [n for n in ('medieval2', 'kingdoms.exe', 'm2ex', 'm2tweop') if n in out]

def rollback(bdir):
    r = json.load(open(os.path.join(bdir, 'RECEIPT.json')))
    G = r['game']
    if running(): sys.exit('game running: %s' % running())
    for rel, info in r['files'].items():
        dst = os.path.join(G, rel)
        if info['base'] is None:
            if os.path.exists(dst): os.remove(dst); print('removed', rel)
        else:
            shutil.copy2(os.path.join(bdir, rel), dst); print('restored', rel)
    for d in r.get('new_dirs', []):
        p = os.path.join(G, d)
        if os.path.isdir(p) and not os.listdir(p): os.rmdir(p); print('rmdir', d)
    if r.get('map_rwm'):
        a, b = r['map_rwm']
        if os.path.exists(b) and not os.path.exists(a): shutil.move(b, a)
    print('rollback done')

def main():
    if sys.argv[1] == '--rollback': return rollback(sys.argv[2])
    stage, base = sys.argv[1], json.load(open(sys.argv[2]))
    dry = '--dry-run' in sys.argv
    G, files = base['game'], base['files']
    if running(): sys.exit('game running: %s' % running())
    bad = []
    for rel, info in files.items():
        s = os.path.join(stage, rel); d = os.path.join(G, rel)
        if h(s) != info['staged']: bad.append('staged %s %s != %s' % (rel, h(s), info['staged']))
        live = h(d) if os.path.exists(d) else None
        if live != info['base']: bad.append('live %s %s != %s' % (rel, live, info['base']))
    if bad: sys.exit('STOP, hashes differ:\n' + '\n'.join(bad))
    print('all %d hashes OK' % len(files))
    if dry: return
    bdir = os.path.join(os.path.dirname(os.path.abspath(sys.argv[2])), 'backup-' + time.strftime('%Y%m%d-%H%M%S'))
    new_dirs = []
    for rel, info in files.items():
        d = os.path.join(G, rel)
        if info['base'] is not None:
            b = os.path.join(bdir, rel); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(d, b)
        else:
            dd = os.path.dirname(rel)
            if not os.path.isdir(os.path.join(G, dd)) and dd not in new_dirs: new_dirs.append(dd)
    os.makedirs(bdir, exist_ok=True)
    for rel in files:
        d = os.path.join(G, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(os.path.join(stage, rel), d)
    mods = [r for r in files if r.startswith('mods/')]; mv = None
    rwm = os.path.join(G, 'mods', mods[0].split('/')[1], 'data', 'world', 'maps', 'base', 'map.rwm') if mods else ''
    if mods and os.path.exists(rwm):
        mv = [rwm, rwm + '.pre-combined1']; shutil.move(*mv)
    errs = [rel for rel, info in files.items() if h(os.path.join(G, rel)) != info['staged']]
    json.dump({'game': G, 'files': files, 'new_dirs': new_dirs, 'map_rwm': mv, 'readback_errors': errs,
               'time': time.strftime('%Y-%m-%d %H:%M:%S')}, open(os.path.join(bdir, 'RECEIPT.json'), 'w'), indent=1)
    print('installed %d files, backup %s, readback errors %s' % (len(files), bdir, errs or 'none'))

main()
