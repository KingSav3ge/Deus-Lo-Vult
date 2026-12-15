"""HUD date scroll + front-end menu fix for the M2EX 7c1e582c8 update (DLVA live mod).

  python apply_hud.py stage            build stage-hud/ from the live files and print the plan
  python apply_hud.py install          rebuild the stage on the live files, back up, install, verify
  python apply_hud.py rollback DIR     restore the backup DIR (backup-hud-YYYYMMDD-HHMMSS)

What it changes in mods/Deus_Lo_Vult_Ascendance_Beta_1180/data:
  menu/mtw2.lnt         (lpages hand-edited on live since 23:02 12-04 are kept exactly as live)
                        DLV's front-end layout with M2EX's new controls merged in (menu/lntmerge.py):
                        display mode, dynamic lights/fires, HDR, terrain/campaign texture detail,
                        key clear, large battle, MP army mode, the Extended Options page and button.
  menu/mtw2_pieces.txt  removed: DLV's 2007 copy lacks M2EX's piece types; the base M2EX file is used.
  menu/_m2_lobby_panels.tga  removed: the base M2EX panel matches M2EX's lobby columns (DLV's border stays).
  ui/<culture>/interface/stratpage_01  "Deus lo Vult" lettering cleared where the engine writes the
                        season icon and date (hud/clear_bar.py), for the 7 cultures with DLV bar art.
Refuses while M2EX.exe runs. Nothing outside these files is touched.
"""
import os, sys, shutil, hashlib, json, time, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data')
MENU = os.path.join(HERE, 'menu'); HUD = os.path.join(HERE, 'hud')
STAGE = os.path.join(HERE, 'stage-hud')
sys.path[:0] = [MENU, HUD]
import lntmerge, clear_bar

BARS = {  # mod-relative path -> style
    r'ui\eastern_european\interface\stratpage_01.TGA': 'dark',
    r'ui\northern_european\interface\stratpage_01.TGA': 'dark',
    r'ui\southern_european\interface\stratpage_01.TGA': 'dark',
    r'ui\greek\interface\stratpage_01.tga': 'greek',
    r'ui\african\interface\stratpage_01.tga': 'light',
    r'ui\middle_eastern\interface\stratpage_01.tga': 'light',
    r'ui\steppe\interface\stratpage_01.tga': 'light',
}
REMOVE = [r'menu\mtw2_pieces.txt', r'menu\_m2_lobby_panels.tga']
LNT = r'menu\mtw2.lnt'

def h(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]

def running():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout
    return 'M2EX.exe' in out

# lpages Ian rearranged by hand on live (2026-12-04 23:15): kept exactly as live, no M2EX pieces added.
# Detected as pages that differ from the 23:02 live snapshot menu/ours_live.lnt, plus any listed here.
PROTECT_EXTRA = []

def hand_edited_pages():
    snap = lntmerge.parse(lntmerge.read(os.path.join(MENU, 'ours_live.lnt')))[3]
    live = lntmerge.parse(lntmerge.read(os.path.join(MOD, LNT)))[3]
    return sorted(set(n for n in live if n not in snap or live[n][1] != snap[n][1]) | set(PROTECT_EXTRA))

def build():
    if os.path.isdir(STAGE): shutil.rmtree(STAGE)
    os.makedirs(os.path.join(STAGE, 'menu'))
    lntmerge.main(os.path.join(MOD, LNT), os.path.join(MENU, 'base_m2ex_old.lnt'),
                  os.path.join(GAME, 'data', 'menu', 'mtw2.lnt'), os.path.join(STAGE, LNT),
                  os.path.join(STAGE, 'merge-report.txt'), os.path.join(MENU, 'base_vanilla.lnt'),
                  hand_edited_pages())
    for rel, style in BARS.items():
        dst = os.path.join(STAGE, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        clear_bar.main(os.path.join(MOD, rel), style, dst)
    plan = {'replace': {rel: h(os.path.join(STAGE, rel)) for rel in [LNT] + list(BARS)},
            'remove': [r for r in REMOVE if os.path.exists(os.path.join(MOD, r))],
            'live_before': {rel: h(os.path.join(MOD, rel)) for rel in [LNT] + list(BARS) + REMOVE
                            if os.path.exists(os.path.join(MOD, rel))}}
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1)
    return plan

def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build()
    bdir = os.path.join(HERE, 'backup-hud-' + time.strftime('%Y%m%d-%H%M%S'))
    for rel in plan['live_before']:
        d = os.path.join(bdir, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(os.path.join(MOD, rel), d)
    json.dump(plan, open(os.path.join(bdir, 'plan.json'), 'w'), indent=1)
    for rel in plan['replace']: shutil.copyfile(os.path.join(STAGE, rel), os.path.join(MOD, rel))
    for rel in plan['remove']: os.remove(os.path.join(MOD, rel))
    bad = [rel for rel, v in plan['replace'].items() if h(os.path.join(MOD, rel)) != v]
    bad += [rel for rel in plan['remove'] if os.path.exists(os.path.join(MOD, rel))]
    print('backup:', bdir)
    print('installed', len(plan['replace']), 'files, removed', len(plan['remove']), '; verify', 'FAILED ' + str(bad) if bad else 'OK')
    print('rollback: python "%s" rollback "%s"' % (os.path.abspath(__file__), bdir))

def rollback(bdir):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(bdir, 'plan.json')))
    for rel, v in plan['live_before'].items():
        shutil.copy2(os.path.join(bdir, rel), os.path.join(MOD, rel))
    bad = [rel for rel, v in plan['live_before'].items() if h(os.path.join(MOD, rel)) != v]
    print('restored', len(plan['live_before']), 'files; verify', 'FAILED ' + str(bad) if bad else 'OK')

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if cmd == 'stage': print(json.dumps(build(), indent=1))
    elif cmd == 'install': install()
    elif cmd == 'rollback': rollback(sys.argv[2])
    else: sys.exit(__doc__)
