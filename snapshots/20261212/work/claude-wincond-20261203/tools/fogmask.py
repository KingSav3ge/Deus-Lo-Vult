"""Fog-of-war start mask fix (2026-12-05). Live data/world/maps/base/map_fog.tga is solid WHITE (made 11-13 at heights size);
DLV BB 4.36's is solid BLACK and its fog works. Hypothesis: white = explored at start, so the whole map shows as explored.
  python fogmask.py stage            -> stage-fog/map_fog.tga (same size/mode, all black)
  python fogmask.py install          -> hash-guarded, backup in backup-fog-<ts>, game must be closed
  python fogmask.py rollback <dir>"""
import sys, os, hashlib, shutil, datetime, subprocess
from PIL import Image
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data\world\maps\base\map_fog.tga'
ST = os.path.join(HERE, 'stage-fog', 'map_fog.tga'); WHITE = '35389820'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]
cmd = sys.argv[1]
if cmd == 'stage':
    im = Image.open(LIVE); print('live', im.size, im.mode, sha(LIVE))
    Image.new(im.mode, im.size, (0, 0, 0, 255) if im.mode == 'RGBA' else (0, 0, 0)).save(ST)
    print('staged', ST, sha(ST))
elif cmd == 'install':
    if 'm2ex' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower(): sys.exit('game is running')
    if sha(LIVE) != WHITE: sys.exit('live map_fog.tga changed since staging: re-stage')
    bk = os.path.join(HERE, 'backup-fog-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk)
    shutil.copy2(LIVE, bk); shutil.copy2(ST, LIVE); print('installed', sha(LIVE), 'backup', bk)
elif cmd == 'rollback':
    shutil.copy2(os.path.join(sys.argv[2], 'map_fog.tga'), LIVE); print('restored', sha(LIVE))
