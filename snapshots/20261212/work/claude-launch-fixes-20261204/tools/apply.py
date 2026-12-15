"""Install / roll back the 2026-12-04 launch fixes. Refuses while M2EX/medieval2 is running.

  python tools/apply.py stage [parts]      rebuild stage/ on the LIVE files (army un-stack is recomputed every time)
  python tools/apply.py install [parts]    stage on live, back up every target, copy, verify hashes, write RECEIPT
  python tools/apply.py rollback <backup dir>

parts (default all): stacks fog labels
  stacks  mod descr_strat.txt: one army per settlement (captains folded into the garrison, others step outside)
  fog     mod data/descr_caps_ex.txt (NEW): fog_of_war_shroud cloudy
  labels  game root script/ui/labels_redone/labels.nut: logs each Labels Redone fault once (diagnostic only)
"""
import sys, os, shutil, hashlib, json, subprocess, datetime

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
MOD = os.path.join(GAME, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180')
STRAT = r'data\world\maps\campaign\imperial_campaign\descr_strat.txt'
TARGETS = {
    'stacks': [(os.path.join(MOD, STRAT), os.path.join(HERE, 'stage', 'stacks', STRAT))],
    'fog': [(os.path.join(MOD, r'data\descr_caps_ex.txt'), os.path.join(HERE, 'stage', 'fog', 'descr_caps_ex.txt'))],
    'labels': [(os.path.join(GAME, r'script\ui\labels_redone\labels.nut'),
                os.path.join(HERE, 'stage-labels', 'game', r'script\ui\labels_redone\labels.nut'))],
}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None


def game_running():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    return 'm2ex.exe' in out or 'medieval2.exe' in out


def stage(parts):
    if 'stacks' in parts:
        out = os.path.join(HERE, 'stage', 'stacks', 'data')
        shutil.rmtree(os.path.join(HERE, 'stage', 'stacks'), ignore_errors=True)
        subprocess.run([sys.executable, os.path.join(HERE, 'tools', 'fix_stacks.py'), os.path.join(MOD, 'data'), out], check=True)
        r = subprocess.run([sys.executable, os.path.join(HERE, 'tools', 'stack_audit.py'), MOD,
                            os.path.join(HERE, 'stage', 'stacks', STRAT)], capture_output=True, text=True, check=True).stdout
        print(r.strip())
        if 'settlement tiles with >1 army: 0 ' not in r:
            sys.exit('stack check failed')
    if 'fog' in parts:
        os.makedirs(os.path.join(HERE, 'stage', 'fog'), exist_ok=True)
        open(os.path.join(HERE, 'stage', 'fog', 'descr_caps_ex.txt'), 'w', newline='\r\n').write(
            "; descr_caps_ex.txt - DLVA (only the keys DLVA sets; every other key keeps the engine default)\n"
            ";\n"
            "; fog_of_war_shroud - how unexplored campaign-map tiles are drawn:\n"
            ";   black   = opaque black void over never-seen tiles\n"
            ";   vanilla = see-through grey shroud (terrain stays visible, dimmed)\n"
            ";   cloudy  = uniform grey haze that hides terrain detail\n"
            "fog_of_war_shroud  cloudy\n")


def install(parts):
    if game_running(): sys.exit('The game is running. Close it first.')
    stage(parts)
    ts = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    bdir = os.path.join(HERE, 'backup-' + ts)
    rec = {'time': ts, 'files': []}
    for part in parts:
        for live, new in TARGETS[part]:
            rel = os.path.relpath(live, GAME)
            b = os.path.join(bdir, rel)
            os.makedirs(os.path.dirname(b), exist_ok=True)
            existed = os.path.exists(live)
            if existed: shutil.copy2(live, b)
            os.makedirs(os.path.dirname(live), exist_ok=True)
            shutil.copy2(new, live)
            assert sha(live) == sha(new), live
            rec['files'].append({'path': rel, 'before': sha(b) if existed else None, 'after': sha(live), 'existed': existed})
            print('installed', rel, (sha(b)[:8] if existed else 'NEW'), '->', sha(live)[:8])
    json.dump(rec, open(os.path.join(bdir, 'RECEIPT.json'), 'w'), indent=1)
    print('backup + receipt:', bdir)
    print('rollback: python tools/apply.py rollback "%s"' % bdir)


def rollback(bdir):
    if game_running(): sys.exit('The game is running. Close it first.')
    rec = json.load(open(os.path.join(bdir, 'RECEIPT.json')))
    for f in rec['files']:
        live = os.path.join(GAME, f['path'])
        if f['existed']:
            shutil.copy2(os.path.join(bdir, f['path']), live)
            assert sha(live) == f['before']
            print('restored', f['path'], f['before'][:8])
        else:
            if os.path.exists(live): os.remove(live)
            print('removed', f['path'])


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'rollback':
        rollback(sys.argv[2])
    else:
        parts = sys.argv[2:] or ['stacks', 'fog', 'labels']
        {'stage': stage, 'install': install}[cmd](parts)
