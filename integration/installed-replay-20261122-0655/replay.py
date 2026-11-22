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
def replay(bodies,spec,inverse=False,skip_baghdad=False):
    cur=bodies.copy()
    sequence=[s for s in spec['stages'] if not (skip_baghdad and s['id']=='baghdad-prefix')]
    for stage in (list(reversed(sequence)) if inverse else sequence):
        for f in stage['files']:
            k=f['path']
            cur[k]=splice(cur[k],f,inverse)
    return cur
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('direction',choices=['forward','reverse']);p.add_argument('data_root',type=Path)
    p.add_argument('--provider-root',type=Path,help='Directory equivalent to data/ for local LOD providers; defaults to data_root')
    p.add_argument('--skip-baghdad',action='store_true',help='Exact post-Baghdad caption preimages only; inverse stops there')
    p.add_argument('--out',help='Optional new packet-local directory whose name starts with OFFLINE-; otherwise verification only')
    a=p.parse_args()
    spec=json.loads(read(HERE/'REPLAY.json'))
    root=a.data_root.absolute()
    keys=sorted({f['path'] for s in spec['stages'] for f in s['files']})
    bodies={k:read(root/rel(k)) for k in keys}
    if a.direction=='forward':
        for provider,size,digest in spec['archer_existing_local_providers']:
            path=(a.provider_root or root).absolute()/rel(provider)
            require(pin(read(path))==[size,digest],f'provider pin mismatch: {provider}')
    inverse=a.direction=='reverse'
    done=replay(bodies,spec,inverse,a.skip_baghdad)
    require(replay(done,spec,not inverse,a.skip_baghdad)==bodies,'replay inverse mismatch')
    if a.out:
        require(re.fullmatch(r'OFFLINE-[a-zA-Z0-9-]+',a.out),'output must be new packet-local OFFLINE-*')
        dest=HERE/a.out
        require(not dest.exists() and not dest.is_symlink() and not dest.is_relative_to(root),'unsafe output')
        plain(HERE);dest.mkdir()
        for key,raw in sorted(done.items()):
            f=dest/rel(key)
            f.parent.mkdir(parents=True,exist_ok=True); plain(f.parent)
            with f.open('xb') as h: h.write(raw)
            require(read(f)==raw,'output readback mismatch')
    print(json.dumps({k:pin(v) for k,v in done.items()},sort_keys=True))
if __name__=='__main__': main()

