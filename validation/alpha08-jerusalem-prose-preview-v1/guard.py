"""Coupled, read-only Jerusalem description preview; no source-file writer."""
import argparse
import hashlib
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
BASE='72db2b1d42fb2113d8364f89bd89389d7325e8aa'
TREE='4a6d801637bd3961323cbef44b5e2d145d9fe51c'
KEY='IMPERIAL_CAMPAIGN_JERUSALEM_DESCR'
PATHS=('authoring/current-source36/data/text/campaign_descriptions.txt',
       'authoring/current-source36/data/text/english/campaign_descriptions.txt')


def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def record(b):
    if not b.startswith(b'\xff\xfe'):raise ValueError('UTF16LE BOM required')
    s=b.decode('utf-16-le')
    hits=list(re.finditer(r'^\{'+KEY+r'\}([^\r\n]*)',s,re.M))
    if len(hits)!=1:raise ValueError('target key cardinality')
    m=hits[0]
    start=len(s[:m.start(1)].encode('utf-16-le'))
    end=len(s[:m.end(1)].encode('utf-16-le'))
    return start,end,m[1]


def transform(raw,base,tree,inverse=False):
    if (base,tree)!=(BASE,TREE):raise ValueError('exact receiving epoch required')
    c=json.loads((HERE/'CONTRACT.json').read_bytes())
    if (c['base_commit'],c['base_tree'],c['key'])!=(BASE,TREE,KEY) or tuple(c['paths'])!=PATHS:
        raise ValueError('contract identity/scope mismatch')
    if c['admission_allowed'] is not False or c['native_activation_allowed'] is not False:
        raise ValueError('held preview cannot authorize admission')
    if set(raw)!=set(PATHS):raise ValueError('both exact mirrors required')
    if raw[PATHS[0]]!=raw[PATHS[1]]:raise ValueError('mirror mismatch')
    source,target=('after','before') if inverse else ('before','after')
    old,new=(c['new_value'],c['old_value']) if inverse else (c['old_value'],c['new_value'])
    out={}
    for p,b in raw.items():
        if pin(b)!=c[source]:raise ValueError('wrong preimage: '+p)
        a,z,value=record(b)
        if value!=old:raise ValueError('target value mismatch')
        changed=b[:a]+new.encode('utf-16-le')+b[z:]
        if pin(changed)!=c[target]:raise ValueError('postimage pin mismatch')
        aa,zz,v=record(changed)
        if b[:a]!=changed[:aa] or b[z:]!=changed[zz:]:raise ValueError('non-target bytes changed')
        out[p]=changed
    return out


def preview(root,base,tree):
    root=Path(root).resolve();raw={}
    for p in PATHS:
        q=root/p
        if q.is_symlink() or not q.resolve().is_relative_to(root):raise ValueError('unsafe mirror path')
        raw[p]=q.read_bytes()
    after=transform(raw,base,tree)
    if transform(after,base,tree,True)!=raw:raise ValueError('inverse mismatch')
    return {'status':'HELD_PROSE_PREVIEW_ONLY','base':base,'tree':tree,'key':KEY,
        'mirrors':list(PATHS),'before':pin(raw[PATHS[0]]),'after':pin(after[PATHS[0]]),
        'mirror_equality':True,'non_target_bytes_preserved':True,'inverse_byte_exact':True,
        'source_files_written':False,'native':'NOT_RUN'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,required=True)
    p.add_argument('--base',required=True);p.add_argument('--tree',required=True)
    a=p.parse_args()
    try:print(json.dumps(preview(a.source_root,a.base,a.tree),indent=2))
    except (ValueError,OSError,KeyError,TypeError) as e:p.exit(2,'BLOCKED: '+str(e)+'\n')
