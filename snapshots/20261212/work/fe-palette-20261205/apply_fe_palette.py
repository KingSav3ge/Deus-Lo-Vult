"""Religious War front end on a calmer palette (Ian 12-05: orange menus too hard on the eyes; then
a Religious War theme and the T!DEMARCH credit line).

- Backdrops (_m2_border, _m2_border_cb): orange map + fire cloud -> sepia map on dark umber (palette.recolour).
- DLV's mod-shipped panels and button sheets: the same ramp, gentler (gain .95, 35% of own colour kept),
  so bars and boxes stay visible. Alpha channels are kept byte for byte.
- _m2_border.tga (every menu page) is DLVA's own Religious War backdrop on DLV:BB's open-book parchment
  (bbtheme.py: BB's blood splash kept, its right-page plate replaced by a faint Cross-and-Crescent ink device,
  parchment dimmed) with the bronze faith frieze and the T!DEMARCH credit line (faiths.py).
- fe_texture1 (title + icons): alpha restored from DLV 6.0; the 12-04 rebrand had made it fully opaque,
  which drew the title on a solid orange box. Colours untouched.
- menu_english: UI_NEW_GAME_TITLE "Play to Crush" -> "New Game".
The menu TEXT colour (orange) is set by the game, not by these files.

Built on the live files every time. Refuses while M2EX.exe runs, and refuses to recolour a file that
already carries this recolour (its hash is in the last install's plan).
  python apply_fe_palette.py stage | install | rollback DIR
"""
import os, sys, shutil, hashlib, json, time, subprocess, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import tga, palette, fix_title_alpha, faiths, bbtheme

MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
DLV = os.path.join(HERE, '..', '..', 'Sources', 'DLV 6.0', 'DLV 6.0', 'data')
BACKDROPS = [r'menu\_m2_border.tga', r'menu\_m2_border_cb.tga']
PANELS = [r'menu\%s' % n for n in (
    '_m2_battlfield_editor_panels.tga', '_m2_buttons1.tga', '_m2_choose_conditions_panels.tga',
    '_m2_custom_battle_choose_troops_panels.tga', '_M2_Customise_Battle_Choose_Teams_PANELS.tga',
    '_m2_grand_campaign_panels.tga', '_M2_HS_Grand_Campaign_PANELS.tga', '_M2_Provincial_Campaign_PANELS.tga',
    '_M2_Hotseat_Player_PANELS.tga', '_m2_load_game_panels.tga', '_m2_mp_choose_conditions_panels.tga',
    '_m2_mp_custom_battle_choose_teams_panels.tga', '_m2_mp_custom_battle_choose_troops.tga',
    '_m2_mp_custom_battle_choose_troops_panels.tga', '_m2_mp_player_waiting_panels.tga',
    '_m2_options_audio_panels.tga', '_m2_options_camera_panels.tga', '_m2_options_extended_panels.tga',
    '_m2_options_controls_panels.tga', '_m2_options_video_panels.tga', '_M2_Single_Player_PANELS.tga')] + \
    [r'menu\textures\fe_texture2.tga']
TITLE = r'menu\textures\fe_texture1.TGA'
TEXT = r'text\english\menu_english.txt'
FILES = BACKDROPS + PANELS + [TITLE, TEXT]
STAGE = os.path.join(HERE, 'stage')
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8]


def running():
    return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout


def already_done():
    done = set()
    for p in glob.glob(os.path.join(HERE, 'backup-fe-*', 'plan.json')):
        done |= set(json.load(open(p))['replace'].values())
    return done


def recolour_file(src, dst, gain, keep, dress=False):
    px, info = tga.read(src)
    out = px.copy()
    out[..., :3] = palette.recolour(px[..., :3], gain=gain, keep=keep)
    if dress:
        out[..., :3] = faiths.dress(out[..., :3])
    tga.write(dst, out, 32 if info['bpp'] == 32 else 24)


def retitle(src, dst):
    b = open(src, 'rb').read()
    old, new = '{UI_NEW_GAME_TITLE}Play to Crush', '{UI_NEW_GAME_TITLE}New Game'
    if b[:2] == b'\xff\xfe':
        enc, head, body = 'utf-16-le', b[:2], b[2:]
    else:
        enc, head, body = 'utf-8', b'', b
    t = body.decode(enc)
    assert t.count(old) == 1, 'UI_NEW_GAME_TITLE not as expected'
    open(dst, 'wb').write(head + t.replace(old, new).encode(enc))   # only that line changes; endings kept


def build():
    done = already_done()
    plan = {'replace': {}, 'live_before': {}}
    for rel in FILES:
        src = os.path.join(MOD, rel)
        if h(src) in done:
            sys.exit('%s already carries this recolour: roll back first or leave it.' % rel)
        d = os.path.join(STAGE, rel); os.makedirs(os.path.dirname(d), exist_ok=True)
        if rel.endswith('_m2_border.tga'):
            px = bbtheme.build()                       # DLV:BB parchment book, rethemed (bbtheme.py)
            tga.write(d, np.dstack([px, np.full(px.shape[:2], 255, np.uint8)]), 24)
        elif rel in BACKDROPS:
            recolour_file(src, d, palette.GAIN, palette.KEEP)
        elif rel in PANELS:
            recolour_file(src, d, 0.95, 0.35)
        elif rel == TITLE:
            out, _ = fix_title_alpha.fixed(src, os.path.join(DLV, 'menu', 'textures', 'fe_texture1.TGA'))
            tga.write(d, out)
        elif rel == TEXT:
            retitle(src, d)
        plan['replace'][rel] = h(d); plan['live_before'][rel] = h(src)
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1)
    return plan


def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-fe-' + time.strftime('%Y%m%d-%H%M%S'))
    for rel in FILES:
        d = os.path.join(b, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(os.path.join(MOD, rel), d)
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    for rel in FILES: shutil.copyfile(os.path.join(STAGE, rel), os.path.join(MOD, rel))
    bad = [r for r, v in plan['replace'].items() if h(os.path.join(MOD, r)) != v]
    print('installed %d files; backup: %s' % (len(FILES), b)); print('verify', 'FAILED %s' % bad if bad else 'OK')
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
