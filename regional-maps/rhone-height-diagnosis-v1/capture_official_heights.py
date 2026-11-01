"""Read three documented Swiss public point-height queries into a NEW receipt."""
import argparse
import concurrent.futures
import datetime
import hashlib
import json
from pathlib import Path
import urllib.parse
import urllib.request

import numpy as np
from pyproj import Proj,Transformer

HERE=Path(__file__).resolve().parent


def capture(root,output):
    if output.exists():raise ValueError('Refuse to replace existing reference evidence')
    config=json.loads((root/'regional-maps/old-world-physical-v1/inputs/projection.json').read_text(encoding='utf-8'))
    projection=Proj(config['proj_string']);step=config['metres_per_projected_pixel'];left,top=config['projected_top_left_edge']
    to_lv95=Transformer.from_crs('EPSG:4326','EPSG:2056',always_xy=True)
    with np.load(root/'regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/projected-reference.npz',allow_pickle=False) as z:
        segments=z['region_centre_microtiles'].astype(float)/1e6
    vec=segments[:,1]-segments[:,0];point=np.array([2974.,693.])
    alpha=np.clip(np.sum((point-segments[:,0])*vec,axis=1)/np.sum(vec*vec,axis=1),0,1)
    near=segments[:,0]+alpha[:,None]*vec;closest=near[np.argmin(np.sum((point-near)**2,axis=1))]
    points=[('lower_native_centre',[2975.,693.]),('higher_native_centre',[2974.,693.]),
            ('nearest_frozen_Swiss_curve_to_higher_centre',closest.tolist())]
    def fetch(item):
        name,(x,y)=item
        lon,lat=projection(left+(x+.5)*step,top-(y+.5)*step,inverse=True)
        east,north=to_lv95.transform(lon,lat)
        params={'easting':f'{east:.3f}','northing':f'{north:.3f}','sr':'2056'}
        url='https://api3.geo.admin.ch/rest/services/height?'+urllib.parse.urlencode(params)
        row={'name':name,'native_image_xy':[x,y],'wgs84_lon_lat':[lon,lat],
             'lv95_easting_northing':[east,north],'url':url,'request_coordinate_rounding_m':.001}
        try:
            request=urllib.request.Request(url,headers={'User-Agent':'DLVA-readonly-geography-evidence/1.0'})
            with urllib.request.urlopen(request,timeout=25) as response:
                raw=response.read();status=response.status
                headers={k:response.headers[k] for k in ['content-type','date','last-modified','etag'] if k in response.headers}
            height=float(json.loads(raw)['height'])
            if not np.isfinite(height):raise ValueError('Nonfinite provider height')
            row.update(status=status,height_m=height,raw_body_utf8=raw.decode('utf-8'),
                       body_sha256=hashlib.sha256(raw).hexdigest(),headers=headers)
        except Exception as e:row['error']=type(e).__name__+': '+str(e)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows=list(pool.map(fetch,points))
    receipt={'source':'Swiss federal geo.admin.ch point-height service','documentation_url':'https://docs.geo.admin.ch/access-data/get-point-height.html',
             'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'attribution':'©swisstopo',
             'method':'Documented GET height endpoint, explicit EPSG:2056 LV95; geographic transform; modern terrain observations only.',
             'vertical_datum':'Not supplied in point responses; no sub-metre cross-datum accuracy inferred',
             'source_ancestry_caution':'Independent service/retrieval, not proof of statistically independent underlying surveys versus Terrarium EU-DEM sources.',
             'measurements':rows}
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\n')
    return receipt


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(capture(a.source.resolve(),a.output.resolve()),indent=2))
