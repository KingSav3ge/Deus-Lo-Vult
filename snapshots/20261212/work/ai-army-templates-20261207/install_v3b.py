#!/usr/bin/env python3
"""Install v3b (12-09): dlva_ai_armies.nut v3b only (still dry run). Built on the castle-map templates
(claude-castle-recruit-20261209/templates-castles, c0320e5d) against the castles stage descr_strat 8eaefa27
(claude-castles-20261209, 56 starting castles), the castle-recruit EDB e5d26e0d and the live EDU 5de1a080.
Fallback if the castles do not install: install_v3.py (589302ea).

    py -3.13 -I -B install_v3b.py --check               what would happen; writes nothing
    py -3.13 -I -B install_v3b.py --install             needs the game closed and Ian's typed approval in the thread
    py -3.13 -I -B install_v3b.py --rollback <run dir>  put the previous module back (hash-checked)

Refusals: the game is running; system.log.txt does not end with a clean shutdown; the live armies module is not v2
(94f9bf45) or v3 (589302ea); the live descr_strat, EDB or EDU is not the one the build used (Map's castles and
Builds' castle recruitment must be installed first); the staged file does not match its receipt.
"""
import argparse, datetime, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
EDU = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/export_descr_unit.txt'
LOG = GAME / 'system.log.txt'
DATA_DIR = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data'
BUILT_ON = {   # live file: hash the build used
    DATA_DIR / 'world/maps/campaign/imperial_campaign/descr_strat.txt': '8eaefa27af03878c04a7c2417f525ded178c7296df205da83a1c5d086de1d069',
    DATA_DIR / 'export_descr_buildings.txt': 'e5d26e0d265eb83e1dab3b7df1a905edd4846c14efa3529e7ff8c2eb5da882ef',
    DATA_DIR / 'export_descr_unit.txt': '5de1a0806ee7c8daa27814ed580ef1ff39e5a308f579aa4b9aab69577ad8a7d5',
}
ACCEPT_BEFORE = ('94f9bf45bceee4b15997748e23b72ca8450b0c5d0889cfb79a7e863ca4d94069',   # v2
                 '589302ea81982c73ba2ccc1053152903814b34ae579b1ba2d8be6ca1144220ac')   # v3
FILES = {   # name: (live target, staged file, live hash staged against)
    'armies': (GAME / 'script/modules/dlva_ai_armies.nut', HERE / 'stage-v3b/dlva_ai_armies.nut',
               ACCEPT_BEFORE),
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def game_running():
    out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.lower()
    return [n for n in ('medieval2', 'kingdoms', 'm2ex') if n in out]


def clean_shutdown():
    tail = LOG.read_bytes()[-4000:].decode('latin-1')
    return 'sprites_close' in tail


def checks():
    rec = json.loads((HERE / 'stage-v3b/RECEIPT.json').read_text(encoding='utf-8'))
    expect = {'armies': rec['output']}
    problems, state = [], {}
    for p, h in BUILT_ON.items():
        if sha(p) != h:
            problems.append('live %s is %s, not the %s the build used; install the castle stages first (or rebuild)'
                            % (p.name, sha(p)[:8], h[:8]))
    for k, (live, staged, before) in FILES.items():
        lh = sha(live) if live.exists() else None
        sh = sha(staged)
        state[k] = {'live': lh[:8] if lh else None, 'staged': sh[:8], 'already': lh == sh}
        if sh != expect[k]:
            problems.append('%s: staged file %s does not match its expected %s' % (k, sh[:8], expect[k][:8]))
        if lh != sh and lh not in before:
            problems.append('%s: live %s is not the file this was staged against (%s); rebuild the stage on the live file'
                            % (k, lh[:8] if lh else 'missing', '/'.join(b[:8] for b in before)))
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
    run = HERE / 'install' / ('run-v3b-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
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
        raise SystemExit('install failed (%s); restored' % e)
    receipt['utc'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    (run / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print('installed armies %s; rollback: py -3.13 -I -B "%s" --rollback "%s"' % (expect['armies'][:8], Path(__file__), run))


if __name__ == '__main__':
    main()
