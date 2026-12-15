import os, hashlib, json, subprocess, sys, time, uuid
from pathlib import Path
w=Path(__file__).resolve().parent
game=Path(sys.argv[1]).resolve()
assert os.environ['COMPUTERNAME'].casefold()=='msi'
assert game==Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War')
mod=game/'mods'/'Deus_Lo_Vult_Ascendance_Beta_1180'
strat=mod/'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
realm=game/'script/modules/dlva_realm.nut'
reserve=game/'script/modules/dlva_building_reserve_pilot.nut'
assert not reserve.exists() and not (mod/'script/manifest.nut').exists()
receipt=json.loads((w/'STATIC-RECEIPT.json').read_text(encoding='utf-8-sig'))
digest=lambda b: hashlib.sha256(b).hexdigest()
finger=lambda p: digest(p.read_bytes())
def game_closed():
    text=subprocess.check_output(['tasklist.exe','/fo','csv','/nh']).lower()
    assert all(x not in text for x in (b'"m2ex.exe"',b'"kingdoms.exe"',b'"medieval2.exe"')), 'Exit Medieval II before installing.'
def saves():
    return {str(p.relative_to(mod)): (p.stat().st_size,p.stat().st_mtime_ns) for p in (mod/'saves').rglob('*') if p.is_file()}
def swap(dest,data,new=False):
    tmp=dest.with_name(dest.name+'.pilot-'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('xb') as f: f.write(data); f.flush(); os.fsync(f.fileno())
        if new: os.rename(tmp,dest) # Windows fails if a concurrent installer created the destination
        else: os.replace(tmp,dest)
    finally:
        if tmp.exists(): tmp.unlink()

game_closed()
assert finger(game/'M2EX.exe')==(w/'ENGINE-SHA256.txt').read_text(encoding='utf-8-sig').strip().lower()
for k,p in {'strat':strat,'realm':realm,'edu':mod/'data/export_descr_unit.txt','edb':mod/'data/export_descr_buildings.txt'}.items():
    assert finger(p)==receipt['inputs'][k], (k,'live baseline changed')
before={p:p.read_bytes() for p in (strat,realm)}
after={p:(w/(p.name+'.candidate')).read_bytes() for p in before}
for k,p in [('strat',strat),('realm',realm)]: assert digest(after[p])==receipt['candidates'][k]
src=(w/reserve.name).read_bytes()
assert digest(src)=='af8175b30d3046c9b19c8faca4d8419bbc963f2a20de319ab4b39ce2913fd446'
assert src.count(b'local LIVE = false')==1
after[reserve]=src.replace(b'local LIVE = false',b'local LIVE = true')
import squirrel
squirrel.compile(after[reserve].decode('ascii'),'live-reserve.nut')
squirrel.compile(after[realm].decode('utf-8-sig'),'realm.nut')

sv=saves()
backup=w/('rollback-'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'-'+uuid.uuid4().hex[:6])
backup.mkdir()
for p,b in before.items():
    outfile=backup/p.name
    outfile.write_bytes(b)
    assert finger(outfile)==digest(b)

summary=dict(status='preflight',scope='Canterbury and Kerak only',backup=str(backup),
             files=[dict(path=str(p),before=digest(before[p]) if p in before else None,after=digest(b))
                    for p,b in after.items()],save_file_count=len(sv),engine=str(game/'M2EX.exe'))
(backup/'receipt.json').write_text(json.dumps(summary,indent=2))
written=[]
try:
    for p in (strat,realm,reserve):
        game_closed()
        if p in before: assert finger(p)==digest(before[p]), (p,'concurrent change')
        else: assert not p.exists(), (p,'concurrent create')
        swap(p,after[p],new=p==reserve)
        written.append(p)
        assert finger(p)==digest(after[p])
    assert saves()==sv,'save metadata changed during operation'
except BaseException:
    for p in reversed(written):
        if p.exists() and finger(p)==digest(after[p]):
            if p==reserve: p.unlink()
            else: swap(p,before[p])
    raise
summary.update(status='installed',reserve_mode='active',saves_unchanged=True,runtime_test='not run')
(backup/'receipt.json').write_text(json.dumps(summary,indent=2))
(w/'INSTALL-RECEIPT.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))

