#!/usr/bin/env python3
"""Verify candidate receipt hashes against exact input/output bytes; never normalize."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import importlib.util
_spec=importlib.util.spec_from_file_location('campaign_builder',Path(__file__).with_name('build_campaign_candidates.py'))
candidates=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(candidates)

def contained(root, relative):
    if type(relative) is not str or not relative or Path(relative).is_absolute():
        raise ValueError('invalid receipt path')
    path=(root/relative).resolve()
    if root not in path.parents or '..' in Path(relative).parts:
        raise ValueError('receipt path escapes root')
    return path

def verify(root, output, receipt=None):
    root=Path(root).resolve();output=Path(output).resolve()
    manifest=candidates.read(output,'BUILD.json')
    if receipt is not None and receipt.get('build_receipt',receipt)!=manifest:
        raise ValueError('owner receipt differs from retained BUILD.json')
    expected={f'campaign_{year}/scenario-inputs.json' for year in candidates.YEARS}
    if type(manifest.get('bundle_count')) is not int or manifest['bundle_count']!=9 or set(manifest.get('outputs',{}))!=expected:
        raise ValueError('receipt must contain exactly nine canonical outputs')
    actual={str(p.relative_to(output)) for p in output.rglob('*.json') if p!=output/'BUILD.json'}
    if actual!=expected:raise ValueError('actual output inventory differs from receipt')
    counts={}
    for label,base in [('inputs',root),('outputs',output)]:
        hashes=manifest.get(label)
        if type(hashes) is not dict or not hashes:raise ValueError('missing receipt fingerprints')
        for relative,digest in hashes.items():
            if type(digest) is not str or not re.fullmatch('[0-9a-f]{64}',digest):raise ValueError('invalid SHA256')
            path=contained(base,relative)
            if not path.is_file():raise ValueError('missing '+label+' bytes: '+relative)
            measured=hashlib.sha256(path.read_bytes()).hexdigest()
            if measured!=digest:raise ValueError(label+' byte mismatch: '+relative+' recorded='+digest+' measured='+measured)
        counts[label]=len(hashes)
    return counts

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--receipt',type=Path)
    args=parser.parse_args()
    record=candidates.read(args.receipt.parent,args.receipt.name) if args.receipt else None
    print(json.dumps(verify(args.root,args.output,record),sort_keys=True))
