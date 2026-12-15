import os,hashlib,json,re,sys,subprocess,time,uuid
from pathlib import Path,PurePosixPath
game,w=map(Path,sys.argv[1:3]);game=game.resolve()
assert os.environ['COMPUTERNAME'].casefold()=='msi'
assert game==Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
mod=game/'mods'/'Deus_Lo_Vult_Ascendance_Beta_1180';data=mod/'data'
staged=w/'integrated';asset=w/'asset-stage'/'data';v=w/'validation'
scene=data/'world/maps/campaign/imperial_campaign/descr_strat.txt'
edb=data/'export_descr_buildings.txt'
h=lambda x:hashlib.sha256(x).hexdigest()
fp=lambda p:h(p.read_bytes())
expected={scene:'6b6656b347de9d44eb0122b417d195530fa5d1b66b23a9a4a017dbfa4ad48676',edb:'5b7ead6082789e3e193d75eccab9e294f62df3968459fb0d5926d4b2f2300eff'}
for dep,he in {
game/'M2EX.exe':'21c5c38ae7933d3fd3de9bdfeaaf7af7904ab3724ce12d8d35eac8f245f79da3',
data/'export_descr_unit.txt':'97794884dbfe895866b0130030424f50cd4afcbd44ead4c95ad3259671f307cf',
data/'world/maps/base/descr_regions.txt':'bef23e99f2910304015daf82bae8206e1273be91c3d36a90a5d075029e016106',
game/'script/modules/dlva_building_reserve_pilot.nut':'2e4231d214fc5327737f631f93255d768742313ab5402fa4544db224430bf39c'
}.items():assert dep.is_file() and fp(dep)==he,(dep,fp(dep) if dep.is_file() else 'missing',he)
for p,k in expected.items():assert fp(p)==k,(p,fp(p),k)
old={p:p.read_bytes() for p in expected}
new={scene:(staged/'descr_strat.INTEGRATED-CANDIDATE.txt').read_bytes(),edb:(staged/'export_descr_buildings.CANDIDATE.txt').read_bytes()}
ev=json.loads((v/'OPENING-FORCES-BASELINE.json').read_text())
assert ev['hashes']['descr_strat.txt']==h(new[scene])
assert ev['settlements']['settlements_with_stack']==950 and ev['settlements']['settlements_with_peasants']==0 and not ev['unparsed_army_or_unit_lines']
assert h(new[edb])=='e8c1eac3cce0204a78eb0c74498e1e14eab3df85c3b957d8e3d446201441bf9b'
for k,z in json.loads((w/'ASSET-STAGE-MANIFEST.json').read_text()).items():
 rel=PurePosixPath(k);assert rel.parts[0] in ('unit_models','unit_sprites') and not set(rel.parts).intersection(('..','.'))
 rel=Path(*rel.parts); dest=data/rel
 assert dest.resolve().is_relative_to(data.resolve()) and not dest.exists()
 b=(asset/rel).read_bytes();assert h(b)==z['sha256'] and len(b)==z['bytes'];new[dest]=b
def game_closed():
 text=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
 assert all(x not in text for x in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"')),'game became active'
def saves():return {str(p.relative_to(mod)):(p.stat().st_size,p.stat().st_mtime_ns) for p in (mod/'saves').rglob('*') if p.is_file()}
def swap(p,b,new=False):
 p.parent.mkdir(parents=True,exist_ok=True)
 tt=p.with_name(p.name+'.worldpatch-'+uuid.uuid4().hex+'.tmp')
 try:
  with tt.open('xb') as z:z.write(b);z.flush();os.fsync(z.fileno())
  if new:os.rename(tt,p)
  else:os.replace(tt,p)
 finally:
  if tt.is_file():tt.unlink()
game_closed();saved=saves()
backup=w/('rollback-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()));backup.mkdir()
for p,b in old.items():
 (backup/p.name).write_bytes(b);assert fp(backup/p.name)==h(b)
receipt={'status':'preflight','backup':str(backup),'files':[dict(path=str(p),before=h(old[p]) if p in old else None,after=h(b)) for p,b in new.items()],'save_count':len(saved)}
(backup/'receipt.json').write_text(json.dumps(receipt,indent=2))
if '--install' not in sys.argv:
 print(json.dumps({'status':'preflight passed','assets':len(new)-2,'backups':str(backup)}));sys.exit()
written=[]
try:
 for p in (*[z for z in new if z not in old],edb,scene):
  if p in old:game_closed();assert fp(p)==h(old[p])
  swap(p,new[p],new=p not in old);written.append(p)
 assert all(fp(p)==h(b) for p,b in new.items())
 assert saved==saves()
except BaseException:
 for p in reversed(written):
  if p.is_file() and fp(p)==h(new[p]):
   if p in old:swap(p,old[p])
   else:p.unlink()
 raise
receipt.update(status='installed',saves_unchanged=True,runtime_test='pending')
(backup/'receipt.json').write_text(json.dumps(receipt,indent=2))
(w/'WORLD-INSTALL-RECEIPT.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({'status':'installed','native_files':2,'new_local_assets':len(new)-2,'backup':str(backup),'scene':fp(scene),'edb':fp(edb),'saves_unchanged':True},indent=2))

