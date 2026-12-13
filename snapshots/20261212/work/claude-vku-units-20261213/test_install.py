"""install + rollback of the real script on a temp copy of the 4 live files (game-closed check stubbed); also an owners swap. Live is only read."""
import os, sys, shutil, tempfile, json
import build as B; from vku import *
T = tempfile.mkdtemp(prefix='vku_test_'); src = open('install.py', encoding='utf-8').read()
src = src.replace("P = lambda r: os.path.join(D, r)", "P = lambda r: os.path.join(%r, r)" % os.path.join(T, 'data')).replace("os.path.join(HERE, 'RECEIPT.json')", repr(os.path.join(T, 'R.json'))).replace("os.path.join(HERE, 'backup-'", "os.path.join(%r, 'backup-'" % T).replace("def game_closed():", "def game_closed():\n    return\ndef _x():")
for r in B.FILES.values(): os.makedirs(os.path.dirname(os.path.join(T, 'data', r)), exist_ok=True); shutil.copyfile(os.path.join(D, r), os.path.join(T, 'data', r))
h = lambda: {k: sha(open(os.path.join(T, 'data', r), 'rb').read())[:8] for k, r in B.FILES.items()}; n = lambda: sum(len(f) for _, _, f in os.walk(os.path.join(T, 'data')))
h0, n0 = h(), n()
def run(*a):
    sys.argv = ['install.py', *a]
    try: exec(compile(src, 'install.py', 'exec'), {'__name__': 'x', '__file__': 'install.py'})
    except SystemExit as e: print('exit', e.code)
run(); print(h(), n() - 4, 'art files'); run('--rollback'); print('restored', h() == h0, n() == n0)
td = units(); [s.update(owners=['wales', 'cornwall'] if 0 else ['brittany']) for s in td if s['unit'] == 'Helwyr']
o, art, i = B.build(B.live_now(), td); e = BL(o['edu'].decode('latin-1'))['Helwyr']; m = [x for x in parse(o['mdb'].decode('latin-1'))[1] if x['name'] == 'vku_helwyr'][0]
print('owner swap:', F(e, 'ownership'), '|', [r[0] for r in m['tex']], '|', [r for _, r in art if 'VKU_Helwyr.' in r and 'ui/units/' in r], '|', [l.strip() for l in o['edb'].decode('latin-1').split('\n') if '"Helwyr"' in l][0])
shutil.rmtree(T)
