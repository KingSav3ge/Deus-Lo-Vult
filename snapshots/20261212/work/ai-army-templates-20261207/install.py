#!/usr/bin/env python3
"""Install set for the AI army templates: dlva_ai_armies.nut (new module, dry run on) + dlva_ai_reigns.nut v7.5.

    py -3.13 -I -B install.py --check               what would happen; writes nothing
    py -3.13 -I -B install.py --install             needs the game closed and Ian's typed approval in the thread
    py -3.13 -I -B install.py --rollback <run dir>  remove the armies module (or restore what it replaced) and roll reigns back

Refusals:
- The game is running.
- The live EDU lacks any unit the armies build was validated against (stage/RECEIPT.json units_required). The templates
  assume the roster parity2 stage (551 -> 676 types), so this refuses until that is installed.
- stage/dlva_ai_armies.nut does not match its receipt.
The reigns nut is rebuilt on the live files by ..\\ai-personalities-v7-4\\install_v74.py --install (its own backup,
verification and rollback). If the armies copy then fails, the reigns install is rolled back.
"""
import argparse, datetime, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V74 = HERE.parent / 'ai-personalities-v7-4/install_v74.py'
GAME = Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
EDU = GAME / 'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/export_descr_unit.txt'
TARGET = GAME / 'script/modules/dlva_ai_armies.nut'
STAGED = HERE / 'stage/dlva_ai_armies.nut'
PY = [sys.executable, '-I', '-B']


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def game_running():
    out = subprocess.run(['tasklist', '/fo', 'csv', '/nh'], capture_output=True, text=True).stdout.lower()
    return [n for n in ('medieval2', 'kingdoms', 'm2ex') if n in out]


def checks():
    rec = json.loads((HERE / 'stage/RECEIPT.json').read_text(encoding='utf-8'))
    problems = []
    if sha(STAGED) != rec['output']:
        problems.append('stage/dlva_ai_armies.nut does not match stage/RECEIPT.json; rebuild with build_armies.py')
    live = {l.split(None, 1)[1].strip() for l in EDU.read_bytes().decode('latin-1').splitlines() if re.match(r'type\s', l)}
    missing = [u for u in rec['units_required'] if u not in live]
    if missing:
        problems.append('live EDU (%s, %d types) lacks %d of the %d units the build checked: %s ... Install the roster parity '
                        'stage first.' % (sha(EDU)[:8], len(live), len(missing), len(rec['units_required']), ', '.join(missing[:6])))
    return rec, problems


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
        if r.get('replaced'):
            shutil.copyfile(a.rollback / 'dlva_ai_armies.nut.bak', TARGET)
            if sha(TARGET) != r['replaced']:
                raise SystemExit('restore of %s does not verify' % TARGET)
        elif TARGET.exists():
            TARGET.unlink()
        print('armies module %s' % ('restored' if r.get('replaced') else 'removed'))
        if r.get('reigns_run'):
            subprocess.run(PY + [str(V74), '--rollback', r['reigns_run']], check=True)
        return
    rec, problems = checks()
    running = game_running()
    print(json.dumps({'armies': {'staged': rec['output'][:8], 'bytes': rec['bytes'], 'factions': rec['factions'],
                                 'templates': rec['templates'], 'target_exists': TARGET.exists()},
                      'game_running': running, 'problems': problems}, indent=1))
    if a.check:
        return
    if running:
        raise SystemExit('the game is running; close it first')
    if problems:
        raise SystemExit('refused: ' + ' | '.join(problems))
    run = HERE / 'install' / ('run-' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    run.mkdir(parents=True)
    out = subprocess.run(PY + [str(V74), '--install'], capture_output=True, text=True)
    sys.stdout.write(out.stdout[-1500:])
    if out.returncode:
        raise SystemExit('reigns v7.5 install failed; nothing else written:\n' + out.stderr[-2000:])
    m = re.search(r'--rollback "([^"]+)"', out.stdout)
    receipt = {'reigns_run': m.group(1) if m else None, 'replaced': None}
    try:
        if TARGET.exists():
            shutil.copy2(TARGET, run / 'dlva_ai_armies.nut.bak')
            receipt['replaced'] = sha(TARGET)
        tmp = TARGET.with_name(TARGET.name + '.tmp')
        shutil.copyfile(STAGED, tmp)
        tmp.replace(TARGET)
        if sha(TARGET) != rec['output']:
            raise RuntimeError('installed armies module does not verify')
    except Exception as e:
        if receipt['reigns_run']:
            subprocess.run(PY + [str(V74), '--rollback', receipt['reigns_run']])
        raise SystemExit('armies install failed (%s); reigns rolled back' % e)
    receipt['installed'] = {str(TARGET): rec['output']}
    receipt['utc'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    (run / 'RECEIPT.json').write_text(json.dumps(receipt, indent=1) + '\n', encoding='utf-8')
    print('installed; rollback: py -3.13 -I -B "%s" --rollback "%s"' % (Path(__file__), run))


if __name__ == '__main__':
    main()
