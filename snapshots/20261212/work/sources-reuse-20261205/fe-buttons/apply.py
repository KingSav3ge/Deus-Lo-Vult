"""Copy existing art (reused from DLVA itself, DLV, ROCSS or Kingdoms) into the live DLVA mod (additions only).
  python apply.py check      list what would be added; changes nothing
  python apply.py install    copies stage/ into the mod, never overwrites an existing file,
                             writes installed-<time>.json listing exactly what it added
  python apply.py rollback installed-<time>.json
                             deletes only the files that install added (if still unchanged)
Refuses while M2EX.exe is running."""
import sys, os, json, shutil, hashlib, subprocess, datetime
MOD = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
HERE = os.path.dirname(os.path.abspath(__file__))
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def running(): return b"M2EX.exe" in subprocess.run(["tasklist", "/FI", "IMAGENAME eq M2EX.exe"], capture_output=True).stdout
def exists_ci(path):
    cur = MOD
    for part in path.split('/'):
        if not os.path.isdir(cur): return False
        m = [x for x in os.listdir(cur) if x.lower() == part.lower()]
        if not m: return False
        cur = os.path.join(cur, m[0])
    return True
man = json.load(open(os.path.join(HERE, 'manifest.json')))
cmd = sys.argv[1:2]
if cmd and cmd != ["check"] and running(): sys.exit("M2EX is running - close the game first.")
if cmd == ["check"]:
    todo = [m for m in man if not exists_ci(m['path'])]
    print(len(todo), "of", len(man), "files would be added;", len(man) - len(todo), "already present (skipped)")
elif cmd == ["install"]:
    added = []
    for m in man:
        if exists_ci(m['path']): continue
        src, dst = os.path.join(HERE, 'stage', m['path']), os.path.join(MOD, m['path'])
        assert sha(src) == m['sha256'], "stage file changed: " + m['path']
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        assert sha(dst) == m['sha256']
        added.append(m)
    log = os.path.join(HERE, "installed-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + ".json")
    json.dump(added, open(log, 'w'), indent=1)
    print("added", len(added), "files; nothing overwritten")
    print("rollback: python apply.py rollback", log)
elif cmd == ["rollback"]:
    gone = 0
    for m in json.load(open(sys.argv[2])):
        p = os.path.join(MOD, m['path'])
        if os.path.exists(p) and sha(p) == m['sha256']:
            os.remove(p); gone += 1
        else: print("left alone (missing or changed since install):", m['path'])
    print("removed", gone, "files")
else: print(__doc__)
