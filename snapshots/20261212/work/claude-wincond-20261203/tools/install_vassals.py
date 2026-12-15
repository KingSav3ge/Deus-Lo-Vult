"""Starting vassals: patch the LIVE descr_strat (diplomacy section before the regions section) and descr_ex
(client_status_enable true) at install time, so concurrent strat installs by other threads are never overwritten.
usage: install_vassals.py --dry            print what would be written, change nothing
       install_vassals.py                  install (game closed); backup-vassals-<ts>/
       install_vassals.py --rollback DIR   restore both files, only if they are still what this install wrote"""
import sys, os, re, shutil, hashlib, json, subprocess, datetime
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War'
D = os.path.join(GAME, r'mods\Deus_Lo_Vult_Ascendance_Beta_1180\data')
STRAT = os.path.join(D, r'world\maps\campaign\imperial_campaign\descr_strat.txt'); EX = os.path.join(D, 'descr_ex.txt')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE = os.path.join(HERE, 'vassals', 'vassals-1180.txt')
BEGIN, END = '; >>>> start of diplomacy section <<<< (DLVA starting vassals, tools/install_vassals.py)', '; <<<< end of DLVA starting vassals'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def running(): return any(n in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower() for n in ('medieval2', 'kingdoms.exe', 'm2ex'))
if len(sys.argv) > 2 and sys.argv[1] == '--rollback':
    if running(): sys.exit('game is running: close it first')
    bk = sys.argv[2]; man = json.load(open(os.path.join(bk, 'FILES.json')))
    for p, (before, after) in man.items():
        if sha(p) != after: sys.exit('%s changed since this install (%s): restore by hand' % (p, sha(p)[:8]))
    for p in man: shutil.copy2(os.path.join(bk, os.path.basename(p)), p); print('restored', p, sha(p)[:8])
    sys.exit(0)
dry = '--dry' in sys.argv
raw = open(STRAT, 'rb').read(); s = raw.decode('utf-8', 'surrogateescape'); nl = '\r\n' if '\r\n' in s else '\n'
# factions present, with settlement counts
cnt, cur = {}, None
for l in s.splitlines():
    m = re.match(r'^faction\s+(\w+)', l)
    if m: cur = m.group(1); cnt[cur] = 0
    elif cur and re.match(r'^\s*settlement\b', l): cnt[cur] += 1
rows, skipped, master_of = [], [], {}
for l in open(TABLE, encoding='utf-8'):
    if l.startswith('#') or not l.strip(): continue
    kind, v, m, why = l.rstrip('\n').split('|')
    assert kind in ('client', 'protectorate'), kind
    miss = [f for f in (v, m) if cnt.get(f, 0) == 0]
    if miss: skipped.append('%s -> %s (%s missing or landless)' % (v, m, ', '.join(miss))); continue
    if v in master_of: sys.exit('two masters for ' + v)
    master_of[v] = m; rows.append((kind, v, m, why))
bad = [v for v, m in master_of.items() if m in master_of]
if bad: sys.exit('vassals of vassals: ' + ', '.join(bad))
block = [BEGIN]
for kind, v, m, why in rows:
    block += ['; ' + why, 'faction_relationships\t%s, %s\t%s' % (v, 'client_of' if kind == 'client' else 'protectorate_of', m)]
block.append(END)
# strip an earlier copy of our block, then insert before the regions section
s2 = re.sub(r'(?s)' + re.escape(BEGIN) + r'.*?' + re.escape(END) + r'(\r?\n)?', '', s)
if re.search(r'(?m)^faction_relationships\s', s2): sys.exit('live strat already has other faction_relationships lines: merge by hand')
m = re.search(r'(?m)^;+\s*\r?\n; >>>> start of regions section', s2) or re.search(r'(?m)^; >>>> start of regions section', s2)
if not m: sys.exit('regions section marker not found')
s2 = s2[:m.start()] + nl.join(block) + nl + nl + s2[m.start():]
ex = open(EX, 'rb').read().decode('utf-8', 'surrogateescape'); exnl = '\r\n' if '\r\n' in ex else '\n'
need_client = any(k == 'client' for k, *_ in rows)
if re.search(r'(?m)^\s*client_status_enable\s', ex): ex2 = re.sub(r'(?m)^(\s*client_status_enable\s+)\S+', r'\g<1>true' if need_client else r'\g<1>false', ex)
else: ex2 = ex.rstrip('\r\n') + exnl + exnl + '; Client (vassal) status: client_of in descr_strat (DLVA starting vassals)' + exnl + 'client_status_enable %s' % ('true' if need_client else 'false') + exnl
print('vassals: %d (%s)' % (len(rows), ', '.join('%s->%s' % (v, m) for _, v, m, _ in rows)))
for x in skipped: print('skipped:', x)
if dry: print(nl.join(block)); sys.exit(0)
if running(): sys.exit('game is running: close it first')
bk = os.path.join(HERE, 'backup-vassals-' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S')); os.makedirs(bk)
man = {}
for p, new in ((STRAT, s2), (EX, ex2)):
    before = sha(p); shutil.copy2(p, os.path.join(bk, os.path.basename(p)))
    open(p, 'wb').write(new.encode('utf-8', 'surrogateescape')); man[p] = (before, sha(p))
    print('%s %s -> %s' % (os.path.basename(p), before[:8], man[p][1][:8]))
json.dump(man, open(os.path.join(bk, 'FILES.json'), 'w'), indent=1)
print('rollback (game closed): python tools/install_vassals.py --rollback ' + bk)
