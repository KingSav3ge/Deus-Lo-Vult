"""Verify frozen study inputs and evidence; performs no native writes."""
import argparse
import json
from pathlib import Path

from diagnose_scope import HERE,identity,read,require,verify_inputs


def verify(root):
    verify_inputs(root)
    expected=read(HERE/'EVIDENCE.json')['files']
    actual={p.relative_to(HERE).as_posix():p for p in (HERE/'evidence').rglob('*') if p.is_file()}
    require(set(actual)==set(expected),'Exact published evidence inventory')
    for name,p in actual.items():require(identity(p)==expected[name],'Published evidence changed: '+name)
    return {'status':'PASS','captured_input_files':len(read(HERE/'CAPTURE-INVENTORY.json')['files']),
            'evidence_files':len(actual),'native_writes':False,'network_requests':0}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.source.resolve()),indent=2))
