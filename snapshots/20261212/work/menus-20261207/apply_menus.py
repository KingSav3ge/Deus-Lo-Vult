"""Menu theme pass 2: install / rollback for build_menus.py (see its docstring).
  py -3.13 apply_menus.py stage | install | rollback DIR
Refuses while M2EX.exe runs. Rebuilds on the live files every time; refuses to re-bronze a title that
already carries this pass (live hash = a previous install's staged hash).
"""
import os, sys, shutil, hashlib, json, time, subprocess, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_menus as B
import numpy as np
FILES = list(B.JOBS)
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else None


def running():
    return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout


def build():
    for p in glob.glob(os.path.join(HERE, 'backup-menus-*', 'plan.json')):
        old = json.load(open(p))['replace']
        for rel in FILES:
            if h(os.path.join(B.MOD, rel)) == old.get(rel) and rel.endswith('fe_texture1.TGA'):
                sys.exit('live title already carries this pass (%s); roll back first' % p)
    os.makedirs(B.LOOK, exist_ok=True)
    for rel, job in B.JOBS.items():
        arr, bpp = job()
        if arr.shape[2] == 3: arr = np.dstack([arr, np.full(arr.shape[:2], 255, np.uint8)])
        d = os.path.join(B.STAGE, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        B.tga.write(d, arr, bpp=bpp)
    plan = {'replace': {r: h(os.path.join(B.STAGE, r)) for r in FILES},
            'live_before': {r: h(os.path.join(B.MOD, r)) for r in FILES}}
    json.dump(plan, open(os.path.join(B.STAGE, 'plan.json'), 'w'), indent=1)
    return plan


def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-menus-' + time.strftime('%Y%m%d-%H%M%S')); os.makedirs(b)
    for rel in FILES:
        src = os.path.join(B.MOD, rel)
        if os.path.exists(src):
            d = os.path.join(b, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(src, d)
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    for rel in FILES:
        d = os.path.join(B.MOD, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copyfile(os.path.join(B.STAGE, rel), d)
    bad = [r for r, v in plan['replace'].items() if h(os.path.join(B.MOD, r)) != v]
    print('backup:', b); print('verify', 'FAILED %s' % bad if bad else 'OK')
    print('rollback: py -3.13 "%s" rollback "%s"' % (os.path.abspath(__file__), b))


def rollback(b):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(b, 'plan.json')))
    for rel, v in plan['live_before'].items():
        if v is None:
            p = os.path.join(B.MOD, rel)
            if os.path.exists(p): os.remove(p)
        else: shutil.copy2(os.path.join(b, rel), os.path.join(B.MOD, rel))
    bad = [r for r, v in plan['live_before'].items() if h(os.path.join(B.MOD, r)) != v]
    print('restored; verify', 'FAILED %s' % bad if bad else 'OK')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': print(json.dumps(build(), indent=1))
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
