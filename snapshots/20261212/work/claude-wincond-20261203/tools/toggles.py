"""Enable M2EX extended options for DLVA (2026-12-05): mod descr_caps_ex.txt + 'enable_file_toggles true'.
  python toggles.py install | rollback <dir>   (hash-guarded on live caps c7fceb9e-era file, game must be closed)"""
import sys, os, hashlib, shutil, datetime, subprocess
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\descr_caps_ex.txt'
ST = os.path.join(HERE, 'stage-toggles', 'descr_caps_ex.txt')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
EXPECT = open(os.path.join(HERE, 'stage-toggles', 'BASE.txt')).read().strip()
if sys.argv[1] == 'install':
    if 'm2ex' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower(): sys.exit('game is running')
    if sha(LIVE) != EXPECT: sys.exit('live descr_caps_ex.txt changed since staging (%s): re-stage' % sha(LIVE))
    bk = os.path.join(HERE, 'backup-toggles-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk)
    shutil.copy2(LIVE, bk); shutil.copy2(ST, LIVE); print('installed', sha(LIVE), 'backup', bk)
elif sys.argv[1] == 'rollback':
    shutil.copy2(os.path.join(sys.argv[2], 'descr_caps_ex.txt'), LIVE); print('restored', sha(LIVE))
