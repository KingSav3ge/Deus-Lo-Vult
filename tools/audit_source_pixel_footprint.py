"""Trace one source pixel's bilinear influence over pinned acquisition windows.

Reads source receipts/projection/arrays; never edits source tiles or native maps.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np


def pixel_influence(source_x, source_y, target_x, target_y):
    if source_x.shape != source_y.shape or not np.isfinite(source_x).all() or not np.isfinite(source_y).all():
        raise ValueError('Finite paired source-coordinate arrays required')
    return np.maximum(0, 1-np.abs(source_x-target_x)) * np.maximum(0, 1-np.abs(source_y-target_y))


def sample_grid(spec, config):
    from pyproj import Proj
    x0,y0,x1,y1 = spec['physical_node_box_half_open']
    if not (0 <= x0 < x1 <= config['physical_dimensions'][0] and
            0 <= y0 < y1 <= config['physical_dimensions'][1]):
        raise ValueError('Acquisition box outside physical grid')
    xx,yy = np.meshgrid(np.arange(x0,x1),np.arange(y0,y1))
    resolution = config['metres_per_projected_pixel']
    arithmetic = spec.get('sampling_coordinate_arithmetic','cropped-origin')
    if arithmetic == 'cropped-origin':
        ox,oy = config['projected_top_left_edge']
        wx,wy = ox+xx*resolution/2,oy-yy*resolution/2
    elif arithmetic == 'original-pre-crop':
        original = spec['original_sampling_projection']
        ox,oy = original['projected_top_left_edge']
        crop = config['frame_crop']['image_columns_half_open'][0]
        if (original['proj_string'] != config['proj_string'] or
                original['metres_per_projected_pixel'] != resolution or
                ox+crop*resolution != config['projected_top_left_edge'][0] or
                oy != config['projected_top_left_edge'][1]):
            raise ValueError('Original and cropped projection identities disagree')
        wx,wy = ox+((xx+2*crop)/2)*resolution,oy-(yy/2)*resolution
    else:
        raise ValueError('Unsupported acquisition arithmetic')
    longitude,latitude = Proj(config['proj_string'])(wx,wy,inverse=True)
    return xx,yy,longitude,latitude


def audit(receipt_path, projection_path, zoom, target):
    def sha(p):
        with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
    spec = json.loads(receipt_path.read_text());cfg = json.loads(projection_path.read_text())
    if sha(projection_path) != spec['projection_sha256']:
        raise ValueError('Projection hash differs from receipt')
    # The frozen first Alpine delivery uses a different numerical-array filename.
    arrays = receipt_path.parent/('alps-dem.npz' if spec.get('id') is None else 'dem.npz')
    if sha(arrays) != spec['sample_array_sha256']:
        raise ValueError('Sample arrays differ from receipt')
    xx,yy,lon,lat = sample_grid(spec,cfg)
    size = 256*2**zoom
    source_x = (lon+180)/360*size-.5
    source_y = (1-np.arcsinh(np.tan(np.deg2rad(lat)))/np.pi)/2*size-.5
    weight = pixel_influence(source_x,source_y,*target)
    rows,cols = np.nonzero(weight > 0)
    affected=[]
    with np.load(arrays,allow_pickle=False) as recorded:
        reference = recorded[f'z{zoom}']
        if reference.shape != xx.shape:
            raise ValueError('Reference shape differs from acquisition box')
        for row,col in zip(rows,cols):
            x,y=int(xx[row,col]),int(yy[row,col])
            affected.append({'node_xy':[x,y],'bilinear_weight':float(weight[row,col]),
                             'recorded_sample':float(reference[row,col]),
                             'is_region_centre_sample':bool(x%2==1 and y%2==1)})
    return {'receipt_id':spec.get('id','01-alps'), 'sample_count':int(xx.size),
            'source_zoom':zoom,'source_world_pixel_xy':target,
            'sampling_coordinate_arithmetic':spec.get('sampling_coordinate_arithmetic','cropped-origin'),
            'affected_samples':affected,'affected_sample_count':len(affected),
            'affected_region_centre_sample_count':sum(p['is_region_centre_sample'] for p in affected),
            'source_receipt_sha256':sha(receipt_path),'projection_sha256':sha(projection_path),
            'sample_array_sha256':sha(arrays),'native_files_modified':False,
            'scope':'Positive bilinear support in this receipt only. No source correction, '
                    'native policy, surveyed accuracy or global-grid completeness is inferred.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt',type=Path,required=True)
    p.add_argument('--projection',type=Path,required=True)
    p.add_argument('--zoom',type=int,required=True)
    p.add_argument('--source-pixel',type=int,nargs=2,required=True)
    args=p.parse_args()
    if not (0 <= args.zoom <= 20 and all(0 <= v < 256*2**args.zoom for v in args.source_pixel)):
        raise ValueError('Source pixel lies outside supported zoom grid')
    print(json.dumps(audit(args.receipt,args.projection,args.zoom,args.source_pixel),indent=2))
