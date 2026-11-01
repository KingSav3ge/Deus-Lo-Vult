"""Exact local input/output inventories and fresh bounded raw replay."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from diagnose_local import diagnose,HERE
from geo import identity
sys.path.insert(0,str(HERE.parent/'tigris-benchmark-v1'))
from verify_evidence import compare_json


def verify(root,evidence):
    inputs=json.loads((HERE/'INPUTS.json').read_text(encoding='utf-8'))
    actual={p.relative_to(HERE/'inputs').as_posix():identity(p) for p in (HERE/'inputs').rglob('*') if p.is_file()}
    if actual!=inputs['files']:raise ValueError('Local source/reference inventory mismatch')
    for name,expected in inputs['root_bindings'].items():
        if identity(root/name)!=expected:raise ValueError('Bound source changed: '+name)
    report,arrays=diagnose(root)
    inv=json.loads((evidence/'OUTPUTS.json').read_text(encoding='utf-8'))
    expected={'LOCAL-DIAGNOSIS.json','nodes.npy','source_support_pixels.npy','quality_corners.npy'}
    if set(inv)!=expected:raise ValueError('Local output inventory incomplete/unexpected')
    actual={p.name:identity(p) for p in evidence.iterdir() if p.is_file() and p.name!='OUTPUTS.json'}
    if inv!=actual:raise ValueError('Local output hashes differ')
    compare_json(json.loads((evidence/'LOCAL-DIAGNOSIS.json').read_text(encoding='utf-8')),report)
    for name,a in arrays.items():
        saved=np.load(evidence/(name+'.npy'),allow_pickle=False)
        if a.shape!=saved.shape or not np.allclose(a,saved,rtol=0,atol=1e-5):raise ValueError('Local array raw replay mismatch')
    if report['status']!='PASS':raise ValueError('Local diagnostic checks fail')
    return {'status':'PASS','source_checks':len(report['checks']),'nodes':441,'input_files':len(inputs['files']),
            'raw_outputs':len(inv),'root_bindings':len(inputs['root_bindings']),
            'native_correction_justified':False,'native_files_changed':0,'external_review':False}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True)
    a=p.parse_args();print(json.dumps(verify(a.baseline.resolve(),a.evidence.resolve()),indent=2))
