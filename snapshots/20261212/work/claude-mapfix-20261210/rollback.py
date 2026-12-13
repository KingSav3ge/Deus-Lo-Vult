"""Restore the files backed up by the last install.py run."""
import hashlib, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180"
bk = open(os.path.join(HERE, "LAST_BACKUP")).read().strip()
for root, _, names in os.walk(bk):
    for n in names:
        src = os.path.join(root, n)
        rel = os.path.relpath(src, bk)
        dst = os.path.join(MOD, rel)
        shutil.copy2(src, dst)
        same = hashlib.sha256(open(src, "rb").read()).digest() == hashlib.sha256(open(dst, "rb").read()).digest()
        print(("restored " if same else "FAILED ") + rel)
