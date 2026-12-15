"""Menu pass 3 (12-08, coordinator relay of Ian "Push next tasks into work"):
  1. custom-campaign picker (PC_choose_faction_M2) stacked slots -> apply_picker.py's 2 x 16 grid;
  2. Codex's staged Religious War menu refresh (work/codex-religious-war-menus-20261207), rebuilt on the
     CURRENT live files because its pinned preimages are stale (picker fix + menu pass 2 since):
       - main_menu / new_game: bronze-edged button plates (new atlas data/menu/dlva_menu_controls.tga),
         "New Game" heading, duplicate Custom Campaign label and empty painted slot removed,
         Back/Start arrows on the same plates;
       - _m2_grand_campaign_panels.tga: darker picker panels;
       - _m2_border_cb.tga (custom battle) = the live Religious War book.
     Codex's own picker change (21-slot stock controller) is SKIPPED: the installed 32-slot fix stays.
  py -3.13 build_pass3.py stage | install | rollback DIR   (refuses while M2EX.exe runs)
"""
import os, sys, json, hashlib, importlib.util, shutil, time
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent
CODEX = HERE.parent / 'codex-religious-war-menus-20261207'
spec = importlib.util.spec_from_file_location('codex_build', CODEX / 'build.py'); cb = importlib.util.module_from_spec(spec); spec.loader.exec_module(cb)
sys.path.insert(0, str(HERE)); import apply_picker as AP
MOD = cb.MOD
STAGE = HERE / 'stage3'
OUT = [cb.LAYOUT, cb.CONTROLS, cb.PICKER, cb.BATTLE_BOOK]
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else None


def build():
    if (MOD / cb.CONTROLS).exists(): sys.exit('dlva_menu_controls.tga already live: pass 3 is in')
    for rel in (cb.PICKER, cb.BATTLE_BOOK):        # textures Codex replaces: must still be what it inspected
        if cb.sha((MOD / rel).read_bytes()) != cb.EXPECTED[rel]:
            sys.exit('%s changed since Codex inspected it; re-inspect' % rel)
    AP.build()                                       # custom picker fix on the live lnt -> AP.STAGE
    lnt = open(os.path.join(AP.STAGE, AP.REL), 'rb').read()
    cb.refresh_picker = lambda page, stock_page: page   # keep the installed picker fix
    atlas, texture, objects = cb.artwork()
    layout = cb.refresh_layout(lnt, texture, objects, None)
    book, _ = cb.tga.read(MOD / cb.BOOK)
    for rel in OUT: (STAGE / rel).parent.mkdir(parents=True, exist_ok=True)
    (STAGE / cb.LAYOUT).write_bytes(layout)
    cb.write_tga(STAGE / cb.CONTROLS, atlas)
    cb.write_tga(STAGE / cb.PICKER, cb.picker())
    cb.tga.write(STAGE / cb.BATTLE_BOOK, book, 24)
    plan = {'replace': {r: h(STAGE / r) for r in OUT}, 'live_before': {r: h(MOD / r) for r in OUT}}
    json.dump(plan, open(STAGE / 'plan.json', 'w'), indent=1)
    return plan


def install():
    if AP.running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = HERE / ('backup-pass3-' + time.strftime('%Y%m%d-%H%M%S'))
    for r, v in plan['live_before'].items():
        if v:
            (b / r).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(MOD / r, b / r)
    b.mkdir(exist_ok=True); json.dump(plan, open(b / 'plan.json', 'w'), indent=1)
    for r in OUT: shutil.copyfile(STAGE / r, MOD / r)
    bad = [r for r, v in plan['replace'].items() if h(MOD / r) != v]
    print('backup:', b); print('verify', 'FAILED %s' % bad if bad else 'OK')
    print('rollback: py -3.13 "%s" rollback "%s"' % (Path(__file__).resolve(), b))


def rollback(b):
    if AP.running(): sys.exit('M2EX.exe is running: close the game first.')
    b = Path(b); plan = json.load(open(b / 'plan.json'))
    for r, v in plan['live_before'].items():
        if v is None:
            if (MOD / r).exists(): os.remove(MOD / r)
        else: shutil.copy2(b / r, MOD / r)
    bad = [r for r, v in plan['live_before'].items() if h(MOD / r) != v]
    print('restored; verify', 'FAILED %s' % bad if bad else 'OK')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': print(json.dumps(build(), indent=1))
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
