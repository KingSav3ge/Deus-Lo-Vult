"""Exact bounded private DLVA data replay. Only new packet-local outputs."""
import argparse, hashlib, json, re, stat
from pathlib import Path
HERE=Path(__file__).absolute().parent
def require(ok,message):
    if not ok: raise ValueError(message)
def pin(b): return [len(b),hashlib.sha256(b).hexdigest()]
def plain(p):
    for q in (p,*p.parents):
        s=q.lstat()
        require(not (getattr(s,'st_file_attributes',0)&1024) and not q.is_symlink(),f'reparse: {q}')
def read(p):
    plain(p)
    require(p.is_file() and p.stat().st_nlink==1,f'not a one-link regular file: {p}')
    return p.read_bytes()
def rel(s):
    require(re.fullmatch(r'[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*',s) and all(x not in ('.','..') for x in s.split('/')),'bad relative path')
    return Path(s)
def splice(raw,f,inverse=False):
    start,end=('post','pre') if inverse else ('pre','post')
    require(pin(raw)==f[start],f'{f["path"]}: {start} pin mismatch')
    spans=[]
    for before_at,after_at,before_hex,after_hex in f['spans']:
        old,new=(after_hex,before_hex) if inverse else (before_hex,after_hex)
        o=after_at if inverse else before_at
        spans.append((o,bytes.fromhex(old),bytes.fromhex(new)))
    edge=0
    for o,a,b in spans:
        require(edge<=o<=len(raw)-len(a) and raw[o:o+len(a)]==a,'span mismatch/overlap')
        edge=o+len(a)
    for o,a,b in reversed(spans): raw=raw[:o]+b+raw[o+len(a):]
    require(pin(raw)==f[end],f'{f["path"]}: {end} pin mismatch')
    return raw
def absent(p):
    for q in (p,*p.parents):
        if q.exists() or q.is_symlink(): plain(q); break
    require(not p.exists() and not p.is_symlink(),f'add-only preimage already exists: {p}')
def replay(files,m,stages,reverse=False):
    files=files.copy()
    for s in list(reversed(stages)) if reverse else stages:
        for f in s['files']:
            k=f['path']
            if f.get('add'):
                art=read(HERE/'original-art'/rel(k))
                require(pin(art)==f['post'],'original art pin mismatch')
                require(files[k]==(art if reverse else None),'add-only presence or exact removal pin mismatch')
                files[k]=None if reverse else art
            else: files[k]=splice(files[k],f,reverse)
    return files
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('direction',choices=['forward','reverse']);p.add_argument('data_root',type=Path)
    p.add_argument('--lane',choices=['all','captions','art'],default='all')
    p.add_argument('--out',help='Create a new packet-local OFFLINE-* output only')
    a=p.parse_args()
    root=a.data_root.absolute()
    m=json.loads(read(HERE/'REPLAY.json'))
    stages=[s for s in m['stages'] if a.lane in ('all',s['lane'])]
    add={f['path'] for s in stages for f in s['files'] if f.get('add')}
    keys={f['path'] for s in stages for f in s['files']}
    bodies={}
    reverse=a.direction=='reverse'
    for k in keys:
        f=root/rel(k)
        if k in add and not reverse:
            absent(f);bodies[k]=None
        else:bodies[k]=read(f)
    out=replay(bodies,m,stages,reverse)
    require(replay(out,m,stages,not reverse)==bodies,'inverse mismatch')
    receipt={k:pin(v) if v is not None else None for k,v in sorted(out.items())}
    if a.out:
        require(re.fullmatch(r'OFFLINE-[a-zA-Z0-9-]+',a.out),'output must be new packet-local OFFLINE-*')
        dest=HERE/a.out
        require(not dest.exists() and not dest.is_symlink() and not dest.is_relative_to(root),'unsafe output')
        plain(HERE);dest.mkdir()
        for k,b in sorted(out.items()):
            if b is None:continue
            f=dest/rel(k);f.parent.mkdir(parents=True,exist_ok=True);plain(f.parent)
            with f.open('xb') as h:h.write(b)
            require(read(f)==b,'output readback mismatch')
        with (dest/'REPLAY-OUTPUT.json').open('x',encoding='utf-8') as h:json.dump(receipt,h,indent=2)
    print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':main()

