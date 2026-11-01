"""Recompute the approved district proposal from unchanged b3 physical layers.

This is an editing-district model, not a historical frontier reconstruction.
No radius, target area or compactness score is fitted. The old radius probe was
rejected. Outputs must be new and never point into active data.
"""
import argparse
import heapq
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from pyproj import Geod, Transformer
from scipy import ndimage as ndi

BOX = (3380, 775, 3470, 845)
RES = 5146.083829366276
EDGE = (-9669491.515379231, 8491941.965677958)
CRS = '+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over'


def district(root, baseline_image, rows, protection):
    x0,y0,x1,y1=BOX
    image=baseline_image[y0:y1,x0:x1]
    code=image.astype('uint32')@np.array([65536,256,1],dtype='uint32')
    lut=np.zeros(16777216,dtype='uint16')
    for r in rows:lut[int(np.dot(r['rgb'],[65536,256,1]))]=r['index']
    labels=lut[code]
    controls=[]
    for r in rows:
        pins=[('preserved_test_town',r['city_game_xy'])] if r['city_game_xy'] else []
        pins += [('preserved_test_port',p) for p in r['ports_game_xy']]
        for kind,(x,gy) in pins:
            y=2039-gy
            if x0<=x<x1 and y0<=y<y1:
                controls.append({'id':r['index'],'kind':kind,'xy':[x,y]})
                labels[y-y0,x-x0]=r['index']
    controls.append({'id':756,'kind':'geographic_Bolu_core','xy':[3420,804]})
    hpath=root/'data/world/maps/base/map_heights.hgt'
    with hpath.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
    if (w,h)!=(8161,4081):raise ValueError('Unexpected physical-node frame')
    signed=np.memmap(hpath,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1]
    height=np.asarray(signed[2*y0+1:2*y1:2,2*x0+1:2*x1:2],dtype=float)
    rough=np.asarray(Image.open(root/'data/world/maps/base/map_roughness.tga').convert('RGB'))[2*y0:2*y1,2*x0:2*x1,0]
    rough=rough.reshape(y1-y0,2,x1-x0,2).mean(axis=(1,3))
    ground=np.asarray(Image.open(root/'data/world/maps/base/map_ground_types.tga').convert('RGB'))[2*y0+1:2*y1:2,2*x0+1:2*x1:2]
    water_ground=np.zeros(labels.shape,dtype=bool)
    for color in [(64,0,0),(128,0,0),(196,0,0),(0,0,64)]:water_ground|=np.all(ground==color,axis=2)
    land=(labels>0)&np.isfinite(height)&(height>0)&~water_ground
    # Water is already excluded by the region palette. Explicit local barrier
    # exclusion preserves the independently evidenced physical access contract.
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))[y0:y1,x0:x1]!=0
    land &= ~barrier
    inv=Transformer.from_crs(CRS,'EPSG:4326',always_xy=True,force_over=True)
    xx,yy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1))
    lon,lat=inv.transform(EDGE[0]+(xx+.5)*RES,EDGE[1]-(yy+.5)*RES)
    geod=Geod(ellps='WGS84');H,W=labels.shape
    east=geod.inv(lon[:,:-1],lat[:,:-1],lon[:,1:],lat[:,1:])[2]/1000
    south=geod.inv(lon[:-1],lat[:-1],lon[1:],lat[1:])[2]/1000
    east*=1+(np.abs(height[:,:-1]-height[:,1:])/400)**2+(rough[:,:-1]+rough[:,1:])/94
    south*=1+(np.abs(height[:-1]-height[1:])/400)**2+(rough[:-1]+rough[1:])/94
    distances=[]
    for control in controls:
        sx,sy=control['xy'];sx-=x0;sy-=y0
        dist=np.full((H,W),np.inf);dist[sy,sx]=0.;q=[(0.,sy,sx)]
        while q:
            cost,y,x=heapq.heappop(q)
            if cost!=dist[y,x]:continue
            for ny,nx,step in [(y,x-1,east[y,x-1] if x else 0),
                               (y,x+1,east[y,x] if x+1<W else 0),
                               (y-1,x,south[y-1,x] if y else 0),
                               (y+1,x,south[y,x] if y+1<H else 0)]:
                if 0<=ny<H and 0<=nx<W and land[ny,nx] and cost+step<dist[ny,nx]:
                    dist[ny,nx]=cost+step;heapq.heappush(q,(cost+step,ny,nx))
        distances.append(dist)
    winner=np.array([c['id'] for c in controls],dtype='uint16')[np.argmin(distances,axis=0)]
    valid=np.isfinite(np.min(distances,axis=0));p=protection[y0:y1,x0:x1]
    mutate=valid&~p&(((labels==347)&(winner==756))|((labels==756)&(winner!=756)))
    proposed=labels.copy();proposed[mutate]=winner[mutate]
    # The completed district separates the inherited coastal fixture. Preserve
    # its white marker and associate that entire body with adjacent coastal Tios,
    # as Ian explicitly selected, instead of retaining an artificial corridor.
    comp,n=ndi.label(proposed==347);coastal=comp==comp[790-y0,3417-x0]
    if comp[790-y0,3417-x0]==0 or n!=2 or int(coastal.sum())!=154:
        raise ValueError('Unexpected coastal fixture component')
    proposed[coastal]=822
    return proposed,controls,mutate,coastal


def build(root,output):
    if output.exists():raise ValueError('Output must be NEW')
    if output.resolve().is_relative_to((root/'data').resolve()):raise ValueError('No active native output')
    source=root/'validation/old-world-map-v1/baseline/map_regions.tga'
    rows=json.loads((source.parent/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    image=np.array(Image.open(source).convert('RGB'))
    feature=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    marker=np.all(image==0,axis=2)|np.all(image==255,axis=2)
    water=np.all(image==[41,140,233],axis=2)
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    protection=ndi.maximum_filter(marker,size=3)|ndi.maximum_filter(np.any(feature!=0,axis=2),size=3)|ndi.maximum_filter(water,size=5)|barrier
    proposed,controls,district_change,coast=district(root,image,rows,protection)
    x0,y0,x1,y1=BOX;view=image[y0:y1,x0:x1];old=view.copy()
    for r in rows:
        mask=(proposed==r['index'])&~marker[y0:y1,x0:x1]
        view[mask]=r['rgb']
    output.mkdir(parents=True);Image.fromarray(image).save(output/'map_regions.tga',compression=None)
    np.save(output/'district-labels.npy',proposed,allow_pickle=False)
    report={'box':list(BOX),'controls':controls,'terrain_model_cells':int(district_change.sum()),
            'coastal_component_including_unchanged_port':int(coast.sum()),
            'changed_color_pixels':int(np.any(old!=view,axis=2).sum()),
            'port_association':{'image_xy':[3417,790],'game_xy':[3417,1249],'before':347,'after':822},
            'historical_frontier_or_final_location':False}
    (output/'MODEL.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(build(a.root.resolve(),a.output.resolve()),indent=2))
