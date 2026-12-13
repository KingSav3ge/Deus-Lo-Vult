#!/usr/bin/env python3
"""Install set v2 (12-09): dlva_ai_armies.nut v2 (still dry run) + dlva_ai_reigns.nut v7.6 (agent-bias fix only).

    py -3.13 -I -B install_v2.py --check               what would happen; writes nothing
    py -3.13 -I -B install_v2.py --install             needs the game closed and Ian's typed approval in the thread
    py -3.13 -I -B install_v2.py --rollback <run dir>  put both files back as they were (hash-checked)

The reigns nut is a code-only patch of the live v7.5 (25b91a7c): steer_production's agent loop and the load line.
It is not a rebuild, so the reigns DATA stays exactly as live (a full install_v74 rebuild would also pick up the
provincial-office ancillaries now in the live EDA).
Refusals: the game is running; system.log.txt does not end with a clean shutdown; a live file is not the one this was
staged against; a staged file does not match its expected hash; the live EDU lacks a unit the armies build relied on.
"""
import argparse, datetime, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
EDU = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/export_descr_unit.txt'
LOG = GAME / 'system.log.txt'
FILES = {   # name: (live target, staged file, live hash staged against)
    'armies': (GAME / 'script/modules/dlva_ai_armies.nut', HERE / 'stage-v2/dlva_ai_armies.nut',
               '339925e3adf8b67bdf9f9983b4307baaf399cda80ed9be456f57fa41047d195d'),
    'reigns': (GAME / 'script/modules/dlva_ai_reigns.nut', HERE / 'stage-v2/reigns/dlva_ai_reigns.nut',
               '25b91a7cf5980dea79020859fa447635689ff076b0ffce9704653168e822b3e2'),
}
REIGNS_NEW = '3ef8d9657113a9e26cc1892b7411d896fb62c540160feb51c16354204baad14c'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def game_running():
    out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.lower()
    return [n for n in ('medieval2', 'kingdoms', 'm2ex') if n in out]


def clean_shutdown():
    tail = LOG.read_bytes()[-4000:].decode('latin-1')
    return 'sprites_close' in tail


def checks():
    rec = json.loads((HERE / 'stage-v2/RECEIPT.json').read_text(encoding='utf-8'))
    expect = {'armies': rec['output'], 'reigns': REIGNS_NEW}
    problems, state = [], {}
    for k, (live, staged, before) in FILES.items():
        lh = sha(live) if live.exists() else None
        sh = sha(staged)
        state[k] = {'live': lh[:8] if lh else None, 'staged': sh[:8], 'already': lh == sh}
        if sh != expect[k]:
            problems.append('%s: staged file %s does not match its expected %s' % (k, sh[:8], expect[k][:8]))
        if lh != sh and (lh is None or not lh.startswith(before)):
            problems.append('%s: live %s is not the file this was staged against (%s); rebuild the stage on the live file'
                            % (k, lh[:8] if lh else 'missing', before[:8]))
    live_types = {l.split(None, 1)[1].strip() for l in EDU.read_bytes().decode('latin-1').splitlines() if re.match(r'type\s', l)}
    missing = [u for u in rec['units_required'] if u not in live_types]
    if missing:
        problems.append('live EDU lacks %d units the armies build relied on: %s' % (len(missing), ', '.join(missing[:6])))
    return expect, state, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--check', action='store_true')
    g.add_argument('--install', action='store_true')
    g.add_argument('--rollback', type=Path)
    a = ap.parse_args()
    if a.rollback:
        if game_running():
            raise SystemExit('the game is running; close it first')
        r = json.loads((a.rollback / 'RECEIPT.json').read_text(encoding='utf-8'))
        for k, h in r['replaced'].items():
            live = FILES[k][0]
            shutil.copyfile(a.rollback / (k + '.nut.bak'), live)
            if sha(live) != h:
                raise SystemExit('restore of %s does not verify' % live)
            print('%s restored (%s)' % (k, h[:8]))
        return
    expect, state, problems = checks()
    running = game_running()
    print(json.dumps({'files': state, 'game_running': running, 'clean_shutdown_in_log': clean_shutdown(),
                      'problems': problems}, indent=1))
    if a.check:
        return
    if running or not clean_shutdown():
        raise SystemExit('the game is running or system.log.txt has no clean shutdown; close the game first')
    if problems:
        raise SystemExit('refused: ' + ' | '.join(problems))
    run = HERE / 'install' / ('run-v2-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    run.mkdir(parents=True)
    receipt = {'replaced': {}, 'installed': {}}
    for k, (live, staged, before) in FILES.items():
        shutil.copy2(live, run / (k + '.nut.bak'))
        receipt['replaced'][k] = sha(live)
    (run / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    try:
        for k, (live, staged, before) in FILES.items():
            tmp = live.with_name(live.name + '.tmp')
            shutil.copyfile(staged, tmp)
            tmp.replace(live)
            if sha(live) != expect[k]:
                raise RuntimeError('%s does not verify after copy' % live)
            receipt['installed'][k] = expect[k]
    except Exception as e:
        for k, h in receipt['replaced'].items():
            shutil.copyfile(run / (k + '.nut.bak'), FILES[k][0])
        raise SystemExit('install failed (%s); both files restored' % e)
    receipt['utc'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    (run / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print('installed armies %s, reigns %s; rollback: py -3.13 -I -B "%s" --rollback "%s"'
          % (expect['armies'][:8], expect['reigns'][:8], Path(__file__), run))


if __name__ == '__main__':
    main()
