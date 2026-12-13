"""EDB `or` guard fix, installer around patch_or.py. Rebuilds on the LIVE EDB every run.
  py -3.13 -B install.py --check     dry run, writes nothing
  py -3.13 -B install.py             install: only after Ian's typed approval. Refuses if the game is open or Cultures' 14 lines are not live; backs up first
  py -3.13 -B install.py --rollback  restore that backup (refuses if the EDB changed since)"""
import sys
import patch_or as P
EXPECT = 20

def check():
    raw = open(P.LIVE, 'rb').read(); old = raw.decode('latin-1'); new, rows = P.patch(old)
    done = [r for r in rows if r['status'] == 'patched']; ok = {r['level'] for r in rows if r['status'] == 'already guarded'}
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    diff = [i + 1 for i, (x, y) in enumerate(zip(a, b)) if x != y]
    print('live EDB %s -> %s' % (P.sha(raw)[:8], P.sha(new.encode('latin-1'))[:8]))
    print("Cultures' metropolis lines guarded: %d of 14" % len(ok & P.CULTURES))
    print('lines changed: %d; total lines %d -> %d' % (len(diff), len(a), len(b)))
    if not P.CULTURES <= ok: sys.exit("REFUSED: Cultures' 14 lines are not all guarded")
    if len(diff) != EXPECT or len(a) != len(b) or diff != [r['line'] for r in done]: sys.exit('REFUSED: expected exactly %d changed lines' % EXPECT)

if __name__ == '__main__':
    if '--rollback' not in sys.argv: check()
    if '--check' in sys.argv: print('--check: nothing written'); sys.exit(0)
    if '--rollback' not in sys.argv: sys.argv = [sys.argv[0], '--apply']
    P.main()
