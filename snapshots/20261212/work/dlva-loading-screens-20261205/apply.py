"""DLVA loading screens and title rebrand.
  python apply.py check      list what would change; changes nothing
  python apply.py install    adds new files; replaces a file only when the manifest says so
                             AND the live file is exactly the one it was made from.
                             Replaced originals are backed up to backup-<time>/ and every change
                             is listed in installed-<time>.json
  python apply.py rollback installed-<time>.json
                             removes added files and restores backed-up originals (if unchanged since)
Refuses while M2EX.exe is running."""
import sys, os, json, shutil, hashlib, subprocess, datetime
MOD = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
HERE = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def running(): return b"M2EX.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq M2EX.exe"], capture_output=True).stdout
def live(path):
    cur = MOD
    for part in path.split('/'):
        if not os.path.isdir(cur): return None
        m = [x for x in os.listdir(cur) if x.lower() == part.lower()]
        if not m: return None
        cur = os.path.join(cur, m[0])
    return cur
def plan(m):
    p = live(m['path'])
    if 'replaces_sha256' in m:
        if not p: return 'add'
        h = sha(p)
        if h == m['sha256']: return 'done'
        return 'replace' if h == m['replaces_sha256'] else 'conflict'
    return 'done' if p else 'add'
man = json.load(open(os.path.join(HERE, 'manifest.json')))
cmd = sys.argv[1:2]
if cmd and cmd != ["check"] and running(): sys.exit("M2EX is running - close the game first.")
if cmd == ["check"]:
    from collections import Counter
    print(dict(Counter(plan(m) for m in man)))
    for m in man:
        if plan(m) in ('replace', 'conflict'): print(plan(m), m['path'])
elif cmd == ["install"]:
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S"); bdir = os.path.join(HERE, 'backup-' + stamp)
    done = []
    for m in man:
        act = plan(m)
        if act == 'conflict': print("skipped, live file changed by someone else:", m['path']); continue
        if act == 'done': continue
        src = os.path.join(HERE, 'stage', m['path'])
        assert sha(src) == m['sha256'], "stage file changed: " + m['path']
        dst = live(m['path']) or os.path.join(MOD, m['path'])
        if act == 'replace':
            b = os.path.join(bdir, m['path']); os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(dst, b)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst); assert sha(dst) == m['sha256']
        done.append(dict(m, action=act, live=dst, backup=os.path.join(bdir, m['path']) if act == 'replace' else None))
    log = os.path.join(HERE, "installed-" + stamp + ".json"); json.dump(done, open(log, 'w'), indent=1)
    print("added", sum(d['action'] == 'add' for d in done), "replaced", sum(d['action'] == 'replace' for d in done), "(originals in", bdir + ")")
    print("rollback: python apply.py rollback", log)
elif cmd == ["rollback"]:
    n = 0
    for d in json.load(open(sys.argv[2])):
        if not os.path.exists(d['live']) or sha(d['live']) != d['sha256']: print("left alone (changed since install):", d['path']); continue
        if d['action'] == 'replace': shutil.copy2(d['backup'], d['live'])
        else: os.remove(d['live'])
        n += 1
    print("rolled back", n, "files")
else: print(__doc__)
