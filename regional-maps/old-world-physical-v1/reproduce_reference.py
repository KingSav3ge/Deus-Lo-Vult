"""Reproduce pinned DEM samples from public tile bytes without changing map data."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import urllib.request

import numpy as np
from PIL import Image

from candidate import HERE, coordinates, dump, sha


def fetch(cache, item):
    path = cache / item['path']
    if not path.exists():
        request = urllib.request.Request(item['url'], headers={
            'User-Agent':'DLVA-Alpine-reference-reproduction/1.0', 'Accept-Encoding':'identity'})
        with urllib.request.urlopen(request, timeout=45) as response:
            data = response.read()
        if len(data) != item['bytes'] or hashlib.sha256(data).hexdigest() != item['sha256']:
            raise ValueError('Public tile changed; retain the pinned samples and report source drift: '+item['path'])
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    if sha(path) != item['sha256']:
        raise ValueError('Cached tile differs from its pinned hash: '+item['path'])
    with Image.open(path) as image:
        image.load()
        if image.size != (256,256) or image.mode != 'RGB':
            raise ValueError('Invalid Terrarium tile: '+item['path'])
    return item['path']


class Sampler:
    def __init__(self, cache, zoom):
        self.cache, self.zoom = cache, zoom
        self.size = 256*2**zoom

    @lru_cache(maxsize=165)
    def tile(self,x,y):
        with Image.open(self.cache/f'terrarium/{self.zoom}/{x}/{y}.png') as image:
            a=np.asarray(image,dtype='float32')
        return a[...,0]*256 + a[...,1] + a[...,2]/256 - 32768

    def pixels(self,x,y):
        result=np.empty(x.shape,dtype='float32')
        keys=(y//256)*2**self.zoom+x//256
        for key in np.unique(keys):
            take=keys==key
            result[take]=self.tile(int(key%2**self.zoom),int(key//2**self.zoom))[y[take]%256,x[take]%256]
        return result

    def sample(self,lon,lat):
        x=(lon+180)/360*self.size-.5
        y=(1-np.arcsinh(np.tan(np.deg2rad(lat)))/np.pi)/2*self.size-.5
        ix,iy=np.floor(x).astype('int64'),np.floor(y).astype('int64')
        fx,fy=x-ix,y-iy
        return (self.pixels(ix,iy)*(1-fx)*(1-fy)
            +self.pixels(ix+1,iy)*fx*(1-fy)
            +self.pixels(ix,iy+1)*(1-fx)*fy
            +self.pixels(ix+1,iy+1)*fx*fy).astype('float32')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    receipt=json.loads((HERE/'inputs/sources.json').read_text())
    with ThreadPoolExecutor(max_workers=8) as pool:
        paths=list(pool.map(lambda item:fetch(args.cache,item),receipt['tiles']))
    config=json.loads((HERE/'inputs/projection.json').read_text())
    lon,lat=coordinates(config,receipt['physical_node_box_half_open'])
    checks={}
    with np.load(HERE/'inputs/alps-dem.npz',allow_pickle=False) as expected:
        for zoom in (5,7,8):
            array=Sampler(args.cache,zoom).sample(lon,lat)
            checks[f'zoom{zoom}_decoded_bilinear_samples_exact']=np.array_equal(array,expected[f'z{zoom}'])
    result={'status':'PASS' if all(checks.values()) else 'FAIL', 'checks':checks,
            'tile_files_SHA256_and_RGB_verified':len(paths),
            'samples_per_zoom':int(lon.size),'native_files_modified':False,
            'scope':'Reproducibility and resolution agreement within the same provider hierarchy; not independent surveyed accuracy.'}
    dump(args.output,result);print(json.dumps(result,indent=2))
    if result['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':
    main()
