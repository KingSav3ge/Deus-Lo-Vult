"""Install or roll back the staged DLV AI and battle config files (Claude, 2026-12-05).

Usage (py -3.13 -I -B install.py ...):
  --check                    verify the staged files and show what an install would do (changes nothing)
  --install [--only a,b]     install all five, or only the named files (e.g. --only descr_formations_ai.txt)
  --rollback <run folder>    put every file back as it was before that install

It refuses while Medieval II / M2EX is running. Each install backs up any file it replaces (most are absent
in the live mod) into install/run-<utc>/backup and writes RECEIPT.json. Rollback deletes a file the install
added and restores any original, and it refuses if a file has changed since the install.
"""
import argparse, datetime, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
REL = Path('mods/Deus_Lo_Vult_Ascendance_Beta_1180/data')
STAGE = HERE / 'install/new' / REL
EXPECT = {  # staged sha256, first 8 hex digits
    'descr_diplomacy.xml': '90df8169',
    'battle_config.xml': '1295a4c5',
    'config_ai_battle.xml': '85652476',
    'descr_formations_ai.txt': 'f82a0f39',
    'descr_faction_standing.txt': '355c475a',
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def game_running():
    out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.lower()
    return [n for n in ('medieval2.exe', 'm2ex.exe', 'kingdoms.exe') if '"%s"' % n in out]


def check_stage(names):
    for n in names:
        h = sha(STAGE / n)[:8]
        if h != EXPECT[n]:
            sys.exit('staged %s is %s, expected %s; refusing' % (n, h, EXPECT[n]))


def plan(names):
    rows = []
    for n in names:
        live = GAME / REL / n
        rows.append({'file': n, 'live_before': sha(live)[:8] if live.exists() else 'absent', 'new': EXPECT[n]})
    return rows


def install(names):
    run = HERE / 'install' / ('run-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    (run / 'backup').mkdir(parents=True)
    receipt = {'installed_utc': None, 'files': {}}
    for n in names:
        live = GAME / REL / n
        entry = {'before': None, 'after': None}
        if live.exists():
            shutil.copy2(live, run / 'backup' / n)
            entry['before'] = sha(live)
            if sha(run / 'backup' / n) != entry['before']:
                sys.exit('backup of %s does not match; nothing installed' % n)
        receipt['files'][str(live)] = entry
    (run / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1))
    for n in names:
        live = GAME / REL / n
        entry = receipt['files'][str(live)]
        now = sha(live) if live.exists() else None
        if now != entry['before']:
            sys.exit('%s changed during install; stopping (run %s)' % (n, run))
        tmp = live.with_name(live.name + '.dlvtmp')
        shutil.copy2(STAGE / n, tmp)
        os.replace(tmp, live)
        entry['after'] = sha(live)
        if entry['after'][:8] != EXPECT[n]:
            sys.exit('%s hash after install is wrong: %s' % (n, entry['after'][:8]))
    receipt['installed_utc'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    (run / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1))
    print(json.dumps({'run': str(run), 'files': {Path(k).name: {'before': (v['before'] or 'absent')[:8],
                                                                  'after': v['after'][:8]}
                                                  for k, v in receipt['files'].items()}}, indent=1))
    print('rollback: py -3.13 -I -B "%s" --rollback "%s"' % (Path(__file__).resolve(), run))


def rollback(run):
    run = Path(run)
    receipt = json.loads((run / 'RECEIPT.json').read_text())
    for k, v in receipt['files'].items():
        live = Path(k)
        if v['after'] is None:
            continue
        if not live.exists() or sha(live) != v['after']:
            sys.exit('%s changed since install; refusing rollback, nothing touched after this point' % live.name)
    for k, v in receipt['files'].items():
        live = Path(k)
        if v['after'] is None:
            continue
        if v['before'] is None:
            live.unlink()
            print('removed', live.name)
        else:
            tmp = live.with_name(live.name + '.dlvtmp')
            shutil.copy2(run / 'backup' / live.name, tmp)
            os.replace(tmp, live)
            if sha(live) != v['before']:
                sys.exit('restore of %s does not match its backup' % live.name)
            print('restored', live.name, v['before'][:8])


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--check', action='store_true')
    g.add_argument('--install', action='store_true')
    g.add_argument('--rollback')
    ap.add_argument('--only', help='comma-separated file names')
    a = ap.parse_args()
    names = list(EXPECT)
    if a.only:
        names = [n.strip() for n in a.only.split(',')]
        bad = [n for n in names if n not in EXPECT]
        if bad:
            sys.exit('unknown file(s): %s' % bad)
    running = game_running()
    if a.check:
        check_stage(names)
        print(json.dumps({'game_running': running, 'plan': plan(names)}, indent=1))
        return
    if running:
        sys.exit('the game is running (%s); close it first' % ', '.join(running))
    if a.rollback:
        rollback(a.rollback)
    else:
        check_stage(names)
        install(names)


if __name__ == '__main__':
    main()
