"""Cold recomputation of the first b3 region-body increment; no active writes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def build(snapshot,output):
    if output.exists():raise ValueError('Cold output must be NEW')
    if output.resolve().is_relative_to(snapshot.resolve()):raise ValueError('Do not overwrite baseline snapshots')
    path=snapshot/'map_regions.tga';raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!='ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c':
        raise ValueError('Exact qualified b3 region bytes required; no stacking')
    rows=json.loads((snapshot/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    image=np.array(Image.open(path).convert('RGB'));mask=np.all(image==rows[429]['rgb'],axis=2)
    # Town is black, so the producer joins its carrier with the explicit pin.
    mask[1239,3738]=True;comp,n=ndi.label(mask);town=comp[1239,3738]
    satellite=(comp>0)&(comp!=town)
    if n!=2 or int(satellite.sum())!=1902:raise ValueError('Unexpected source Taif body topology')
    image[satellite]=rows[920]['rgb'];output.mkdir(parents=True)
    Image.fromarray(image).save(output/'map_regions.tga',compression=None)
    Image.fromarray(image).save(output/'map_regions.native.png')
    cw=(snapshot/'CURRENT-REGION-CROSSWALK.json').read_bytes()
    for name,old,new in [('Taif_Province',5782,3880),('Inapha_Province',6097,7999)]:
        pat=rb'("region": "'+name.encode()+rb'"[\s\S]*?"candidate_tiles": )'+str(old).encode()+rb'\b'
        cw,hits=re.subn(pat,lambda m:m[1]+str(new).encode(),cw)
        if hits!=1:raise ValueError('Unexpected baseline area token')
    (output/'CURRENT-REGION-CROSSWALK.json').write_bytes(cw)
    return {'status':'BUILT','changed_pixels':1902,'output':str(output)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline-snapshot',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(build(a.baseline_snapshot.resolve(),a.output.resolve()),indent=2))
