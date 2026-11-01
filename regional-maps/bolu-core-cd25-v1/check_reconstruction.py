"""Read-only candidate physical screen, then exact baseline's existing map chain.

Only the physical auditor's region read is routed to the isolated candidate.
No sandbox native tree, symlink, active data write or cache is created.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

import verify_candidate


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


class CandidateBase:
    def __init__(self,root,candidate):self.root,self.candidate=root,candidate
    def __truediv__(self,name):
        return self.candidate if str(name)=='map_regions.tga' else self.root/'data/world/maps/base'/name


class PhysicalReadView:
    def __init__(self,root,candidate):self.root,self.candidate=root,candidate
    def __truediv__(self,name):
        return CandidateBase(self.root,self.candidate) if str(name)=='data/world/maps/base' else self.root/name


def check(root,delivery):
    candidate=verify_candidate.verify(root,delivery)
    physical=load(root/'tools/audit_physical_refinement.py','bolu_physical_auditor')
    result=physical.audit(PhysicalReadView(root,delivery/'candidate/map_regions.tga'))
    if result['status']!='PASS':raise ValueError('Candidate static physical screen failed')
    if result['physical_input_sha256']['map_regions.tga']!=candidate['candidate_native_sha256']:
        raise ValueError('Physical auditor did not read actual isolated candidate')
    # The consumer above independently restored exact cd25 TGA/crosswalk bytes.
    # Replay the ORIGINAL chain on that exact unchanged source, not a receipt
    # pretending the region candidate belongs to the old amendment chain.
    sys.path.insert(0,str(root/'tools'))
    runtime=load(root/'tools/verify_runtime_map.py','bolu_existing_map_chain')
    chain=runtime.verify(root)
    if chain['status']!='PASS':raise ValueError('Selected baseline reconstruction failed')
    return {'status':'PASS','baseline_commit':candidate['baseline_commit'],
        'candidate_physical':result,'exact_current_source_reconstruction':chain,
        'candidate_raw_reversal_verified_first':True,'active_native_writes':False,
        'native_compilation_or_gameplay_tested':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',required=True,type=Path);p.add_argument('--delivery',required=True,type=Path)
    a=p.parse_args();print(json.dumps(check(a.baseline_root.resolve(),a.delivery.resolve()),indent=2))
