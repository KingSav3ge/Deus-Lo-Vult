import sys,json,re,os,time,subprocess,difflib
from pathlib import Path
d,w=map(Path,sys.argv[1:]); o=w/'codex-roster-access-165-20261207';sys.argv=[sys.argv[0],str(d),str(o)]
exec((w/'codex-full-rosters-20261207'/'full_roster.py').read_text().split('\nwith_open=')[0].replace('==156 and',' and'))
assert len(active)==165
assert sha(inputs[SB])=='4c05da0de9026f86486582e033a813134a0d5ffce3a5907f12d882ed077e7991'
assert sha(inputs[EB])=='5f3b42345d7796131b98f4fd9ba4cdbd25db11d72ca7058f64039b85ac8ac792'
assert sha(inputs[EU])=='041ac552eb88ba248603048fd22728b60cd5b11cfff0ffc6996e980f30497b9c'
assert sha(inputs[FF])=='14e4950c20d58b85799e358c33f8069048f245a856fa356b354c7f809fce12d4'
palisade=('core_building','wooden_pallisade')
seven='igbo_ukwu_communities ntusi_communities haida_communities musqueam_communities aztalan_communities guayabo_communities upper_xingu_communities'.split()
verified={}
for f in seven:
 assert len(starts[f][palisade])==1
 rows=[r for r in open_pools(f) if r[1]==palisade and r[3] and f in r[3] and not r[4] and not assets(f,r[2])]
 assert rows,f
 verified[f]={'seat':next(iter(starts[f][palisade])),'units':sorted({r[2] for r in rows})}
plan=[
 ('upemba_communities','ME Archer Militia',palisade,'1 0.20 1 0'),
 ('upemba_communities','ME Spear Militia',('smith','blacksmith'),'0 0.25 1 0'),
 ('ife','ME Archer Militia',('market','corn_exchange'),'1 0.25 1 0'),
 ('benin','ME Spear Militia',('core_building','wooden_wall'),'1 0.35 2 0')]
rows=edb.splitlines(keepends=True); patches=collections.defaultdict(list)
for f,u,level,stock in plan:
 assert f in active and own(f,u) and not assets(f,u) and roles(u) in good_roles
 assert not any(r[1]==level and r[2]==u for r in eligible_pools(f))
 assert insertions[level] and rows[insertions[level]-1].strip()=='{'
 i=insertions[level];nl='\r\n' if rows[i-1].endswith('\r\n') else '\n'
 patches[i].append(f'                recruit_pool "{u}" {stock} requires factions {{ {f}, }}'+nl)
new=''.join(''.join(patches[i])+l for i,l in enumerate(rows))
after,_=collect(new)
assert len(after)==len(native)+len(plan)
assert set(re.findall(r'requires factions \{ (\w+), \}', '\n'.join(l for v in patches.values() for l in v)))=={p[0] for p in plan}
assert not any(r[2]=='ME Archer Militia' for r in open_pools('upemba_communities'))
assert any(r[2]=='ME Archer Militia' for r in open_pools('upemba_communities',after))
out=new.encode('latin1');(o/'export_descr_buildings.candidate.txt').write_bytes(out)
(o/'recruitment.diff').write_text('\n'.join(difflib.unified_diff(edb.splitlines(),new.splitlines())),encoding='utf8')
r={'inputs':{k:sha(v) for k,v in inputs.items()},'edb_output':sha(out),'seven_starts':verified,'routes':plan,'runtime':'untested'}
(o/'STAGE.json').write_text(json.dumps(r,indent=2),encoding='utf8')
print('Seven start file checks:',verified,flush=True)
def closed():
 q=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
 assert all(v not in q for v in (b'"m2ex.exe"',b'"medieval2.exe"',b'"kingdoms.exe"')),'Game open; staged only'
def saves():return {str(p):sha(p.read_bytes()) for p in (d.parent/'saves').rglob('*') if p.is_file()}
closed();snap=saves()
assert all((d/k).read_bytes()==v for k,v in inputs.items())
stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())
backup=o/('EDB-before-'+stamp+'.txt')
with backup.open('xb') as b:b.write(inputs[EB])
assert backup.read_bytes()==inputs[EB]
tmp=(d/EB).with_name('export_descr_buildings.dlva-165-'+stamp+'.tmp')
try:
 with tmp.open('xb') as fp:fp.write(out);fp.flush();os.fsync(fp.fileno())
 closed()
 assert all((d/k).read_bytes()==v for k,v in inputs.items())
 os.replace(tmp,d/EB)
 assert (d/EB).read_bytes()==out and saves()==snap and all((d/k).read_bytes()==v for k,v in inputs.items() if k!=EB)
 r.update(status='installed',backup=str(backup),saves_unchanged=len(snap),utc=stamp)
 (o/'INSTALL.json').write_text(json.dumps(r,indent=2),encoding='utf8')
except BaseException:
 if (d/EB).read_bytes()==out:os.replace(backup,d/EB)
 raise
finally:
 if tmp.exists():tmp.unlink()
print('INSTALLED',len(plan),'routes;',len(snap),'saves unchanged; EDB',sha(out))
