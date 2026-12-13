"""Fix 2 EDU units whose javelin4 range (95) is past the engine limit (91, must be lower):
Poison Dart Hunters and Blowgun Hunters, stat_pri range 95 -> 90 (ammo 11 kept).
  py -3.13 install.py --check     verify only, writes nothing
  py -3.13 install.py             install (game closed, system.log ends with a clean shutdown)
  py -3.13 install.py --rollback  restore the backup"""
import os, re, sys, json, shutil, hashlib, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
G = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
EDU = os.path.join(G, 'mods', 'Deus_Lo_Vult_Ascendance_Beta_1180', 'data', 'export_descr_unit.txt')
REC = os.path.join(HERE, 'RECEIPT.json')
BASE = 'ce509c0e'   # live EDU this was built on (first 8 of sha256)
UNITS = {'Poison Dart Hunters': (95, 90), 'Blowgun Hunters': (95, 90)}
sha = lambda b: hashlib.sha256(b).hexdigest()

def game_closed():
    out = subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower()
    if any(n in out for n in ('medieval2', 'kingdoms.exe', 'm2ex')): sys.exit('REFUSED: the game is running')
    tail = open(os.path.join(G, 'system.log.txt'), 'rb').read()[-4000:].decode('latin-1').strip().splitlines()[-1]
    if 'sprites_close()' not in tail: sys.exit('REFUSED: system.log does not end with a clean shutdown')

def fix(t):
    n = 0
    for name, (old, new) in UNITS.items():
        m = re.search(r'(?ms)^type\s+%s\s*$.*?(?=^type\s|\Z)' % re.escape(name), t)
        if not m: sys.exit('REFUSED: %s not found' % name)
        b = m.group(0)
        b2, k = re.subn(r'(?m)^(stat_pri\s+[^,]+,[^,]+,\s*javelin4,\s*)%d(\s*,)' % old, r'\g<1>%d\g<2>' % new, b)
        if k != 1: sys.exit('REFUSED: %s stat_pri javelin4 range %d not found exactly once' % (name, old))
        t = t[:m.start()] + b2 + t[m.end():]; n += 1
    return t, n

if '--rollback' in sys.argv:
    game_closed(); r = json.load(open(REC))
    shutil.copyfile(r['backup'], EDU)
    ok = sha(open(EDU, 'rb').read()) == r['before']
    print('rolled back; hash', 'matches' if ok else 'MISMATCH'); sys.exit(0 if ok else 1)
raw = open(EDU, 'rb').read(); h = sha(raw)
if not h.startswith(BASE): print('note: live EDU %s differs from %s; applying to live by name' % (h[:8], BASE))
new, n = fix(raw.decode('latin-1')); out = new.encode('latin-1')
if len(out) != len(raw) or sum(a != b for a, b in zip(raw, out)) > 4: sys.exit('REFUSED: more changed than the two range values')
print('verified: %d units, range 95 -> 90; %d bytes differ' % (n, sum(a != b for a, b in zip(raw, out))))
if '--check' in sys.argv: print('--check: nothing written'); sys.exit(0)
game_closed()
bk = os.path.join(HERE, 'backup-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S'), 'export_descr_unit.txt')
os.makedirs(os.path.dirname(bk)); shutil.copyfile(EDU, bk)
open(EDU, 'wb').write(out)
after = sha(open(EDU, 'rb').read())
json.dump({'time': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'backup': bk, 'before': h, 'after': after}, open(REC, 'w'), indent=1)
print('installed: EDU %s -> %s (%s); backup %s' % (h[:8], after[:8], 'hash ok' if after == sha(out) else 'MISMATCH', bk))
print('rollback: py -3.13 "%s" --rollback' % os.path.abspath(__file__))
