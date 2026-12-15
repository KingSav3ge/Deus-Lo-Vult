"""Donor ancillary pictures. Usage: py -3.13 apply_pictures.py install | rollback <backup dir>. Rebuilds on LIVE, adds new TGAs only."""
import sys, shutil, hashlib, subprocess, json, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B
A = B.L/'export_descr_ancillaries.txt'; P = B.L/'ui/ancillaries'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()[:8]
tl = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
if 'medieval2.exe' in tl or 'm2ex.exe' in tl: sys.exit('game is running: close it first')
if sys.argv[1] == 'rollback':
    b = Path(sys.argv[2]); rec = json.loads((b/'RECEIPT.json').read_text())
    for p in (A, B.NUT):
        if sha(p) != rec[p.name][1]: sys.exit(p.name + ' changed since this install; not rolled back')
    for p in (A, B.NUT): shutil.copy2(b/p.name, p); print('restored', p.name)
    for f in rec['added']: (P/f).unlink(missing_ok=True)
    print('removed', len(rec['added']), 'pictures'); sys.exit()
if sys.argv[1] != 'install': sys.exit(__doc__)
b = B.R/('backup-pictures-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); b.mkdir()
for p in (A, B.NUT): shutil.copy2(p, b/p.name)
rec = {p.name: [sha(p)] for p in (A, B.NUT)}
changes, used, raw, txt = B.build(b/'patched')
rec['added'] = [f for f in used if not (P/f).exists()]
for f in rec['added']: shutil.copy2(b/'patched/ui/ancillaries'/f, P/f)   # pictures first, then the files that name them
shutil.copy2(b/'patched/export_descr_ancillaries.txt', A); shutil.copy2(b/'patched/script/dlva_titles.nut', B.NUT)
for p in (A, B.NUT): rec[p.name].append(sha(p)); print(p.name, *rec[p.name])
(b/'RECEIPT.json').write_text(json.dumps(rec, indent=1)); print(len(changes), 'records', len(rec['added']), 'pictures added; backup', b)
