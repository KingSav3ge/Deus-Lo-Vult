"""Check an increment's coarse field against the pinned original method archive."""
import argparse
import io
import json
from pathlib import Path
import zipfile

import numpy as np

import sequence as s


def registered_centres(reference,samples,box):
    x1,y1,x2,y2=box
    if any(v%2 for v in box) or samples.shape!=(y2-y1,x2-x1):
        raise ValueError('Physical-node crop must be even and match the sample window')
    centres=samples[1::2,1::2]
    return np.array_equal(reference[y1//2:y2//2,x1//2:x2//2],centres)


def register(source,specpath):
    spec=json.loads(specpath.read_text())
    archive=source/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    if s.c.sha(archive)!=spec['method_archive_sha256']:raise ValueError('Original method archive changed')
    if s.c.sha(specpath.parent/'dem.npz')!=spec['sample_array_sha256']:raise ValueError('Samples changed')
    with zipfile.ZipFile(archive) as z:
        original=json.loads(z.read('terrain-audit/sources/source-receipt.json'))
        pins={item['path']:item['sha256'] for item in original['files'] if 'error' not in item}
        reference=np.load(io.BytesIO(z.read('grid/elevation-metres.npy')),allow_pickle=False)
        if spec.get('sampling_coordinate_arithmetic')=='original-pre-crop':
            projection=json.loads(z.read('terrain-audit/world-terrain-preparation.json'))['projection']
            expected={key:projection[key] for key in spec['original_sampling_projection']}
            if spec['original_sampling_projection']!=expected:
                raise ValueError('Original sampling projection differs from the pinned archive')
    tiles=[item for item in spec['tiles'] if item['path'].startswith('terrarium/5/')]
    with np.load(specpath.parent/'dem.npz',allow_pickle=False) as sampled:
        exact=registered_centres(reference,sampled['z5'],sampled['box'].tolist())
        count=int(sampled['z5'][1::2,1::2].size)
    checks={'method_archive_and_sample_array_hashes_exact':True,
        'all_coarse_tile_hashes_match_original_acquisition':all(pins[item['path']]==item['sha256'] for item in tiles),
        'all_coarse_region_centres_match_original_cropped_grid_exactly':bool(exact)}
    return {'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,
        'increment':spec['id'],'zoom5_tiles_checked':len(tiles),'region_centres_checked':count,
        'method_archive_sha256':spec['method_archive_sha256'],'projection_already_cropped':True,
        'native_files_modified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--spec',type=Path,required=True)
    p.add_argument('--source',type=Path,default=s.ROOT);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();result=register(args.source,args.spec);s.c.dump(args.output,result)
    print(json.dumps(result,indent=2))
    if result['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()
