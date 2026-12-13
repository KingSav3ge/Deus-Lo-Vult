import sys,re,json,hashlib,subprocess,os,time
from pathlib import Path
D,w=map(Path,sys.argv[1:]);O=w.parent/'codex-roster-regional-20261207'
sys.argv=[sys.argv[0],str(D),str(O)]
exec((w.parent/'codex-full-rosters-20261207'/'full_roster.py').read_text().split('\nwith_open=')[0].replace('==156 and',' and'))
r=json.loads((O/'INSTALL.json').read_text())
assert all(sha(inputs[k])==v for k,v in r['outputs'].items())
f='alania'; target=('core_building','wooden_pallisade'); u='Kartlian Spearmen'
assert not open_pools(f) and own(f,u) and not assets(f,u) and roles(u)=='line infantry',(assets(f,u),own(f,u),roles(u))
assert not any(q[2]==u and q[1]==target for q in eligible_pools(f))
row='recruit_pool "Eri Militia" 1 0.30 2 0 requires factions { alania, }'
newrow=row.replace('Eri Militia',u).replace('1 0.30 2 0','1 0.20 1 0')
assert edb.count(row)==1
new=edb.replace(row,newrow,1)
after,_=collect(new)
assert len(after)==len(native)
assert all(open_pools(f,after) for f in active)
assert sum(a!=b for a,b in zip(new.splitlines(),edb.splitlines()))==1
print('All',len(active),'playable factions now have a regular opening recruit record in installed-building data; runtime gates not verified.')
closed=lambda: all(x not in subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower() for x in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"'))
out=new.encode('latin1')
(O/'edb-final.candidate').write_bytes(out)
assert closed(),'Game running; final Alania correction staged only.'
assert (D/EB).read_bytes()==inputs[EB]
stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
rollback=O/('rollback-alania-'+stamp+'.txt');rollback.write_bytes(inputs[EB])
tmp=(D/EB).with_name('export_descr_buildings.dlva-alania-'+stamp+'.tmp')
saves=lambda:{str(p):sha(p.read_bytes()) for p in (D.parent/'saves').rglob('*') if p.is_file()}
snap=saves()
try:
 with tmp.open('xb') as fp:fp.write(out);fp.flush();os.fsync(fp.fileno())
 assert closed() and (D/EB).read_bytes()==inputs[EB]
 os.replace(tmp,D/EB)
 assert (D/EB).read_bytes()==out and saves()==snap
 for dest,(_,digest) in r['art'].items():assert sha((D/dest).read_bytes())==digest
except BaseException:
 if (D/EB).read_bytes()==out:os.replace(rollback,D/EB)
 raise
finally:
 if tmp.exists():tmp.unlink()
r['outputs'][EB]=sha(out)
r['rules'][0][1]=u
r['rules'][0][3]='1 0.20 1 0'
r['rules'][0][-1]='One slowly replenished slot for an existing on-map Caucasus spear unit; later cavalry paths unchanged.'
r.update(alania_correction_rollback=str(rollback),saves_unchanged=len(snap),opening_records=len(active))
(O/'FINAL-INSTALL.json').write_text(json.dumps(r,indent=2),encoding='utf8')
print('INSTALLED',r['outputs'],len(snap),'unchanged saves; all',len(r['art']),'image hashes match.')
