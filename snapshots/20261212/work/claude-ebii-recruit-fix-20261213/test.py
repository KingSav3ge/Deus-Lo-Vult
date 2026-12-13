"""order test (all 6 orders of or fix, VKU, this fix) in memory, and install + rollback on a temp copy. Live is only read."""
import sys, os, itertools, tempfile, shutil, hashlib
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [W + r'\claude-ebii-recruit-fix-20261213', W + r'\claude-edb-or-audit-20261213', W + r'\claude-vku-units-20261213']
import fix, patch_or, build as V
live = V.live_now(); h = lambda b: hashlib.sha256(b).hexdigest()[:8]
F = {'or': lambda b: patch_or.patch(b.decode('latin-1'))[0].encode('latin-1'), 'vku': lambda b: V.build({**live, 'edb': b})[0]['edb'], 'ebii': lambda b: fix.patch(b.decode('latin-1'))[0].encode('latin-1')}
for o in itertools.permutations(F):
    b = live['edb']
    for k in o: b = F[k](b)
    print(' > '.join(o), h(b))
T = tempfile.mkdtemp(); p = os.path.join(T, 'edb.txt'); open(p, 'wb').write(live['edb'])
s = open(os.path.join(W, 'claude-ebii-recruit-fix-20261213', 'install.py'), encoding='utf-8').read().replace("LIVE = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data', 'export_descr_buildings.txt'); REC = os.path.join(HERE, 'RECEIPT.json')", 'LIVE = %r; REC = %r' % (p, os.path.join(T, 'R.json'))).replace("os.path.join(HERE, 'backup-'", "os.path.join(%r, 'backup-'" % T).replace('def game_closed():', 'def game_closed(): return\ndef _x():')
assert p in s.replace('\\\\', '\\')
for a in ([], ['--rollback']):
    sys.argv = ['install.py'] + a
    try: exec(compile(s, 'i', 'exec'), {'__name__': 'x', '__file__': os.path.join(W, 'claude-ebii-recruit-fix-20261213', 'install.py')})
    except SystemExit as e: print('exit', e.code)
    print(h(open(p, 'rb').read()))
shutil.rmtree(T); os.makedirs('stage', exist_ok=True); open('stage/export_descr_buildings.txt', 'wb').write(F['ebii'](live['edb']))
