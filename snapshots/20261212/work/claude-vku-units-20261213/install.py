"""VKU (Vanilla Kingdoms Uncompromised) units for DLVA. Rebuilds on the LIVE files each run, owners from owners.csv.
  py -3.13 -B install.py --check     rebuild on live and verify, writes nothing to the mod
  py -3.13 -B install.py             install (only after Ian's typed approval, game closed)
  py -3.13 -B install.py --rollback  restore the 4 data files and remove the art this install added"""
import datetime, subprocess, shutil
import build as B
from vku import *
REC = os.path.join(HERE, 'RECEIPT.json'); P = lambda r: os.path.join(D, r)
def game_closed():
    o = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in o for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    if 'sprites_close()' not in open(os.path.join(G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1').strip().splitlines()[-1]: sys.exit('REFUSED: system.log does not end with a clean shutdown')
if '--rollback' in sys.argv:
    game_closed(); r = json.load(open(REC)); bad = 0
    for k, rel in B.FILES.items():
        if sha(open(P(rel), 'rb').read()) != r['after'][k]: sys.exit('REFUSED: %s changed after this install; a rollback would wipe that later work' % rel)
    for k, rel in B.FILES.items(): shutil.copyfile(os.path.join(r['backup'], rel), P(rel)); bad += sha(open(P(rel), 'rb').read()) != r['before'][k]
    for rel in r['added_art']:
        if os.path.exists(P(rel)): os.remove(P(rel))
    print('rolled back: 4 files, %d art files removed, %s' % (len(r['added_art']), 'hashes match' if not bad else '%d MISMATCH' % bad)); sys.exit(bool(bad))
live = B.live_now(); out, art, inf = B.build(live)
def pure_add(a, b):   # every live line is kept, in order
    it = iter(b); return all(any(x == y for y in it) for x in a)
for k in ('edu', 'edb', 'text'):
    e = 'utf-16' if k == 'text' else 'latin-1'; a, b = live[k].decode(e).rstrip().split('\n'), out[k].decode(e).split('\n')
    if not pure_add([x.rstrip('\r') for x in a], [x.rstrip('\r') for x in b]): sys.exit('REFUSED: %s lost or changed a live line' % k)
a, b = [parse(x['mdb'].decode('latin-1'))[1] for x in (live, out)]
if b[:len(a)] != a or len(b) != len(a) + inf['models']: sys.exit('REFUSED: modeldb changed a live model')
n = len(re.findall(rb'rcg_\w+', live['edb']))
if len(re.findall(rb'rcg_\w+', out['edb'])) != n: sys.exit('REFUSED: rcg_ lines changed')
if any(re.search(r'\bor\b', l) for l in out['edb'].decode('latin-1').split('\n') if 'recruit_pool "' in l and any('"%s"' % s['unit'] in l for s in units())): sys.exit('REFUSED: a new line uses or')
clash = [r for s, r in art if os.path.exists(P(r)) and open(P(r), 'rb').read() != open(s, 'rb').read()]
if clash: sys.exit('REFUSED: would overwrite live art: %s' % clash[:4])
print('verified on live: %d units, EDU %d -> %d records, %d models, %d recruit lines at %d levels, %d art files; every live line and model kept; rcg_ %d' % (inf['units'], len(BL(live['edu'].decode('latin-1'))), len(BL(out['edu'].decode('latin-1'))), inf['models'], inf['pools'], inf['pool_levels'], len(art), n))
print('live', {k: sha(v)[:8] for k, v in live.items()}, 'result', {k: sha(v)[:8] for k, v in out.items()})
if '--check' in sys.argv: print('--check: nothing written'); sys.exit(0)
game_closed(); bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
for k, rel in B.FILES.items(): os.makedirs(os.path.dirname(os.path.join(bk, rel)), exist_ok=True); shutil.copyfile(P(rel), os.path.join(bk, rel))
added = [r for _, r in art if not os.path.exists(P(r))]; after = {k: sha(v) for k, v in out.items()}
json.dump({'time': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': bk, 'before': {k: sha(v) for k, v in live.items()}, 'after': after, 'added_art': added}, open(REC, 'w'), indent=1)
for s, r in art: os.makedirs(os.path.dirname(P(r)), exist_ok=True); shutil.copyfile(s, P(r))
for k, rel in B.FILES.items(): open(P(rel), 'wb').write(out[k])
ok = all(sha(open(P(rel), 'rb').read()) == after[k] for k, rel in B.FILES.items()) and all(os.path.exists(P(r)) for _, r in art)
print('installed (%s); backup %s' % ('hashes ok' if ok else 'MISMATCH', bk))
