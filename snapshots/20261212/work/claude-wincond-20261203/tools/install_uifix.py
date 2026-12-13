"""UI + fog fix for the M2EX 2026-12-04 build (thread Mod Features and Victory Conditions, 2026-12-05).
  - script/modules/dlva_00_ui_compat.nut + script/ui/dlva_ui_compat.nut: the old ::UI screens draw again (as ::dlvaUI)
  - dlva_tech / dlva_victories / dlva_breakaways: rebuilt so they compile (base -> baseP, rand, delete, array.find)
  - dlva_faiths: patched in place to draw through ::dlvaUI (owner: Cultures and Religions)
  - mod data/descr_font_db_ex.txt: HD font list incl. the Labels Redone faces; the 3 refused lines leave descr_font_db.txt
  - mod data/descr_caps_ex.txt: fog_of_war_shroud cloudy -> black
usage: install_uifix.py --dry | install_uifix.py | install_uifix.py --rollback DIR   (game closed)"""
import sys, os, re, shutil, hashlib, json, subprocess, datetime
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
MODS = os.path.join(GAME, r'script\modules'); UI = os.path.join(GAME, r'script\ui')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ST = os.path.join(HERE, 'stage-uifix'); UC = os.path.join(HERE, 'uicompat')
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def running(): return any(n in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower() for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
if len(sys.argv) > 2 and sys.argv[1] == '--rollback':
    if running(): sys.exit('game is running: close it first')
    bk = sys.argv[2]; man = json.load(open(os.path.join(bk, 'FILES.json')))
    for p, (before, after) in man.items():
        if sha(p) != after: sys.exit('%s changed since this install: restore by hand' % p)
    for p, (before, after) in man.items():
        if before is None: os.remove(p); print('removed', p)
        else: shutil.copy2(os.path.join(bk, before[:16] + '_' + os.path.basename(p)), p); print('restored', p)
    sys.exit(0)
dry = '--dry' in sys.argv
plan = {}   # path -> new bytes
def new(path, src): plan[path] = open(src, 'rb').read()
def module(name, expect):
    p = os.path.join(MODS, name); h = (sha(p) or '')[:8]
    if h not in expect: sys.exit('%s is %s on live, built against %s: rebuild the stage' % (name, h, '/'.join(expect)))
    plan[p] = open(os.path.join(ST, name.split('_')[1].split('.')[0], 'game-script', 'modules', name), 'rb').read()
new(os.path.join(MODS, 'dlva_00_ui_compat.nut'), os.path.join(UC, 'dlva_00_ui_compat.nut'))
new(os.path.join(UI, 'dlva_ui_compat.nut'), os.path.join(UC, 'dlva_ui_compat.nut'))
module('dlva_tech.nut', ['12c534bd']); module('dlva_victories.nut', ['0b897068']); module('dlva_breakaways.nut', ['76a4098f'])
# faiths: in-place patch
fp = os.path.join(MODS, 'dlva_faiths.nut'); fs = open(fp, 'rb').read().decode('utf-8')
fs2 = fs.replace('::UI.', '::dlvaUI.').replace('::EX.fonts', '::dlvaUI.fonts')
if fs2 != fs: plan[fp] = fs2.encode('utf-8')
# fonts
new(os.path.join(D, 'descr_font_db_ex.txt'), os.path.join(UC, 'descr_font_db_ex.txt'))
fdb = os.path.join(D, 'descr_font_db.txt'); t = open(fdb, 'rb').read().decode('latin-1')
t2 = re.sub(r'(?m)^font\s+(aniron|ringbearer|DongleBold\w*)\s.*\r?\n?', '', t)
t2 = t2.replace(';; Labels Redone v2.9 (DLVA build): campaign map labels', ';; Labels Redone v2.9 (DLVA build): its fonts are in descr_font_db_ex.txt (the HD interface)')
if t2 != t: plan[fdb] = t2.encode('latin-1')
for f in ('times.ttf', 'verdana.ttf', 'kingthings_petrock.ttf'):   # HD faces: the mod's data/fonts shadows the game's
    dst = os.path.join(D, 'fonts', f)
    if not os.path.exists(dst): plan[dst] = open(os.path.join(GAME, 'data', 'fonts', f), 'rb').read()
# fog
cx = os.path.join(D, 'descr_caps_ex.txt'); c = open(cx, 'rb').read().decode('utf-8')
c2 = re.sub(r'(?m)^(fog_of_war_shroud\s+)\w+', r'\g<1>black', c)
if c2 != c: plan[cx] = c2.encode('utf-8')
for p, b in plan.items(): print('%-8s %s -> %s  %s' % ('new' if sha(p) is None else 'replace', (sha(p) or '-')[:8], hashlib.sha256(b).hexdigest()[:8], p))
if dry: sys.exit(0)
if running(): sys.exit('game is running: close it first')
bk = os.path.join(HERE, 'backup-uifix-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk)
man = {}
for p, b in plan.items():
    before = sha(p)
    if before: shutil.copy2(p, os.path.join(bk, before[:16] + '_' + os.path.basename(p)))
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(b); man[p] = (before, sha(p))
json.dump(man, open(os.path.join(bk, 'FILES.json'), 'w'), indent=1)
print('installed %d files; rollback (game closed): python tools/install_uifix.py --rollback %s' % (len(man), bk))
