"""Refresh after map merges: victory file + victories module, both hash-guarded.
usage: install_refresh.py WIN_STAGE_DATA WIN_BASE.json MODULE_STAGE_NUT EXPECTED_LIVE_MODULE_SHA8
       install_refresh.py --rollback BACKUP_DIR"""
import sys, os, shutil, hashlib, json, subprocess, datetime
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
NUT = os.path.join(GAME, 'script', 'modules', 'dlva_victories.nut')
WIN = '/world/maps/campaign/imperial_campaign/descr_win_conditions.txt'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
if any(n in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower() for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('game is running')
if sys.argv[1] == '--rollback':
    bk = sys.argv[2]
    shutil.copy2(os.path.join(bk, 'descr_win_conditions.txt'), MOD + WIN); shutil.copy2(os.path.join(bk, 'dlva_victories.nut'), NUT)
    print('restored', sha(MOD + WIN)[:8], sha(NUT)[:8]); sys.exit(0)
st, bj, mod_nut, want = sys.argv[1:5]
base = json.load(open(bj))['base'][WIN]
if sha(MOD + WIN) != base: sys.exit('live win file changed: %s, rebuild' % sha(MOD + WIN)[:8])
if sha(NUT)[:8] != want: sys.exit('live module changed: %s' % sha(NUT)[:8])
bk = os.path.join(HERE, 'backup-refresh-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk)
shutil.copy2(MOD + WIN, bk); shutil.copy2(NUT, bk)
shutil.copy2(st + WIN, MOD + WIN); shutil.copy2(mod_nut, NUT)
print('win %s -> %s, module %s -> %s; rollback: python tools/install_refresh.py --rollback %s' % (base[:8], sha(MOD + WIN)[:8], want, sha(NUT)[:8], bk))
