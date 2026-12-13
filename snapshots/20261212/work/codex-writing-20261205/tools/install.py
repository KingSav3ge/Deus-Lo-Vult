"""Install the Codex 12-05 writing pass. Rebuilds the stage on the live files first, then
refuses if the game is running, backs up every touched file, copies, verifies hashes.
Usage: py -3.13 install.py        Rollback: py -3.13 rollback.py <backup dir printed here>"""
import subprocess,sys,os,json,hashlib,shutil,datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
GAME=Path(r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War")
ENG=GAME/'mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/text/english'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
out=subprocess.run(['tasklist','/fo','csv','/nh'],capture_output=True,text=True).stdout.lower()
running=[n for n in ('medieval2','kingdoms','m2ex') if n in out]
if running: sys.exit('the game is running (%s); close it first'%', '.join(running))
for log in (GAME/'mods/Deus_Lo_Vult_Ascendance_Beta_1180/system.log.txt',GAME/'system.log.txt'):
    if log.exists():
        last=log.read_bytes()[-4000:].decode('latin-1','replace').strip().splitlines()[-1:]
        print('system.log:',log,'last line:',last)
        if not (last and 'sprites_close' in last[0]): print('note: log does not end with sprites_close (crash/kill); no game process running, continuing')
        break
r=subprocess.run([sys.executable,'-B',str(HERE/'build_stage.py')],capture_output=True,text=True,cwd=HERE)
print(r.stdout); 
if r.returncode: sys.exit('stage rebuild failed\n'+r.stderr)
man=json.loads((ROOT/'stage/MANIFEST.json').read_text())
ts=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
bk=ROOT/('backup-'+ts); bk.mkdir()
for f,d in man['files'].items():
    if sha(ENG/f)!=d['live_sha256']: sys.exit('live %s changed during rebuild; rerun'%f)
    shutil.copy2(ENG/f,bk/f)
    assert sha(bk/f)==d['live_sha256']
for f,d in man['files'].items():
    shutil.copyfile(ROOT/'stage/files'/f,ENG/f)
bad=[f for f,d in man['files'].items() if sha(ENG/f)!=d['stage_sha256']]
receipt={'installed_utc':ts,'backup':str(bk),'files':man['files'],'summary':man['summary'],'verify_failed':bad}
(bk/'RECEIPT.json').write_text(json.dumps(receipt,indent=1)); shutil.copy2(bk/'RECEIPT.json',ROOT/('INSTALL-RECEIPT-'+ts+'.json'))
if bad: sys.exit('HASH VERIFY FAILED for %s; roll back with: py -3.13 "%s" "%s"'%(bad,HERE/'rollback.py',bk))
print('INSTALLED %d files, hashes verified. Rollback: py -3.13 "%s" "%s"'%(len(man['files']),HERE/'rollback.py',bk))
