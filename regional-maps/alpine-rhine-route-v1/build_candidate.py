"""Create a separate two-pixel Alpine Rhine route-only review; never edit the source."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
CHANGES=[([3005,674],[0,0,255],[0,0,0]),([3006,673],[0,0,0],[0,0,255])]


def identity(path):
    with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)


def check_source(root):
    baseline=json.loads((HERE/'inputs/baseline.json').read_text(encoding='utf-8'))
    for path,expected in list(baseline['metadata'].items())+[
            ('data/'+p,v) for p,v in baseline['native_data'].items()]:
        with (root/path).open('rb') as f:
            if f.read(48).startswith(b'version https://git-lfs.github.com/spec/v1'):
                raise ValueError('Pointer input: '+path)
        if identity(root/path)!=expected:raise ValueError('Wrong baseline/reference: '+path)
    actual={p.relative_to(root/'data').as_posix() for p in (root/'data').rglob('*') if p.is_file()}
    if actual!=set(baseline['native_data']):raise ValueError('Source native inventory differs')
    return baseline


def apply_pixels(image):
    output=image.copy()
    for (x,y),before,after in CHANGES:
        if not np.array_equal(output[y,x],before):
            raise ValueError('Wrong or already-applied native pixel: '+str((x,y)))
        output[y,x]=after
    return output


def build(root,output):
    source=check_source(root)
    if output.exists():raise ValueError('Output must not exist')
    before=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    after=apply_pixels(before)
    out=io.BytesIO();Image.fromarray(after).save(out,format='TGA',compression=None)
    output.mkdir(parents=True);(output/'candidate').mkdir()
    (output/'candidate/map_features.tga').write_bytes(out.getvalue())
    delta={'baseline_commit':source['commit'],'coordinates':'native image xy; game_y=2039-image_y',
           'changed_pixels':2,'pixels':[{'image_xy':xy,'before_RGB':old,'after_RGB':new}
                                       for xy,old,new in CHANGES]}
    (output/'changes.json').write_text(json.dumps(delta,indent=2)+'\n',encoding='utf-8',newline='\n')
    files={p.relative_to(output).as_posix():identity(p) for p in sorted(output.rglob('*')) if p.is_file()}
    manifest={'schema':'dlva-alpine-rhine-route/1','baseline_commit':source['commit'],'baseline_checkpoint':source['checkpoint'],
              'changed_native_paths':['data/world/maps/base/map_features.tga'],'files':files,
              'source_binding_sha256':identity(HERE/'inputs/baseline.json')['sha256'],
              'source_attributions':['©swisstopo','Natural Earth'],
              'terrain_modified':False,'regions_locations_ownership_modified':False,
              'native_runtime_tested':False,'promotable':False,
              'holds':['Inherited Rhône bank-grid diagnostic and native mesh interpretation remain held',
                       'Geometry uses generalized modern references, not surveyed medieval channels',
                       'No source check establishes native rendering/navigation or map readiness for locations',
                       'No F03, terrain packet or region pilot is applied; integrate only as a separately qualified successor']}
    (output/'CANDIDATE.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    return {'status':'BUILT_REVIEW_ONLY','changed_pixels':2,'files':files}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(build(a.baseline_root.resolve(),a.output.resolve()),indent=2))
