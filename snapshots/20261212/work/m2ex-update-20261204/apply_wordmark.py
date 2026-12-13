"""Light campaign bar: carved "Deus lo Vult" -> "DEUS LO VULT: ASCENDANCE" (hud/engrave_light.py),
in ui/{african,middle_eastern,steppe}/interface/stratpage_01.tga of the live mod. Built on the live files.
  python apply_wordmark.py stage | install | rollback DIR"""
import os, sys, shutil, hashlib, json, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'hud'))
import engrave_light
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
FILES = [r'ui\%s\interface\stratpage_01.tga' % c for c in ('african', 'middle_eastern', 'steppe')]
STAGE = os.path.join(HERE, 'stage-wordmark')
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
def running(): return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout
def build():
    plan = {'replace': {}, 'live_before': {}}
    for rel in FILES:
        d = os.path.join(STAGE, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        engrave_light.main(os.path.join(MOD, rel), d)
        plan['replace'][rel] = h(d); plan['live_before'][rel] = h(os.path.join(MOD, rel))
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1); return plan
def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-wordmark-' + time.strftime('%Y%m%d-%H%M%S'))
    for rel in FILES:
        d = os.path.join(b, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(MOD, rel), d)
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    for rel in FILES: shutil.copyfile(os.path.join(STAGE, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['replace'].items() if h(os.path.join(MOD, r)) != v]
    print('backup:', b); print('verify', 'FAILED %s' % bad if bad else 'OK')
    print('rollback: python "%s" rollback "%s"' % (os.path.abspath(__file__), b))
def rollback(b):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(b, 'plan.json')))
    for rel in plan['live_before']: shutil.copy2(os.path.join(b, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['live_before'].items() if h(os.path.join(MOD, r)) != v]
    print('restored; verify', 'FAILED %s' % bad if bad else 'OK')
if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': print(json.dumps(build(), indent=1))
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
