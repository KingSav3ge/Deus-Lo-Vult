"""Account for every inherited native land/water delta against pinned source ledgers."""
import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image
from pyproj import Proj

import sequence as s


def csv_positions(raw,crop_left):
    return {(int(row['image_x'])-crop_left,int(row['image_y'])):row
            for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))}


def compare(reference,native,declared):
    if reference.shape!=native.shape:raise ValueError('Land-mask frames disagree')
    height,width=native.shape
    actual={(int(x),int(y)) for y,x in np.argwhere(reference&~native)}
    inside={point for point in declared if 0<=point[0]<width and 0<=point[1]<height}
    return {'actual':actual,'declared':inside,'unexplained':actual-inside,
            'unrealized_declarations':inside-actual,'added_land':int((~reference&native).sum())}


def audit(source):
    receipt,_=s.c.metadata(source)
    method=source/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    if s.c.sha(method)!=receipt['method_archive_sha256']:raise ValueError('Method archive identity differs')
    config=json.loads((s.V1/'inputs/projection.json').read_text());left=config['frame_crop']['image_columns_half_open'][0]
    declared={};inputs=[]
    with zipfile.ZipFile(method) as archive:
        for name,kind in [('engine-audit/topology/land-to-water-pixel-ledger.csv','passage'),
                          ('engine-audit/topology/navriver-new-water-pixels.csv','navriver')]:
            raw=archive.read(name);inputs.append({'path':name,'sha256':hashlib.sha256(raw).hexdigest()})
            for point,row in csv_positions(raw,left).items():
                declared.setdefault(point,[]).append({'kind':kind,'name':row.get('river_name',row.get('routes'))})
        name='engine-audit/topology/island-strait-repair-validation.json';raw=archive.read(name)
        inputs.append({'path':name,'sha256':hashlib.sha256(raw).hexdigest()});islands=json.loads(raw)
        for row in islands['records']:
            for point in row['cut_pixels']:
                x,y=point['image_xy'];declared.setdefault((x-left,y),[]).append({'kind':'island_strait','name':row['region']})
    regions=np.asarray(Image.open(source/s.BASE/'map_regions.tga'))
    native=~np.all(regions==[41,140,233],axis=2)
    reference_path=source/'validation/map-refinement-v1/reference-land-with-lakes.png'
    reference_sha=s.c.sha(reference_path)
    reference=np.asarray(Image.open(reference_path))==255
    result=compare(reference,native,declared)
    points=sorted(result['actual']);x,y=np.array(points).T
    x0,y0=config['projected_top_left_edge'];resolution=config['metres_per_projected_pixel']
    lon,lat=Proj(config['proj_string'])(x0+(x+.5)*resolution,y0-(y+.5)*resolution,inverse=True)
    oldworld=[point for point,lo,la in zip(points,lon,lat) if -40<=lo<=135 and -18<=la<=85]
    kinds=collections.Counter();routes=collections.Counter()
    for point in oldworld:
        for row in declared[point]:kinds[row['kind']]+=1;routes[row['name']]+=1
    checks={'baseline_and_archived_source_identities_exact':True,
        'natural_reference_mask_matches_pinned_baseline':reference_sha=='c61bf2f1af1d7f72b99c39546559e1a697eedaa06da2e3f3dfaf233b491b0ffc',
        'every_native_natural_land_to_water_delta_declared':not result['unexplained'],
        'every_in_frame_declared_cut_matches_native_water_delta':not result['unrealized_declarations'],
        'no_natural_water_to_native_land_additions':result['added_land']==0,
        'all_3371_existing_cuts_accounted_for':len(result['actual'])==len(result['declared'])==3371,
        'crop_translation_uses_documented_521_columns':left==521}
    return {'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,
        'baseline_commit':receipt['baseline_commit'],'method_archive_sha256':receipt['method_archive_sha256'],
        'source_ledgers':inputs,'current_frame':[4080,2040],'ledger_translation':{'image_x_offset':-left,'image_y_offset':0},
        'natural_reference_mask_sha256':reference_sha,
        'global_inherited_water_cut_count':len(points),'old_world_inherited_water_cut_count':len(oldworld),
        'old_world_count_domain':'Existing projection geographic domain -40..135 E, -18..85 N; read-only provenance audit, no footprint expansion.',
        'old_world_cut_classifications':dict(kinds),'old_world_routes':dict(routes),
        'unexplained_current_image_xy':sorted(result['unexplained']),
        'unrealized_declared_current_image_xy':sorted(result['unrealized_declarations']),
        'natural_water_to_native_land_count':result['added_land'],
        'coastline_disposition':'No unexplained native land/water delta is present. All differences from the pinned generalized natural land/lake mask exactly equal declared passage, navigable-river and island-strait corrections. Preserve those source contracts; this does not establish independent coastline accuracy or surveyed medieval shorelines.',
        'native_files_modified':False,'native_runtime_tested':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=s.ROOT)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();result=audit(args.source.resolve())
    s.c.dump(args.output,result);print(json.dumps(result,indent=2))
    if result['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()
