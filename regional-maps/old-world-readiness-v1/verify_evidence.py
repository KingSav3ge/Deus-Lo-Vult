"""Read-only frozen source/input/evidence inventory check."""
import argparse
import json
from pathlib import Path
from audit_readiness import HERE,ident,read,require


def verify(root):
    spec=read(HERE/'EVIDENCE.json')
    actual={p.relative_to(HERE).as_posix():p for folder in ['inputs','evidence']
            for p in (HERE/folder).rglob('*') if p.is_file()}
    require(set(actual)==set(spec['files']),'Exact frozen study inventory')
    for name,p in actual.items():require(ident(p)==spec['files'][name],'Frozen study input/evidence changed: '+name)
    binding=read(HERE/'inputs/binding.json')
    for name,value in binding['files'].items():require(ident(root/name)==value,'Bound active/reference input changed: '+name)
    return {'status':'PASS','frozen_study_files':len(actual),'bound_source_files':len(binding['files']),
            'network_requests':0,'native_writes':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.source.resolve()),indent=2))
