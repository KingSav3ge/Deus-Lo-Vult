"""Install / roll back the DLVA ui/main.nut for M2EX 7c1e582c8.
  python apply.py install      backs up the live file, copies the stage, verifies the hash
  python apply.py rollback DIR restores a backup made by install
Refuses while M2EX.exe is running."""
import sys, os, shutil, hashlib, subprocess, datetime
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
HERE = os.path.dirname(os.path.abspath(__file__))
FILES = [r"script\ui\main.nut"]
def sha(p): return hashlib.sha256(open(p,'rb').read()).hexdigest()[:8]
def running(): return b"M2EX.exe" in subprocess.run(["tasklist","/FI","IMAGENAME eq M2EX.exe"],capture_output=True).stdout
if running(): sys.exit("M2EX is running - close the game first.")
if sys.argv[1:2] == ["install"]:
    bk = os.path.join(HERE, "backup-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    for f in FILES:
        src, dst = os.path.join(HERE, "stage", "game", f), os.path.join(GAME, f)
        os.makedirs(os.path.dirname(os.path.join(bk, f)), exist_ok=True)
        shutil.copy2(dst, os.path.join(bk, f)); shutil.copy2(src, dst)
        assert sha(src) == sha(dst); print("installed", f, sha(dst), "backup", sha(os.path.join(bk, f)))
    print("rollback: python apply.py rollback", bk)
elif sys.argv[1:2] == ["rollback"]:
    bk = sys.argv[2]
    for f in FILES:
        shutil.copy2(os.path.join(bk, f), os.path.join(GAME, f)); print("restored", f, sha(os.path.join(GAME, f)))
else: print(__doc__)
