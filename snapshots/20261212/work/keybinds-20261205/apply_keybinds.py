"""DLVA modern keyset (Ian 12-05: "Modernize the entire control scheme").

Adds keyset 'dlva' (dlva_keyset.txt) as the FIRST keyset of the mod's own data/text/descr_shortcuts.txt,
built from the game's current data/text/descr_shortcuts.txt (M2EX 7c1e582c8, which has end_turn).
The saved choice is a keyset index (medieval2.preference.cfg keyset = 0), so index 0 = the DLVA set for
anyone on the default; the old 'Total War' and 'FPS' sets stay selectable in Options > Controls.
Also adds its menu name to the mod's text/english/shortcut.txt (string tables layer base -> mod key by key).
  python apply_keybinds.py stage | install | rollback DIR
"""
import os, sys, shutil, hashlib, json, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
BASE = os.path.join(GAME, 'data', 'text', 'descr_shortcuts.txt')
FILES = [r'text\descr_shortcuts.txt', r'text\english\shortcut.txt']
STAGE = os.path.join(HERE, 'stage')
NAME = '{dlva}Modern Style Setup (DLVA)'
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else None


def running():
    return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout


def build():
    base = open(BASE, 'rb').read().decode('latin1')
    nl = '\r\n' if '\r\n' in base else '\n'                    # keep the base file's line endings
    block = open(os.path.join(HERE, 'dlva_keyset.txt'), 'rb').read().decode('latin1').replace('\r\n', '\n').replace('\n', nl)
    assert 'keyset dlva' not in base
    i = base.find(nl + 'keyset default') + len(nl)
    assert i > len(nl)
    out = base[:i] + block + nl + base[i:]                      # dlva becomes keyset index 0
    d = os.path.join(STAGE, FILES[0]); os.makedirs(os.path.dirname(d), exist_ok=True)
    open(d, 'wb').write(out.encode('latin1'))
    live_st = os.path.join(MOD, FILES[1])
    if os.path.exists(live_st):
        t = open(live_st, 'rb').read().decode('utf-8')
        if '{dlva}' not in t:
            t = t.rstrip('\r\n') + '\r\n' + NAME + '\r\n'
    else:
        t = '\u00ac M2TW strings\r\n' + NAME + '\r\n'
    d = os.path.join(STAGE, FILES[1]); os.makedirs(os.path.dirname(d), exist_ok=True)
    open(d, 'wb').write(t.encode('utf-8'))
    plan = {'replace': {r: h(os.path.join(STAGE, r)) for r in FILES},
            'live_before': {r: h(os.path.join(MOD, r)) for r in FILES}}
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1)
    return plan


def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-keys-' + time.strftime('%Y%m%d-%H%M%S'))
    os.makedirs(b)
    for rel in FILES:
        src = os.path.join(MOD, rel)
        if os.path.exists(src):
            d = os.path.join(b, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(src, d)
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    for rel in FILES: shutil.copyfile(os.path.join(STAGE, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['replace'].items() if h(os.path.join(MOD, r)) != v]
    print('backup:', b); print('verify', 'FAILED %s' % bad if bad else 'OK')
    print('rollback: python "%s" rollback "%s"' % (os.path.abspath(__file__), b))


def rollback(b):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(b, 'plan.json')))
    for rel, v in plan['live_before'].items():
        if v is None: os.remove(os.path.join(MOD, rel))      # did not exist before
        else: shutil.copy2(os.path.join(b, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['live_before'].items() if h(os.path.join(MOD, r)) != v]
    print('restored; verify', 'FAILED %s' % bad if bad else 'OK')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': print(json.dumps(build(), indent=1))
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
