"""Install the battle-side modeldb fixes (12-09).
  py -3.13 install.py --check     rebuild on the live modeldb + verify, writes nothing to the mod
  py -3.13 install.py             install (game closed, system.log ends with a clean shutdown)
  py -3.13 install.py --rollback  restore the backup
Always rebuilds the stage from the live modeldb (build.py), so another thread's modeldb change is kept.
Verify: every model of live is in the stage with the same meshes, mount types and skeletons; texture/attachment entries
are the live ones in order, changed only where PLAN.json says (repointed paths, sprites) plus the added faction entries;
the battle check (check.py) on the stage finds nothing that would crash."""
import os, sys, json, shutil, hashlib, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
LIVE = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data', 'unit_models', 'battle_models.modeldb')
STAGE = os.path.join(HERE, 'stage', 'data', 'unit_models', 'battle_models.modeldb')
REC = os.path.join(HERE, 'RECEIPT.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = open(os.path.join(G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1').strip().splitlines()[-1]
    if 'sprites_close()' not in tail: sys.exit('REFUSED: system.log does not end with a clean shutdown')

def run(*a):
    r = subprocess.run([sys.executable, '-B'] + list(a), cwd=HERE, capture_output=True, text=True)
    if r.returncode: sys.exit('REFUSED: %s failed:\n%s' % (a[0], (r.stdout + r.stderr)[-1500:]))
    return r.stdout

def verify():
    sys.path.insert(0, HERE)
    import check as C   # parser only; check.py also writes findings.json for the live modeldb
    parse = lambda p: {m['name'].lower(): m for m in _models(C, p)}
    L, S = parse(LIVE), parse(STAGE); plan = json.load(open(os.path.join(HERE, 'PLAN.json')))
    errs = []
    if set(L) != set(S): errs.append('model set changed: %s' % sorted(set(L) ^ set(S))[:5])
    rep = {(r['model'].lower(), r['faction'].lower(), r['old']): r['new'] for r in plan['repoint'] + plan['sprites']}
    add = {}
    for a in plan['textures_added']: add.setdefault(a['model'].lower(), []).append(a['faction'].lower())
    for k in L:
        if k not in S: continue
        a, b = L[k], S[k]
        if a.get('lods') != b.get('lods') or a.get('mounts') != b.get('mounts'): errs.append('%s meshes/mounts changed' % k)
        for sec in ('tex', 'att'):
            la, sb = a.get(sec, []), b.get(sec, [])
            exp = [[e[0]] + [rep.get((k, e[0].lower(), v), v) for v in e[1:]] for e in la]
            if sb[:len(exp)] != exp: errs.append('%s %s existing entries differ beyond the plan' % (k, sec))
            extra = [e[0].lower() for e in sb[len(exp):]]
            if any(f not in add.get(k, []) for f in extra): errs.append('%s %s unplanned entries %s' % (k, sec, extra))
    return errs, sum(len(v) for v in add.values())

def _models(C, path):
    t = open(path, 'rb').read().decode('latin-1')
    import re
    first = [mm for mm in re.finditer(r'(?:\n)(\d+) (\S+) ([\d.]+) (\d+)\s*\r?\n', t) if len(mm.group(2)) == int(mm.group(1))][0]
    pos = first.start() + 1; out = []
    while True:
        k = C.Tok(t, pos); k.ws()
        if k.p >= len(t) - 2: break
        md = C.parse_model(t, k.p); md.pop('start'); md.pop('end_', None); pos = md.pop('end'); out.append(md)
    return out

if '--rollback' in sys.argv:
    game_closed(); r = json.load(open(REC)); shutil.copyfile(r['backup'], LIVE)
    ok = sha(LIVE) == r['before']; print('rolled back; hash', 'matches' if ok else 'MISMATCH'); sys.exit(0 if ok else 1)
before = sha(LIVE)
print(run('build.py').strip().splitlines()[-1])
out = run('check.py', '--modeldb', STAGE)
crash = [l for l in out.splitlines() if l.strip().startswith('crash/')]
print('battle check on stage:', ' | '.join(l.strip() for l in out.splitlines()[1:]) or 'clean')
errs, nadd = verify()
if crash: errs.append('stage still has crash findings: %s' % crash)
if errs: print('\n'.join(' ! ' + e for e in errs[:20])); sys.exit('REFUSED: verification failed; nothing written')
print('verified on live modeldb %s: only planned changes (%d faction entries added)' % (before[:8], nadd))
if '--check' in sys.argv: print('--check: nothing written'); sys.exit(0)
game_closed()
if sha(LIVE) != before: sys.exit('REFUSED: live modeldb changed during the run')
bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'), 'battle_models.modeldb')
os.makedirs(os.path.dirname(bk)); shutil.copyfile(LIVE, bk)
shutil.copyfile(STAGE, LIVE)
after = sha(LIVE); ok = after == sha(STAGE)
json.dump({'time': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': bk, 'before': before, 'after': after},
          open(REC, 'w'), indent=1)
print('installed: modeldb %s -> %s (%s); backup %s' % (before[:8], after[:8], 'hash ok' if ok else 'MISMATCH', bk))
print('rollback: py -3.13 "%s" --rollback' % os.path.abspath(__file__))
