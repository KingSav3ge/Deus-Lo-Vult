"""Write exact accepted three-file preimages into a NEW folder; never install."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

import greenland_surface as g
from verify_greenland_surface import ARRAYS, restored_bytes, verify


def rollback(baseline,candidate,packet,evidence,output):
    baseline,candidate,packet,evidence,output=map(lambda p:Path(p).resolve(),(baseline,candidate,packet,evidence,output))
    if output.exists() or any(output.is_relative_to(p) for p in [baseline,candidate,packet]):
        raise ValueError('Rollback output must be NEW and outside all source inputs')
    review=verify(baseline,candidate,packet,evidence,raw_reference=False)
    build=g.read(packet/'BASELINE-CURRENT-BUILD.json');m=g.scope(baseline)
    arrays={n:np.load(evidence/(n+'.npy'),allow_pickle=False) for n in ARRAYS}
    outputs={}
    for name in g.NAMES:
        raw=restored_bytes(candidate,name,arrays,m)
        expected=build['native_data']['world/maps/base/'+name]
        if len(raw)!=expected['bytes'] or hashlib.sha256(raw).hexdigest()!=expected['sha256']:
            raise ValueError('Rollback preimage differs from accepted native bytes: '+name)
        p=output/g.NATIVE/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        outputs[name]=g.identity(p)
    return {'status':'EXACT_ACCEPTED_PREIMAGES_WRITTEN_NOT_INSTALLED','baseline_commit':g.BASELINE,
            'outputs':outputs,'candidate_scope_checks':len(review['checks']),'raw_reference_replay':'Not repeated by rollback; full verifier is a separate required command.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ['baseline','candidate','packet','evidence','output']:p.add_argument('--'+flag,required=True,type=Path)
    a=p.parse_args();print(json.dumps(rollback(a.baseline,a.candidate,a.packet,a.evidence,a.output),indent=2))
