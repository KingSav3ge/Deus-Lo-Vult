import sys,os,shutil,json,hashlib,time,subprocess
from pathlib import Path,PurePosixPath
g,m,w,d=map(Path,sys.argv[1:5]); md=m/'data'
assert os.environ['COMPUTERNAME'].casefold()=='msi'
assert m.resolve()==(g/'mods/Deus_Lo_Vult_Ascendance_Beta_1180').resolve()
assert m.is_dir()
h=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
plan=json.loads((w/'COPY-PLAN.json').read_text())
allowed=(g/'data',g/'mods',d/'Sources')
total=sum(r['bytes'] for r in plan)
available=shutil.disk_usage(md).free
reserve=2*1024**3
assert total < max(0,available-reserve),(total,available,reserve)
assert len({p['path'].casefold() for p in plan})==len(plan)
closed=lambda: all(x not in subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower() for x in (b'"m2ex.exe"',b'"kingdoms.exe"',b'"medieval2.exe"'))
assert closed(),'Medieval II is open; not changing its files'
saves={str(z.relative_to(m)):h(z) for z in (m/'saves').rglob('*') if z.is_file()}
preserve=[md/'world/maps/campaign/imperial_campaign/descr_strat.txt',md/'export_descr_buildings.txt',md/'export_descr_unit.txt',md/'world/maps/base/map_regions.tga',md/'unit_models/battle_models.modeldb']
before={str(p):h(p) for p in preserve}
pairs=[]
for row in plan:
    rel=PurePosixPath(row['path'])
    assert not rel.is_absolute() and not set(rel.parts).intersection(('.','..'))
    dest=md/Path(*rel.parts); src=Path(row['source'])
    assert dest.resolve().is_relative_to(md.resolve()) and not dest.exists(),('destination changed',dest)
    assert any(src.resolve().is_relative_to(r.resolve()) for r in allowed)
    assert not src.resolve().is_relative_to(m.resolve()) and src.is_file()
    assert src.stat().st_size==row['bytes'] and h(src)==row['sha256']
    pairs.append((src,dest,row))
assert closed(),'Medieval II opened during preflight'
temp=w/'INSTALL-IN-PROGRESS.jsonl';done=[];dirs=set()
with temp.open('x',encoding='utf-8') as journal:
    try:
        for i,(src,dest,row) in enumerate(pairs):
            if i%50==0:assert closed(),'Medieval II opened during install'
            for p in dest.parents:
                if p.exists():break
                dirs.add(p)
            dest.parent.mkdir(parents=True,exist_ok=True)
            tmp=dest.with_name(dest.name+'.dlva-copy.tmp')
            try:
                with src.open('rb') as a,tmp.open('xb') as b:shutil.copyfileobj(a,b);b.flush();os.fsync(b.fileno())
                assert h(tmp)==row['sha256']
                os.rename(tmp,dest)
                done.append((dest,row))
                journal.write(json.dumps({'path':row['path'],'sha256':row['sha256'],'bytes':row['bytes'],'donor':row['donor']})+'\n');journal.flush()
            finally:
                if tmp.exists():tmp.unlink()
        assert all(h(p)==r['sha256'] for p,r in done)
        assert before=={str(p):h(p) for p in preserve}
        assert saves=={str(z.relative_to(m)):h(z) for z in (m/'saves').rglob('*') if z.is_file()}
    except BaseException:
        for p,r in reversed(done):
            if p.is_file() and h(p)==r['sha256']:p.unlink()
        for p in sorted(dirs,key=lambda p:len(p.parts),reverse=True):
            if p.is_dir() and not any(p.iterdir()):p.rmdir()
        raise
receipt={'status':'installed','files':len(done),'new_directories':len(dirs),'bytes':sum(x[1]['bytes'] for x in done), 'save_hashes_unchanged':True,'documents_unchanged':True,'folders_created':sorted(str(x.relative_to(md)) for x in dirs),'runtime_test':'not run','installed_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
(w/'INSTALL-RECEIPT.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
temp.rename(w/'INSTALLED-FILES.jsonl')
print(json.dumps({k:v for k,v in receipt.items() if k!='folders_created'},indent=2))
