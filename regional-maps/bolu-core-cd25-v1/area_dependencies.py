"""Bounded river, shore, relief-rule and date-scope diagnostics; no raster edits."""
import io
import json

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from area_support import RES, region_xy, ll_for_nodes, clip_segment, segment_intersection

FOCUS = {'Bolu':[3414,796,3432,812], 'Heraclea_port':[3408,786,3423,798]}


def save(path, value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')


def bounds(box):
    x0,y0,x1,y1=box
    lon,lat=ll_for_nodes(2*np.array([x0,x1,x1,x0]),2*np.array([y0,y0,y1,y1]))
    return [float(min(lon)),float(min(lat)),float(max(lon)),float(max(lat))]


def complete(root,out,report,regions,ground,rough,signed,local,archive,source_dem):
    report['coordinate_convention']={'projection':'Robinson lon0=-60, spherical R6371008.8',
        'projected_pitch_m':RES,'region_centres':'x_edge+(x+0.5)*pitch; y_edge-(y+0.5)*pitch',
        'height_centre_indices':'[2*y+1,2*x+1]', 'origin':'image top-left; image_y=2039-game_y',
        'bounds_geographic_meaning':'Corner envelope of sheared inverse projection; not a rectangular geographic acceptance domain'}
    for row in report['window_checks'].values():
        row['geographic_corner_envelope_lonlat']=bounds(row['box'])
    # Fine shoreline context is NOT a new accepted shoreline.
    water=np.load(out/'land-water.npy',allow_pickle=False)
    fine=np.load(out/'land-fine-land.npy',allow_pickle=False)
    to_opposite=np.where(water,ndi.distance_transform_edt(water),ndi.distance_transform_edt(~water))
    focus={}
    for name,box in FOCUS.items():
        x0,y0,x1,y1=box;sy=slice(y0-775,y1-775);sx=slice(x0-3398,x1-3398)
        diff=fine[sy,sx]!=(~water[sy,sx]);yy,xx=np.where(diff)
        focus[name]={'box':box,'geographic_corner_envelope_lonlat':bounds(box),
            'land_cells':int((~water[sy,sx]).sum()),'water_cells':int(water[sy,sx].sum()),
            'fine_coast_difference_cells':[[int(x+x0),int(y+y0)] for y,x in zip(yy,xx)],
            'fine_difference_max_distance_to_opposite_native_cell_tiles':float(to_opposite[sy,sx][diff].max()) if diff.any() else 0.,
            'disposition':'coarse physical site proposals only; exact identity/coordinates and engine access not finalized'}
    report['local_focus']=focus

    # Replay the existing uniform roughness rule using the frozen centre DEM.
    # This is source consistency, not an independent elevation survey or a
    # claim that HGT was upscaled from the centre array.
    land=np.load(io.BytesIO(archive.read('grid/land.npy')),allow_pickle=False)
    roughness={}
    boxes={k:v['box'] for k,v in report['window_checks'].items()}|FOCUS
    for name,box in boxes.items():
        x0,y0,x1,y1=box;m=4;a,b,c,d=x0-m,y0-m,x1+m,y1+m
        l=land[b:d,a:c];z=np.maximum(np.asarray(source_dem[b:d,a:c],dtype='float32'),0)
        low=ndi.minimum_filter(np.where(l,z,np.inf),size=5,mode='nearest')
        high=ndi.maximum_filter(np.where(l,z,-np.inf),size=5,mode='nearest')
        relief=np.where(l,np.maximum(0,high-low),0).astype('float32');relief[~np.isfinite(relief)]=0
        raw=np.clip(relief/40.,0,47).astype('float32');raw[~l]=0
        expected=np.asarray(Image.fromarray(raw).resize((raw.shape[1]*2,raw.shape[0]*2),Image.Resampling.BILINEAR))
        expected=np.clip(np.rint(expected),0,47).astype('uint8')
        expected[~np.repeat(np.repeat(l,2,axis=0),2,axis=1)]=0
        expected=expected[2*m:-2*m,2*m:-2*m]
        actual=rough[2*y0:2*y1,2*x0:2*x1,0]
        w=np.all(regions[y0:y1,x0:x1]==[41,140,233],axis=2);ww=np.repeat(np.repeat(w,2,axis=0),2,axis=1)
        roughness[name]={'box':box,'subcells':int(actual.size),
            'roughness_vs_frozen_5x5_relief_rule_mismatches':int(np.count_nonzero(expected!=actual)),
            'roughness_max_abs_value_difference':int(np.abs(expected.astype(int)-actual).max()),
            'native_water_roughness_nonzero':int(np.count_nonzero(actual[ww])),
            'native_water_subcells':int(ww.sum()),'roughness_min':int(actual.min()),'roughness_max':int(actual.max())}
    save(out/'ROUGHNESS-LOCAL-RULE.json',roughness)

    # Attribute the 11 existing gateway differences to their exact archived
    # natural-strait records. They are separate from artificial gameplay canals.
    reference=np.load(io.BytesIO(archive.read('grid/reference-land-with-lakes.npy')),allow_pickle=False)
    routes=json.loads(archive.read('engine-audit/topology/gameplay-corridor-routes.json'))
    straits=[];all_cuts=set()
    for row in routes:
        if row['id'] not in ('bosphorus','dardanelles'):continue
        if row['classification']!='MINIMAL_NATURAL_STRAIT_REPAIR':raise ValueError('Wrong strait classification')
        # Archived pre-crop 4800-wide centreline -> current frame, once.
        path=[[x-521,y] for x,y in row['centerline_image_xy']]
        cuts=[[x,y] for x,y in path if reference[y,x] and np.all(regions[y,x]==[41,140,233])]
        if len(cuts)!=row['new_water_tiles']:raise ValueError('Strait cut attribution mismatch')
        all_cuts.update(map(tuple,cuts));straits.append({'id':row['id'],'classification':row['classification'],
            'new_water_cells':cuts,'source_ids':row['source_ids'],'old_to_current_image_x_shift':-521})
    if all_cuts!=set(map(tuple,report['window_checks']['sea']['accepted_reference_land_disagreements'])):
        raise ValueError('Unattributed sea-gateway land/reference change')
    report['existing_natural_strait_repairs']=straits

    # Keep every clipped NE10 River piece; this is coverage context, not a
    # rasterizer or a medieval geometry/crossing selector.
    raw=json.loads(archive.read('sources/ne_10m_rivers_lake_centerlines.geojson'))
    route=np.array(report['routes_and_pilot_context']['Eregli_path_xy'],dtype=float)
    box=report['window_checks']['land']['box'];labels=local['land'][0]
    river_rows=[];traces={};intersections=[]
    for index,f in enumerate(raw['features']):
        if f['properties'].get('featurecla')!='River':continue
        g=f['geometry'];lines=g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]
        dense=[]
        for line_no,line in enumerate(lines):
            ll=np.array(line);xy=region_xy(ll[:,0],ll[:,1])
            for segment,(a,b) in enumerate(zip(xy,xy[1:])):
                clipped=clip_segment(a,b,box)
                if clipped is not None:
                    n=max(1,int(np.ceil(np.linalg.norm(clipped[1]-clipped[0])/.2)))
                    dense.extend(np.linspace(clipped[0],clipped[1],n+1))
                if index==710:
                    for edge,(c,d) in enumerate(zip(route,route[1:])):
                        hit=segment_intersection(a,b,c,d)
                        if hit is None:continue
                        lon,lat=ll_for_nodes(2*hit[0]+1,2*hit[1]+1)
                        intersections.append({'NE10_line':line_no,'segment':segment,'route_edge':edge,
                            'route_edge_xy':[c.tolist(),d.tolist()],'continuous_image_xy':hit.tolist(),
                            'lonlat':[float(lon),float(lat)]})
        if not dense:continue
        dense=np.array(dense)
        dense=dense[(dense[:,0]>=box[0])&(dense[:,0]<box[2])&(dense[:,1]>=box[1])&(dense[:,1]<box[3])]
        if not len(dense):continue
        traces[str(index)]=dense.tolist()
        cells=np.unique(np.rint(dense).astype(int),axis=0)
        inside=(cells[:,0]>=box[0])&(cells[:,0]<box[2])&(cells[:,1]>=box[1])&(cells[:,1]<box[3]);cells=cells[inside]
        owners=labels[cells[:,1]-box[1],cells[:,0]-box[0]]
        distance=float(np.sqrt(np.sum((route[:,None,:]-dense[None,:,:])**2,axis=2)).min()*RES)
        river_rows.append({'NE10_feature_index':index,'frozen_name':f['properties'].get('name'),
            'class':f['properties'].get('featurecla'),'in_window_densified_points':len(dense),
            'nearest_sample_native_cells':len(cells),'existing_Eregli_cells_under_trace':int((owners==347).sum()),
            'existing_Bithynium_cells_under_trace':int((owners==756).sum()),
            'minimum_route_node_to_densified_curve_projected_m':distance})
    save(out/'RIVER-COVERAGE.json',{'source':'Frozen NE10 archive member, raw SHA in REFERENCE-SOURCES.json',
        'method':'All intersecting River pieces, <=0.2-tile densification. Not historical/engine crossing evidence.',
        'rivers':river_rows,'traces':traces})
    # Order by source segment to match the initial captured diagnostic.
    intersections.sort(key=lambda h:(h['NE10_line'],h['segment'],h['route_edge']))
    save(out/'MATERIAL-RIVER-CROSSING.json',{'source_feature_index':710,'source_name':'Kiz?lirmak',
        'intersections':intersections,'current_native_features_all_black_in_scope':report['window_checks']['land']['river_blue_cyan_source_cells']==0,
        'disposition':'Missing native major-drainage coverage. These intersections diagnose the inherited route only; no historical town-port link, bridge, ford, exact medieval course or engine pass is accepted.'})
    report['river_dependency']={'reference_feature_index':710,'diagnostic_intersections':len(intersections),
        'native_hydro_cells':report['window_checks']['land']['river_blue_cyan_source_cells'],
        'association_approved':False,'crossing_selected':False,'river_candidate_written':False}
