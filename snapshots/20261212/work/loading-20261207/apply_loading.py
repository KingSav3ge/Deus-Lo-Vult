"""Loading screens 1-42 onto the parchment book (compose.py). Ian 12-07 "Begin" (loading-screen retheme).
  py -3.13 apply_loading.py stage | install | rollback DIR
Builds only from the original screens: each live file must match originals.json, so a re-run after
install refuses instead of re-composing an already composed screen. Refuses while M2EX.exe runs.
"""
import os, sys, shutil, hashlib, json, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import compose, numpy as np
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
FILES = [r'loading_screen\loading_screen_%d.tga' % i for i in range(1, 43)]
STAGE = os.path.join(HERE, 'stage'); ORIG = os.path.join(HERE, 'originals.json')
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else None


def running():
    return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout


def build():
    if not os.path.exists(ORIG):
        json.dump({r: h(os.path.join(MOD, r)) for r in FILES}, open(ORIG, 'w'), indent=1)
    orig = json.load(open(ORIG))
    bad = [r for r in FILES if h(os.path.join(MOD, r)) != orig[r]]
    if bad: sys.exit('live screens are not the originals (%d differ, e.g. %s); roll back first' % (len(bad), bad[0]))
    page = compose.book()
    for i, rel in enumerate(FILES, 1):
        a = compose.compose(i, page)
        d = os.path.join(STAGE, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        compose.tga.write(d, np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]), bpp=24)
    plan = {'replace': {r: h(os.path.join(STAGE, r)) for r in FILES}, 'live_before': orig}
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1)
    return plan


def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-loading-' + time.strftime('%Y%m%d-%H%M%S'))
    for rel in FILES:
        d = os.path.join(b, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(MOD, rel), d)
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    for rel in FILES: shutil.copyfile(os.path.join(STAGE, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['replace'].items() if h(os.path.join(MOD, r)) != v]
    print('backup:', b); print('verify', 'FAILED %s' % bad if bad else 'OK')
    print('rollback: py -3.13 "%s" rollback "%s"' % (os.path.abspath(__file__), b))


def rollback(b):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(b, 'plan.json')))
    for rel in plan['live_before']: shutil.copy2(os.path.join(b, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['live_before'].items() if h(os.path.join(MOD, r)) != v]
    print('restored; verify', 'FAILED %s' % bad if bad else 'OK')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': p = build(); print('staged', len(p['replace']))
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
