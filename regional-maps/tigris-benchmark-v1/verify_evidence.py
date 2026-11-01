"""Strict supplied-evidence inventory plus fresh raw-source regional replay."""
import argparse
import json
from pathlib import Path
import numpy as np
from benchmark import measure
from geo import identity

CORE={'BENCHMARK.json','COLUMNS.json','nodes.npy','hydronodes.npy','documented_water_cells.npy',
      'profile_35_5.npy','profile_34_5.npy','profile_33_5.npy','NE50_curve.npy','NE10_curve.npy'}


def compare_json(expected,actual,path='root'):
    if type(expected) is not type(actual): raise ValueError('JSON type mismatch: '+path)
    if isinstance(expected,dict):
        if expected.keys()!=actual.keys():raise ValueError('JSON key mismatch: '+path)
        for k in expected:compare_json(expected[k],actual[k],path+'.'+k)
    elif isinstance(expected,list):
        if len(expected)!=len(actual):raise ValueError('JSON list mismatch: '+path)
        for i,(a,b) in enumerate(zip(expected,actual)):compare_json(a,b,path+f'[{i}]')
    elif isinstance(expected,float):
        if not np.isclose(expected,actual,rtol=0,atol=1e-5):raise ValueError('Numeric mismatch: '+path)
    elif expected!=actual:raise ValueError('JSON value mismatch: '+path)


def verify(source,evidence):
    inventory=json.loads((evidence/'OUTPUTS.json').read_text(encoding='utf-8'))
    allowed=CORE|{'REGIONAL-COMPARISON.png','TRANSVERSE-PROFILES.png'}
    if not CORE<=inventory.keys() or not inventory.keys()<=allowed:
        raise ValueError('Strict output inventory incomplete or unexpected')
    if any('\\' in k or '/' in k for k in inventory):raise ValueError('Expected fixed POSIX basename keys')
    actual={p.name:identity(p) for p in evidence.iterdir() if p.is_file() and p.name!='OUTPUTS.json'}
    if inventory!=actual:raise ValueError('Evidence bytes/inventory mismatch')
    report,arrays,columns=measure(source)
    compare_json(json.loads((evidence/'BENCHMARK.json').read_text(encoding='utf-8')),report)
    compare_json(json.loads((evidence/'COLUMNS.json').read_text(encoding='utf-8')),columns)
    for name,array in arrays.items():
        saved=np.load(evidence/(name+'.npy'),allow_pickle=False)
        if saved.shape!=array.shape or not np.allclose(saved,array,rtol=0,atol=1e-5):
            raise ValueError('Raw-source array replay mismatch: '+name)
    if report['status']!='PASS':raise ValueError('Source benchmark checks fail')
    return {'status':'PASS','supplied_output_inventory_files':len(inventory),
            'fresh_raw_source_checks':len(report['checks']),'arrays_replayed':len(arrays),
            'baseline':report['baseline_commit'],'native_or_geographic_acceptance':False,
            'tolerance':'1e-5 absolute in coordinate/source-metre float comparisons; counts/types/keys exact',
            'PNG_policy':'Supplied byte hashes verified; cold cross-version encoded PNG identity not asserted.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
    print(json.dumps(verify(a.baseline.resolve(),a.evidence.resolve()),indent=2))
