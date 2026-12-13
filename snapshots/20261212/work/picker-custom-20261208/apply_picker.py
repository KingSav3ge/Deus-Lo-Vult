"""Custom-campaign faction picker (lpage PC_choose_faction_M2): same fix as the main picker
(work/picker-fix-20261207, ImpCam_choose_faction, installed 12-07).
Cause: 156 CFP_symbol48 slots; rows 3+ sit on top of the rest of the page, so crests pile up.
Fix: keep CFP_symbol48_1..32 on one 2 x 16 grid (59 px, 62 apart, rows at y 50 and 110, this page's
own top rows); drop slots 33..156 from this page; the faction-select controller pages the rest with the
mouse wheel / arrows, as on the main picker. Nothing else in mtw2.lnt changes (CRLF, latin-1 kept).
Built on the live file each run.
  py -3.13 apply_picker.py stage | install | rollback DIR
"""
import os, re, sys, shutil, hashlib, json, time, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data'
REL = r'menu\mtw2.lnt'; PAGE = 'PC_choose_faction_M2'
COLS, ROWS, X0, DX, Y0, DY, SIZE = 16, 2, 16, 62, 50, 60, 59
KEEP = COLS * ROWS
STAGE = os.path.join(HERE, 'stage')
h = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:8] if os.path.exists(p) else None


def running():
    return 'M2EX.exe' in subprocess.run(['tasklist', '/FI', 'IMAGENAME eq M2EX.exe'], capture_output=True, text=True).stdout


def build():
    raw = open(os.path.join(MOD, REL), 'rb').read(); src = raw.decode('latin1')
    assert '\n' not in src.replace('\r\n', ''), 'expected CRLF-only'
    s = src.replace('\r\n', '\n')
    pages = list(re.finditer(rf'(?ms)^[ \t]*<lpage>{PAGE}[ \t]*\n.*?^[ \t]*</lpage>[ \t]*\n', s))
    assert len(pages) == 1
    page = pages[0].group(0)
    pieces = list(re.finditer(r'(?ms)^([ \t]*)<UI piece>(CFP_symbol48_(\d+))[ \t]*\n.*?^\1</UI piece>[ \t]*\n', page))
    nums = [int(m.group(3)) for m in pieces]
    if len(nums) == KEEP: sys.exit('page already has %d slots: fix is in' % KEEP)
    assert nums == list(range(1, len(nums) + 1)) and len(nums) > KEEP, nums[:5]
    out, last = [], 0
    for m in pieces:
        out.append(page[last:m.start()]); i = int(m.group(3))
        if i <= KEEP:
            r, c = divmod(i - 1, COLS); p = m.group(0)
            for f, v in (('x', X0 + DX * c), ('y', Y0 + DY * r), ('width', SIZE), ('height', SIZE)):
                p, n = re.subn(rf'<{f}>-?\d+</{f}>', f'<{f}>{v}</{f}>', p); assert n == 1, (f, p[:60])
            out.append(p)
        last = m.end()
    out.append(page[last:])
    new = s[:pages[0].start()] + ''.join(out) + s[pages[0].end():]
    d = os.path.join(STAGE, REL); os.makedirs(os.path.dirname(d), exist_ok=True)
    open(d, 'wb').write(new.replace('\n', '\r\n').encode('latin1'))
    plan = {'replace': {REL: h(d)}, 'live_before': {REL: h(os.path.join(MOD, REL))},
            'slots_before': len(nums), 'slots_after': KEEP}
    json.dump(plan, open(os.path.join(STAGE, 'plan.json'), 'w'), indent=1)
    return plan


def install():
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = build(); b = os.path.join(HERE, 'backup-picker-' + time.strftime('%Y%m%d-%H%M%S'))
    os.makedirs(os.path.join(b, 'menu')); shutil.copy2(os.path.join(MOD, REL), os.path.join(b, REL))
    json.dump(plan, open(os.path.join(b, 'plan.json'), 'w'), indent=1)
    shutil.copyfile(os.path.join(STAGE, REL), os.path.join(MOD, REL))
    ok = h(os.path.join(MOD, REL)) == plan['replace'][REL]
    print('backup:', b); print('verify', 'OK' if ok else 'FAILED')
    print('rollback: py -3.13 "%s" rollback "%s"' % (os.path.abspath(__file__), b))


def rollback(b):
    if running(): sys.exit('M2EX.exe is running: close the game first.')
    plan = json.load(open(os.path.join(b, 'plan.json')))
    shutil.copy2(os.path.join(b, REL), os.path.join(MOD, REL))
    print('restored; verify', 'OK' if h(os.path.join(MOD, REL)) == plan['live_before'][REL] else 'FAILED')


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'stage'
    if c == 'stage': print(json.dumps(build(), indent=1))
    elif c == 'install': install()
    elif c == 'rollback': rollback(sys.argv[2])
