"""Optional second batch (389 files, 24 MB). Move DLVA files that are byte-identical to the base game's copy out of the mod (to D:).
  python move_extra.py check     counts what would move; changes nothing
  python move_extra.py move      re-verifies each file is still identical to base, then moves it to the archive
  python move_extra.py restore   moves every archived file back (only where the live path is free)
Refuses while M2EX.exe is running. Manifest of moved files: moved.json (path, sha256)."""
import os, sys, json, hashlib, shutil, subprocess
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
LIVE = G + r'\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
ARCH = r'D:\DLVA-archive\redundant-base-copies-20261207\data'
X = r'D:\DLVA-pack-extract-20261205'
HERE = os.path.dirname(os.path.abspath(__file__)); MAN = os.path.join(HERE, 'moved-extra.json')
LIST = r'C:\Users\ian_c\Documents\DLVA\work\codex-audit-20261207\redundant-assets-extra-389.txt'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def basecopy(rel, where):
    roots = {'base data': G + r'\data'}; roots.update({'data_%d.pack' % n: X + r'\base%d\data' % n for n in range(5)})
    cur = roots[where]
    for part in rel.split('/'):
        m = [x for x in os.listdir(cur) if x.lower() == part.lower()] if os.path.isdir(cur) else []
        if not m: return None
        cur = os.path.join(cur, m[0])
    return cur
def entries():
    for line in open(LIST, encoding='utf-8'):
        if line.startswith('#') or not line.strip(): continue
        rel, size, where = line.rstrip('\n').split('\t'); yield rel, int(size), where
cmd = sys.argv[1:2]
if cmd in (['move'], ['restore']) and b'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True).stdout:
    sys.exit('M2EX is running - close the game first.')
if cmd == ['check']:
    n = b = 0
    for rel, size, where in entries():
        if os.path.exists(os.path.join(LIVE, *rel.split('/'))): n += 1; b += size
    print(n, 'files would move,', round(b / 1e6, 1), 'MB, to', ARCH)
elif cmd == ['move']:
    done = json.load(open(MAN)) if os.path.exists(MAN) else []
    seen = {d['path'] for d in done}; skipped = 0
    for rel, size, where in entries():
        if rel in seen: continue
        lp = os.path.join(LIVE, *rel.split('/'))
        if not os.path.exists(lp): skipped += 1; continue
        bp = basecopy(rel, where); h = sha(lp)
        if not bp or sha(bp) != h: print('kept (no longer identical to base):', rel); skipped += 1; continue
        ap = os.path.join(ARCH, *rel.split('/')); os.makedirs(os.path.dirname(ap), exist_ok=True)
        shutil.move(lp, ap); assert sha(ap) == h
        done.append({'path': rel, 'sha256': h})
        if len(done) % 500 == 0: json.dump(done, open(MAN, 'w'))
    json.dump(done, open(MAN, 'w'), indent=0)
    print('moved', len(done), 'skipped', skipped, '-> archive', ARCH)
    print('undo: python move_extra.py restore')
elif cmd == ['restore']:
    n = 0
    for d in json.load(open(MAN)):
        ap = os.path.join(ARCH, *d['path'].split('/')); lp = os.path.join(LIVE, *d['path'].split('/'))
        if os.path.exists(lp) or not os.path.exists(ap): print('left alone:', d['path']); continue
        os.makedirs(os.path.dirname(lp), exist_ok=True); shutil.move(ap, lp); n += 1
    print('restored', n)
else: print(__doc__)
