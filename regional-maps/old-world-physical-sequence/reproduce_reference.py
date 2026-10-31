"""Verify source tiles and reproduce every sample for a named increment."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

import sequence as s
from sampling_grid import sampling_coordinates
sys.path.insert(0,str(s.V1))
from reproduce_reference import Sampler, fetch


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--spec',type=Path,required=True);p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();spec=json.loads(args.spec.read_text())
    with ThreadPoolExecutor(max_workers=8) as pool:
        paths=list(pool.map(lambda item:fetch(args.cache,item),spec['tiles']))
    config=json.loads((s.V1/'inputs/projection.json').read_text())
    lon,lat=sampling_coordinates(spec,config)
    checks={}
    with np.load(args.spec.parent/'dem.npz',allow_pickle=False) as expected:
        for zoom in [5,7,8]:
            checks[f'zoom{zoom}_all_samples_exact']=np.array_equal(Sampler(args.cache,zoom).sample(lon,lat),expected[f'z{zoom}'])
    result={'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,
        'increment':spec['id'],'tile_files_SHA256_and_RGB_verified':len(paths),
        'samples_per_zoom':int(lon.size),'native_files_modified':False,
        'limit':'Same provider hierarchy; reproduction does not establish independent surveyed accuracy.'}
    s.c.dump(args.output,result);print(json.dumps(result,indent=2))
    if result['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()
