"""Restore the english files saved by install.py. Usage: py -3.13 rollback.py <backup dir> [--force]"""
import sys,json,hashlib,shutil
from pathlib import Path
ENG=Path(r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/text/english")
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
bk=Path(sys.argv[1]); rc=json.loads((bk/'RECEIPT.json').read_text())
changed=[f for f,d in rc['files'].items() if sha(ENG/f)!=d['stage_sha256']]
if changed and '--force' not in sys.argv: sys.exit('these files changed after install (another thread?): %s; rerun with --force to overwrite them'%changed)
for f,d in rc['files'].items():
    shutil.copyfile(bk/f,ENG/f); assert sha(ENG/f)==d['live_sha256'],f
print('ROLLED BACK %d files, hashes verified'%len(rc['files']))
