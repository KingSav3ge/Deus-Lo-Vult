from pathlib import Path, PurePosixPath
import datetime, hashlib, json, os, shutil, subprocess, sys, tempfile
S=Path(__file__).parent.resolve()
M=Path(r'C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180').resolve(strict=True)
def sha(p): return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def running():
    r=subprocess.run(['tasklist','/FO','CSV','/NH'],capture_output=True,check=True,text=True)
    return [x for x in r.stdout.splitlines() if any(k in x.split(',')[0].casefold() for k in ('m2ex','medieval2','kingdoms'))]
def safe(root,parts):
    p=root.joinpath(*parts)
    assert p.resolve().is_relative_to(root) and not p.is_symlink(),p
    return p
def replace(p,source):
    fd,tmp=tempfile.mkstemp(prefix='.dlva-content-',suffix='.tmp',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f,source.open('rb') as g: shutil.copyfileobj(g,f)
        os.replace(tmp,p)
    finally: Path(tmp).unlink(missing_ok=True)
name=sys.argv[1]
assert name in {'TEXT','ART'}
plan=json.loads((S/(name+'-PLAN.json')).read_text(encoding='utf-8'))
assert Path(plan['target'])==M
fs=plan['files']; assert fs and len(set(f['path'].casefold() for f in fs))==len(fs)
assert not running(),'Close the game before installing updates.'
backup=S/('rollback-'+name.lower()+'-'+datetime.datetime.now(datetime.UTC).strftime('%Y%m%dT%H%M%S%fZ'))
for f in fs:
    parts=PurePosixPath(f['path']).parts
    assert parts[:3] == ('data','text','english') and len(parts)==4 and parts[-1].endswith('.txt') if name=='TEXT' else parts[:2]==('data','ui') and parts[-1].endswith('.tga')
    assert all(x not in ('.','..') and not any(c in x for c in ':\\') for x in parts)
    live=safe(M,parts); staged=safe(S/'stage',parts); back=safe(backup,parts)
    assert live.is_file() and sha(live)==f['before'],live
    assert staged.is_file() and sha(staged)==f['after'],staged
    back.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(live,back); assert sha(back)==f['before']
(backup/'PLAN.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
assert not running(),'Game started during preflight.'
completed=[]
try:
    for f in fs:
        parts=PurePosixPath(f['path']).parts
        live=safe(M,parts); assert sha(live)==f['before'],live
        replace(live,safe(S/'stage',parts));completed.append(f)
        assert sha(live)==f['after'],live
    assert all(sha(safe(M,PurePosixPath(f['path']).parts))==f['after'] for f in fs)
except BaseException:
    for f in reversed(completed):
        parts=PurePosixPath(f['path']).parts
        live=safe(M,parts)
        if sha(live)==f['after']:
            replace(live,safe(backup,parts));assert sha(live)==f['before']
        else: print('ROLLBACK CONFLICT',live)
    raise
receipt=dict(plan,verified=True,rollback=str(backup),installed_at=datetime.datetime.now(datetime.UTC).isoformat())
(S/(name+'-INSTALL-RECEIPT.json')).write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('installed and verified',len(fs),'files;',plan['counts'],'rollback',backup)
