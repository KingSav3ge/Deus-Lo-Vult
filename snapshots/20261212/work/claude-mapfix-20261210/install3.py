"""Install the river loop + no-mouth fix (map_features.tga) and log flushing (dlva.cfg).
Run:  py install.py        Rollback:  py rollback.py
"""
import hashlib, os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
FILES = ["data/world/maps/base/map_features.tga", "dlva.cfg"]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


tl = subprocess.run(["tasklist"], capture_output=True, text=True).stdout.lower()
if "m2ex.exe" in tl or "medieval2.exe" in tl:
    sys.exit("Game is running. Close it first.")

stamp = time.strftime("%Y%m%d-%H%M%S")
bk = os.path.join(HERE, "backup-" + stamp)
for f in FILES:
    live, new = os.path.join(MOD, f), os.path.join(HERE, "stage3", f)
    os.makedirs(os.path.dirname(os.path.join(bk, f)), exist_ok=True)
    shutil.copy2(live, os.path.join(bk, f))
    shutil.copy2(new, live)
    ok = sha(live) == sha(new)
    print(("OK  " if ok else "BAD ") + f, sha(live)[:8])
    if not ok:
        sys.exit("hash mismatch")
open(os.path.join(HERE, "LAST_BACKUP"), "w").write(bk)
print("backup:", bk)
