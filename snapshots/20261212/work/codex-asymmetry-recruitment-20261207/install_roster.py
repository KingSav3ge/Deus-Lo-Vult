from pathlib import Path
import os,sys,re,hashlib,json,subprocess,time,uuid
from stage_navarre import transform
mod,w=map(Path,sys.argv[1:]); d=mod/'data'
assert os.environ['COMPUTERNAME'].casefold()=='msi' and mod.name=='Deus_Lo_Vult_Ascendance_Beta_1180'
edb=d/'export_descr_buildings.txt';edu=d/'export_descr_unit.txt';scene=d/'world/maps/campaign/imperial_campaign/descr_strat.txt'
h=lambda b:hashlib.sha256(b).hexdigest()
def closed():
 rows=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
 if any(x in rows for x in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"')):raise RuntimeError('Game is running; no installation.')
def saves():return {str(p):h(p.read_bytes()) for p in (mod/'saves').rglob('*') if p.is_file()}
closed()
e,u,s=[p.read_bytes() for p in (edb,edu,scene)]
assert (h(e),h(u),h(s))==('e8c1eac3cce0204a78eb0c74498e1e14eab3df85c3b957d8e3d446201441bf9b','97794884dbfe895866b0130030424f50cd4afcbd44ead4c95ad3259671f307cf','bfd287cb771de42aca029c87ad452a83002b949b061196982d08697d0bd9093a')
c,locations=transform(e,u,s,[('core_building','wooden_pallisade'),('core_building','wooden_wall')])
assert c==(w/'candidate/export_descr_buildings.candidate.txt').read_bytes()
art=json.loads((w/'NAVARRE-ASSET-RECEIPT.json').read_text()); paths=[d/p for p in art['battle_paths']]
assert len(paths)==28 and all(p.is_file() and p.stat().st_size for p in paths)
new={}
for a in art['art']:
 src,dest=d/a['source'],d/a['target']
 assert src.resolve().is_relative_to(d.resolve()) and dest.resolve().is_relative_to(d.resolve())
 b=src.read_bytes(); assert h(b)==a['sha256'] and not dest.exists()
 new[dest]=b
new[edb]=c
sv=saves();tick=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
backup=w/('rollback-'+tick);backup.mkdir()
(backup/edb.name).write_bytes(e)
assert (backup/edb.name).read_bytes()==e
def write(p,b,new_file=False):
 tmp=p.with_name(p.name+'.navarre-'+uuid.uuid4().hex+'.tmp')
 try:
  with tmp.open('xb') as f: f.write(b);f.flush();os.fsync(f.fileno())
  if new_file:os.rename(tmp,p)
  else:os.replace(tmp,p)
 finally:
  if tmp.exists():tmp.unlink()
completed=[]
try:
 for p,b in new.items():
  closed()
  if p==edb:assert p.read_bytes()==e
  write(p,b,p!=edb)
  completed.append(p)
  assert p.read_bytes()==b
 assert saves()==sv and edu.read_bytes()==u and scene.read_bytes()==s
except BaseException:
 for p in reversed(completed):
  if not p.exists() or p.read_bytes()!=new[p]:continue
  if p==edb:write(p,e)
  else:p.unlink()
 raise
receipt={'time_utc':tick,'status':'installed','edb_before':h(e),'edb_after':h(c),'opening_regions':locations,'unchanged_saves':len(sv),'rollback':str(backup),'installed_paths':[{'file':str(p.relative_to(d)),'sha256':h(b)} for p,b in new.items()],'runtime_test':'not run'}
(w/'INSTALL-RECEIPT.json').write_text(json.dumps(receipt,indent=2))
(backup/'receipt.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps(receipt,indent=2))
