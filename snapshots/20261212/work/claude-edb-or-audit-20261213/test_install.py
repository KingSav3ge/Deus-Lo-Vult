"""Runs install then rollback on a temp COPY of the live EDB; the game folder is only read."""
import sys, os, shutil, tempfile, runpy, hashlib
import patch_or as P
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
real = P.LIVE; t = tempfile.mkdtemp(); c = os.path.join(t, 'edb.txt'); shutil.copyfile(real, c); s = h(c)
P.LIVE = c; P.HERE = t; P.REC = os.path.join(t, 'r.json'); P.game_closed = lambda: None
for a in ([], ['--rollback']):
    sys.argv = ['install.py'] + a
    try: runpy.run_path('install.py', run_name='__main__')
    except SystemExit as e: assert not e.code, e.code
    print('copy now', h(c))
assert h(c) == s == h(real); print('copy restored, live untouched', h(real))
