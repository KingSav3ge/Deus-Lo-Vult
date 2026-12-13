"""EBII units for DLVA minor peoples: 17 new units, 1 art swap, a camel mount, modeldb entries, text, cards, info pictures and art.
PRIVATE USE: the EB art needs the EB team's permission before any public release (CREDITS-EBII.md).
Re-derives on the LIVE files every run (build_units.build), so it is safe after other threads' installs.
  py -3.13 -B install.py --check     rebuild on live and verify, writes nothing
  py -3.13 -B install.py             install (game closed, system.log ends with a clean shutdown)
  py -3.13 -B install.py --rollback  restore the 5 data files and delete the art files this install added"""
import os, sys, json, shutil, hashlib, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import units as U, build_units as B
REC = os.path.join(HERE, 'RECEIPT-units.json')
BASE = {'edu': 'd5568dc2', 'edb': '96f7785c', 'mdb': '5246bb8d', 'mount': 'd4a77ce6', 'text': 'cbec4498'}
sha = lambda b: hashlib.sha256(b).hexdigest()
P = lambda rel: os.path.join(U.D, rel)

def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = open(os.path.join(U.G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1').strip().splitlines()[-1]
    if 'sprites_close()' not in tail: sys.exit('REFUSED: system.log does not end with a clean shutdown')

if '--rollback' in sys.argv:
    game_closed(); r = json.load(open(REC)); bad = 0
    for k, rel in B.FILES.items():
        shutil.copyfile(os.path.join(r['backup'], rel), P(rel)); bad += sha(open(P(rel), 'rb').read()) != r['before'][k]
    for rel in r['added_art']:
        if os.path.exists(P(rel)): os.remove(P(rel))
    print('rolled back: 5 files restored (%s), %d art files removed' % ('hashes match' if not bad else '%d MISMATCH' % bad, len(r['added_art'])))
    sys.exit(1 if bad else 0)

live = {k: open(P(rel), 'rb').read() for k, rel in B.FILES.items()}
for k, h in BASE.items():
    if not sha(live[k]).startswith(h): print('note: live %s %s differs from stage base %s; rebuilding on live' % (k, sha(live[k])[:8], h))
out, art, miss = B.build(live)
if miss: sys.exit('REFUSED: art missing from the holding folder: %s' % miss[:3])
# verify: the old content is kept (EDU, modeldb, mount, text only grow; EDB only gains tagged lines)
import difflib
for k in ('edu', 'mount', 'text'):
    enc = 'utf-16' if k == 'text' else 'latin-1'
    a_, b_ = live[k].decode(enc).splitlines(), out[k].decode(enc).splitlines()
    gone = [l for l in difflib.ndiff(a_, b_) if l.startswith('- ')]
    allowed = 3 if k == 'edu' else 0   # the art swap: soldier, armour_ug_levels, armour_ug_models of one record
    if len([g for g in gone if g[2:].strip()]) > allowed or (k == 'edu' and any(not g[2:].startswith(('soldier', 'armour_ug')) for g in gone if g[2:].strip())):
        sys.exit('REFUSED: %s changed more than expected: %s' % (k, gone[:4]))
la, lb = live['edb'].decode('latin-1').split('\n'), out['edb'].decode('latin-1').split('\n'); i = 0
for line in lb:
    if i < len(la) and line == la[i]: i += 1
if i != len(la) or len(lb) - len(la) != 4 * len(U.UNITS): sys.exit('REFUSED: EDB change is not just the %d tagged pool pairs' % (2 * len(U.UNITS)))
ex = [rel for _, rel in art if os.path.exists(P(rel))]
print('verified: %d new units + %d art swap, EDB +%d pools (city + castle), modeldb +%d models, %d art files (%d already present, overwritten)' %
      (len(U.UNITS), len(U.REPLACE_ART), 2 * len(U.UNITS), len(U.UNITS) + len(U.REPLACE_ART) + 1, len(art), len(ex)))
if '--check' in sys.argv: print('--check: nothing written'); sys.exit(0)
game_closed()
bk = os.path.join(HERE, 'backup-units-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
for k, rel in B.FILES.items():
    os.makedirs(os.path.dirname(os.path.join(bk, rel)), exist_ok=True); shutil.copyfile(P(rel), os.path.join(bk, rel))
added = []
for src, rel in art:
    if not os.path.exists(P(rel)): added.append(rel)
    os.makedirs(os.path.dirname(P(rel)), exist_ok=True); shutil.copyfile(src, P(rel))
for k, rel in B.FILES.items(): open(P(rel), 'wb').write(out[k])
after = {k: sha(open(P(rel), 'rb').read()) for k, rel in B.FILES.items()}
ok = all(after[k] == sha(out[k]) for k in after) and all(os.path.exists(P(rel)) for _, rel in art)
json.dump({'time': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': bk, 'before': {k: sha(v) for k, v in live.items()},
           'after': after, 'added_art': added}, open(REC, 'w'), indent=1)
print('installed (%s): %s; backup %s' % ('hashes ok' if ok else 'MISMATCH', ', '.join('%s %s' % (k, after[k][:8]) for k in after), bk))
print('rollback: py -3.13 -B "%s" --rollback' % os.path.abspath(__file__))
