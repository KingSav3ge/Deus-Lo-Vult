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

def required_inputs(root):
    """Independent source contract: fixed context, nine scenarios, catalogue globs,
    and the complete research packet inventory validated by reciprocal joins.
    Never derive requirements or their count from a BUILD/owner receipt.
    """
    root=Path(root).resolve()
    fixed={'config/campaign-bookmarks.json','CURRENT-REGION-CROSSWALK.json',
           'historical-registry/faction-registry.json',candidates.NATIVE,
           candidates.OVERLAY+'descr_strat.txt',candidates.OVERLAY+'descr_events.txt',
           'tools/build_campaign_candidates.py',
           'campaigns/events/catalogue.json','campaigns/events/sources.json'}
    fixed|={f'campaigns/scenarios/campaign_{year}.json' for year in candidates.YEARS}
    fixed|={f'campaigns/scenarios/campaign_{year}.json' for year in candidates.SUPERSEDED}
    if (root/'config/campaign-calendar.json').exists():
        fixed|={'config/campaign-calendar.json','tools/campaign_calendar.py'}
    for relative in fixed:
        if not contained(root,relative).is_file():raise ValueError('missing inputs bytes: '+relative)
    try:
        candidates.load_validate(root)
    except OSError as error:
        raise ValueError('missing required source input') from error
    # Validation above checks unique packet IDs and all reciprocal scenario joins:
    # removing a research file cannot silently reduce this expected inventory.
    research={p.relative_to(root).as_posix() for p in (root/'campaigns/research').glob('*.json')}
    catalogues={p.relative_to(root).as_posix() for p in (root/'campaigns/events').glob('*.json')}
    scenarios={p.relative_to(root).as_posix() for p in (root/'campaigns/scenarios').glob('*.json')}
    return fixed|research|catalogues|scenarios

def verify(root, output, receipt=None):
    root=Path(root).resolve();output=Path(output).resolve()
    manifest=candidates.read(output,'BUILD.json')
    if receipt is not None and receipt.get('build_receipt',receipt)!=manifest:
        raise ValueError('owner receipt differs from retained BUILD.json')
    expected={f'campaign_{year}/scenario-inputs.json' for year in candidates.YEARS}
    if type(manifest.get('bundle_count')) is not int or manifest['bundle_count']!=9 or set(manifest.get('outputs',{}))!=expected:
        raise ValueError('receipt must contain exactly nine canonical outputs')
    actual={p.relative_to(output).as_posix() for p in output.rglob('*.json') if p!=output/'BUILD.json'}
    if actual!=expected:raise ValueError('actual output inventory differs from receipt')
    inputs=manifest.get('inputs')
    if type(inputs) is not dict:raise ValueError('missing input fingerprints')
    for relative in inputs:contained(root,relative)
    required=required_inputs(root)
    _,policy=candidates.load_calendar(root)
    if manifest.get('calendar_contract') != policy:
        raise ValueError('calendar contract differs from selected source policy')
    if len(inputs)!=len(required) or set(inputs)!=required:
        raise ValueError('input inventory differs from required source contract: expected='+str(len(required))+' actual='+str(len(inputs))+' missing='+repr(sorted(required-set(inputs)))+' unexpected='+repr(sorted(set(inputs)-required)))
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
