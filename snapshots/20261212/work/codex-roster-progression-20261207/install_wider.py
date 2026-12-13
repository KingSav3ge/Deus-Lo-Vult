import hashlib,json,os,re,sys,subprocess,time,uuid,collections,difflib
from pathlib import Path
mod,w=map(Path,sys.argv[1:]);d=mod/'data';r=json.loads((w/'PROGRESSION-RECEIPT.json').read_text());h=lambda a:hashlib.sha256(a).hexdigest()
assert mod.name=='Deus_Lo_Vult_Ascendance_Beta_1180' and os.environ['COMPUTERNAME'].casefold()=='msi'
assert r['factions_reviewed']==158 and len(r['recipe_changes'])==8 and len(r['art'])==70
eb='export_descr_buildings.txt';eu='export_descr_unit.txt'
assert r['outputs'][eb]=='4a64a5b70506aab99f4bb5b9948bd2c04820bba963a6c6d2a5b7994a22cf24ae'
assert r['outputs'][eu]=='fda043cdf32a09e001e8936a19dfbb1b809abcdedaff4ef4c6ff8bb5c9365685'
for k,sh in r['inputs'].items():assert h((d/k).read_bytes())==sh,('baseline changed',k)
ns={k:(w/k.replace('.txt','.candidate.txt')).read_bytes() for k in (eb,eu)}
for k,b in ns.items():assert h(b)==r['outputs'][k]
olds={k:(d/k).read_bytes() for k in (eb,eu)}
edold,ednew=(collections.Counter(a.splitlines()) for a in (olds[eb],ns[eb]))
adds=list((ednew-edold).elements());removed=list((edold-ednew).elements())
assert len(adds)==8 and len(removed)==1 and b'DLVA genoa Genoese Crossbowmen' in removed[0]
for change in r['recipe_changes']:
 pattern=(f'recruit_pool "{change["unit"]}" {change["stock"]} requires factions {{ {change["faction"]}, }}').encode()
 assert sum(pattern in v for v in adds)==1
ua,ub=olds[eu].splitlines(keepends=True),ns[eu].splitlines(keepends=True)
diff=[(a,b) for a,b in zip(ua,ub) if a!=b]
assert len(ua)==len(ub) and len(diff)==1 and diff[0][0].startswith(b'ownership')
assert diff[0][1].rstrip()==diff[0][0].rstrip()+b', mixtec, tututepec'
al={}
for dp,(sp,j) in r['art'].items():
 target=d/dp;source=d/sp
 assert target.resolve().is_relative_to(d.resolve()) and source.resolve().is_relative_to(d.resolve()) and not target.exists()
 raw=source.read_bytes();assert h(raw)==j and len(raw)>18;al[dp]=raw
def closed():
 out=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
 assert all(v not in out for v in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"')),'Game running'
def sv():return {str(p.relative_to(mod)):h(p.read_bytes()) for p in (mod/'saves').rglob('*') if p.is_file()}
def put(p,raw,new=False):
 p.parent.mkdir(exist_ok=True,parents=True)
 t=p.with_name(p.name+'.dlva-roster-'+uuid.uuid4().hex+'.tmp')
 try:
  with t.open('xb') as b:b.write(raw);b.flush();os.fsync(b.fileno())
  if new:os.rename(t,p)
  else:os.replace(t,p)
 finally:
  if t.exists():t.unlink()
closed();saves=sv()
ts=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());backup=w/('rollback-'+ts);backup.mkdir()
for k,b in olds.items():(backup/k).write_bytes(b);assert (backup/k).read_bytes()==b
written=[]; all_files={**al,**ns}
try:
 for k,b in all_files.items():
  if k in olds:
   closed();assert (d/k).read_bytes()==olds[k]
  put(d/k,b,k not in olds);written.append(k)
 assert all(h((d/k).read_bytes())==h(b) for k,b in all_files.items())
 assert sv()==saves
 for k,v in r['inputs'].items():
  if k not in olds:assert h((d/k).read_bytes())==v
except BaseException:
 for k in reversed(written):
  p=d/k
  if p.is_file() and p.read_bytes()==all_files[k]:
   if k in olds:put(p,olds[k])
   else:p.unlink()
 raise
out={**r,'status':'installed','utc':ts,'rollback':str(backup),'unchanged_saves':len(saves),'asset_paths_completed':len(al),'runtime_test':'not run'}
(w/'WIDER-ROSTER-INSTALL-RECEIPT.json').write_text(json.dumps(out,indent=2))
(backup/'receipt.json').write_text(json.dumps(out,indent=2))
print(json.dumps({k:out[k] for k in ('status','utc','outputs','rollback','unchanged_saves','asset_paths_completed','runtime_test')},indent=2))
