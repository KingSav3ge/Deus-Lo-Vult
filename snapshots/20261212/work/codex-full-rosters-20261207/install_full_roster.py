from pathlib import Path
import json, hashlib, os, sys, time, subprocess, uuid
m,w=map(Path,sys.argv[1:]); d=m/'data'; p=d/'export_descr_buildings.txt'
assert os.environ['COMPUTERNAME'].casefold()=='msi' and m.name=='Deus_Lo_Vult_Ascendance_Beta_1180'
r=json.loads((w/'ROSTER-RECEIPT.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert r['playable']==156 and len(r['proposed'])==35 and len(r['held'])==9 and not r['installed']
assert r['candidate']=='69404f3fbe4d06a768507c49f95f750888c5a03a625e2c89885d47551c62c680'
assert r['inputs']['export_descr_buildings.txt']=='da66d2c1c27757c679df75966241f4f754204b795daa83757e72ebd6a4518db4'
for rel,h in r['inputs'].items():assert sha(d/rel)==h,(rel,'changed')
def closed():
 c=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
 assert not any(k in c for k in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"')),'Game running; not changing files'
def saves():return {str(f.relative_to(m)):sha(f) for f in (m/'saves').rglob('*') if f.is_file()}
closed()
sv=saves()
old=p.read_bytes()
source=w/'export_descr_buildings.roster-candidate.txt';candidate=source.read_bytes()
assert sha(source)==r['candidate']
utc=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());b=w/('rollback-'+utc);b.mkdir()
backup=b/p.name;backup.write_bytes(old);assert sha(backup)==r['inputs']['export_descr_buildings.txt']
def wr(data):
 q=p.with_name(p.name+'.full-rosters-'+uuid.uuid4().hex+'.tmp')
 try:
  with q.open('xb') as a:a.write(data);a.flush();os.fsync(a.fileno())
  os.replace(q,p)
 finally:
  if q.exists():q.unlink()
try:
 closed()
 assert p.read_bytes()==old
 wr(candidate)
 assert sha(p)==r['candidate']
 assert sv==saves()
except BaseException:
 if p.exists() and p.read_bytes()==candidate:wr(old)
 raise
r.update(installed=True,install_time=utc,rollback=str(b),save_hashes_unchanged=len(sv))
(w/'FULL-ROSTER-INSTALL-RECEIPT.json').write_text(json.dumps(r,indent=2))
(b/'receipt.json').write_text(json.dumps(r,indent=2))
print(json.dumps(dict(installed=list(r['proposed']),before=r['inputs']['export_descr_buildings.txt'],after=sha(p),unchanged_saves=len(sv),rollback=str(b)),indent=2))
