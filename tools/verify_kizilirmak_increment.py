"""Independent source/geometry/native/access checks; imports no producer.

This qualifies a schematic coverage experiment. Centre-height rises, generic
crossing fixtures and unknown primary-map datum never become engine/flow passes.
"""
from collections import deque
import ast
import hashlib
import json
from pathlib import Path
import struct
import zipfile

import numpy as np
from PIL import Image
from pyproj import Proj
from scipy import ndimage as ndi

from verify_old_world_map import labels

FOLDER='validation/old-world-map-v1/kizilirmak'
EXPECTED_FEATURE_SHA='a52b6f0d2e41c6ba885bac2690e580365270004eca6ce7b4ffb09cb2ca3ecd0e'
PARENT_SHA='d07f1e804df940a851cb83e1a7a7c613022b1432a958ddeedeb1ae857b2dc99e'
EUROPE={(2971,691),(2972,692),(2970,692),(2971,693),(3005,674),(3006,673)}


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def point_segment_distances(points,line):
    """Analytical minimum distances; source/native segments stay separate."""
    points=np.asarray(points,float);line=np.asarray(line,float)
    a=line[:-1];u=line[1:]-a;l2=np.sum(u*u,axis=1)
    result=[]
    for start in range(0,len(points),256):
        d=points[start:start+256,None,:]-a[None,:,:]
        t=np.divide(np.sum(d*u[None,:,:],axis=2),l2[None,:],out=np.zeros(d.shape[:2]),where=l2[None,:]!=0)
        residual=d-np.clip(t,0,1)[...,None]*u[None,:,:]
        result.extend(np.sqrt(np.min(np.sum(residual*residual,axis=2),axis=1)).tolist())
    return np.asarray(result)


def inspect(root,full_sources=True):
    folder=root/FOLDER;receipt=read(folder/'KIZILIRMAK-CORRECTION.json');checks={}
    def check(name,value):
        if not value:raise ValueError(name)
        checks[name]=True
    raw=(root/'data/world/maps/base/map_features.tga').read_bytes();baseline=(root/'validation/old-world-map-v1/baseline/map_features.tga').read_bytes()
    check('exact_reviewed_native_feature_payload',hashlib.sha256(raw).hexdigest()==receipt['after_sha256']==EXPECTED_FEATURE_SHA)
    check('exact_qualified_parent_and_current_baseline',receipt['before_sha256']==PARENT_SHA and receipt['qualified_parent_candidate']=='84c87b9cbfe206e95dd3ffd777f56fb6fdd7b347' and receipt['baseline_source_commit']=='b3b84e4b88bbbea56fdfe12614a154b691132b3d')
    check('native_feature_header_frame_footer_unchanged',len(raw)==len(baseline)==24969644 and raw[:18]==baseline[:18] and raw[24969618:]==baseline[24969618:])
    before=np.asarray(Image.open(root/'validation/old-world-map-v1/baseline/map_features.tga').convert('RGB'));after=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    pixels=receipt['pixels'];path=[tuple(p['image_xy']) for p in pixels];pathset=set(path)
    check('exact_201_unique_ordered_path_nodes',len(path)==len(pathset)==201 and all(abs(a[0]-b[0])+abs(a[1]-b[1])==1 for a,b in zip(path,path[1:])))
    actual={(int(x),int(y)) for y,x in np.argwhere(np.any(before!=after,axis=2))}
    check('actual_union_delta_exactly_207_pixels',pathset.isdisjoint(EUROPE) and actual==pathset|EUROPE)
    check('all_new_river_cells_were_unrepresented_black',all(before[y,x].tolist()==[0,0,0] and p['before_RGB']==[0,0,0] and after[y,x].tolist()==p['after_RGB'] for p,(x,y) in zip(pixels,path)))
    colors=[tuple(after[y,x]) for x,y in path]
    check('one_generic_source_180blue_20cyan_only',colors.count((255,255,255))==1 and colors.count((0,0,255))==180 and colors.count((0,255,255))==20)
    check('source_and_sea_terminal_exact',path[0]==(3530,822)==tuple(receipt['cartographic_white_source']) and path[-1]==(3486,784)==tuple(receipt['sea_adjacent_terminal']) and colors[0]==(255,255,255))
    river=np.zeros((2040,4080),bool)
    for x,y in path:river[y,x]=True
    degree=ndi.convolve(river.astype('u1'),np.array([[0,1,0],[1,0,1],[0,1,0]],dtype='u1'))[river]
    check('single_unbranched201node_cardinal_component',ndi.label(river)[1]==1 and int((degree==1).sum())==2 and int((degree==2).sum())==199)
    regions=np.asarray(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB'));water=np.all(regions==[41,140,233],axis=2)
    markers=np.all(regions==0,axis=2)|np.all(regions==255,axis=2);barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    protected=ndi.maximum_filter(markers,size=3)|ndi.maximum_filter(np.any(before!=0,axis=2),size=3)|barrier
    check('zero_marker_existing_feature_halo_or_barrier_hits',not np.any(river&protected))
    check('all_new_features_on_existing_land_sea_adjacent_terminal',not np.any(river&water) and any(water[y,x] for x,y in [(3485,784),(3487,784),(3486,783),(3486,785)]))
    hpath=root/'data/world/maps/base/map_heights.hgt'
    with hpath.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
    check('actual_signed_height_frame',(w,h)==(8161,4081))
    heights=np.memmap(hpath,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1]
    elevation=np.asarray([heights[2*y+1,2*x+1] for x,y in path],float)
    ground=np.asarray(Image.open(root/'data/world/maps/base/map_ground_types.tga').convert('RGB'))
    water_ground={(64,0,0),(128,0,0),(196,0,0),(0,0,64),(64,64,64)}
    check('all201_centres_finite_positive_nonwater_nongrey',bool(np.all(np.isfinite(elevation)) and np.all(elevation>0)) and all(tuple(ground[2*y+1,2*x+1]) not in water_ground for x,y in path))
    fragment=folder/'inputs/FROZEN-KIZILIRMAK-FEATURE.json'
    check('exact_frozen_NE10_feature_fragment',sha(fragment)=='108dbff344f100e9a113b6d4694b1fbbfb11125f9bfa8bb03eec837f6ea7955a')
    feature=read(fragment);check('index710_is_river481_not_Tombigbee710',feature['properties']['rivernum']==481 and feature['properties']['name']=='Kiz?lirmak' and feature['properties']['featurecla']=='River')
    check('complete_source_geometry_has_one356vertex_part_no_dropped_pieces',feature['geometry']['type']=='MultiLineString' and [len(p) for p in feature['geometry']['coordinates']]==[356])
    ll=np.asarray(feature['geometry']['coordinates'][0],float);projection=Proj('+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over');east,north=projection(ll[:,0],ll[:,1]);curve=np.column_stack(((east+9669491.515379231)/5146.083829366276-.5,(8491941.965677958-north)/5146.083829366276-.5))
    dense=[]
    for a,b in zip(curve[:-1],curve[1:]):
        n=max(1,int(np.ceil(np.linalg.norm(b-a)/.05)));dense.extend(a+(b-a)*np.linspace(0,1,n+1)[:,None])
    dense=np.asarray(dense);forward=point_segment_distances(path,curve);reverse=point_segment_distances(dense,path)
    check('complete356vertex_reference_and_full_frame_symmetric_2tile_bound',len(curve)==356 and float(forward.max())<=2 and float(reverse.max())+.036<=2)
    cyan={p for p,c in zip(path,colors) if c==(0,255,255)};sites=receipt['cyan_generic_opportunities'];listed={tuple(p) for s in sites for p in s['span_image_xy']}
    check('exact12_generic_crossing_sites_20cyan_cells',len(sites)==12 and len(listed)==20 and listed==cyan)
    positions={p:i for i,p in enumerate(path)};anchors=[positions[tuple(s['anchor_image_xy'])] for s in sites]
    check('all_generic_anchor_spacings_at_least16_graph_edges',all(abs(a-b)>=16 for i,a in enumerate(anchors) for b in anchors[i+1:]))
    for number,site in enumerate(sites):
        x,y=site['anchor_image_xy'];x0,y0=max(0,x-3),max(0,y-3);x1,y1=min(4080,x+4),min(2040,y+4)
        banks,n=ndi.label((~water[y0:y1,x0:x1])&~river[y0:y1,x0:x1]);touched=set()
        for x,y in site['span_image_xy']:
            for bx,by in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
                if x0<=bx<x1 and y0<=by<y1 and banks[by-y0,bx-x0]:touched.add(int(banks[by-y0,bx-x0]))
        check('crossing_'+str(number)+'_joins_distinct_local_physical_banks',n>=2 and len(touched)>=2)
    restored=bytearray(raw)
    for x,y in path:
        row=y if raw[17]&32 else 2039-y;col=4079-x if raw[17]&16 else x;offset=18+3*(row*4080+col);restored[offset:offset+3]=bytes([0,0,0])
    check('exact223_new_channel_bytes_and_parent_reversal',sum(a!=b for a,b in zip(raw,restored))==223 and hashlib.sha256(restored).hexdigest()==PARENT_SHA)
    if full_sources:
        method=root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
        check('exact_frozen_method_archive',sha(method)=='514b92eb7e6a1968a1c9d3cc85d00af5bcd2606c6b544d73067a7b4149ad21e8')
        with zipfile.ZipFile(method) as z:
            rawgeo=z.read('sources/ne_10m_rivers_lake_centerlines.geojson');generator=z.read('terrain-audit/generate_world_terrain.py').decode('utf-8')
        check('full_raw_NE10_archive_reconstructs_exact_selected_feature',hashlib.sha256(rawgeo).hexdigest()=='bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a' and json.loads(rawgeo)['features'][710]==feature)
        ne50=folder/'inputs/ne_50m_rivers_lake_centerlines.original.geojson';rows50=json.loads(ne50.read_bytes())['features']
        check('exact_original_NE50_has359River_records_and_no_Kizilirmak',sha(ne50)=='f286e0ce978fde999ca2d7a78c764be08542e19b63cded52b05c12d5173ccc51' and sum(f['properties'].get('featurecla')=='River' for f in rows50)==359 and not any('kiz' in str(f['properties']).lower() or 'kız' in str(f['properties']).lower() for f in rows50))
        possible_segments=0
        for f in rows50:
            if f['properties'].get('featurecla')!='River':continue
            parts=f['geometry']['coordinates'] if f['geometry']['type']=='MultiLineString' else [f['geometry']['coordinates']]
            for part in parts:
                coords=np.asarray(part,float);coords[:,0]=np.rad2deg(np.unwrap(np.deg2rad(coords[:,0])))
                low=np.minimum(coords[:-1],coords[1:]);high=np.maximum(coords[:-1],coords[1:])
                possible_segments+=int(((low[:,0]<=38)&(high[:,0]>=33)&(low[:,1]<=42)&(high[:,1]>=38.5)).sum())
        check('no_original_selected_NE50_segments_intersect_regional_box',possible_segments==0)
        function=next(n for n in ast.parse(generator).body if isinstance(n,ast.FunctionDef) and n.name=='prepare_rivers')
        gets=[n.args[0].value for n in ast.walk(function) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='get' and n.args and isinstance(n.args[0],ast.Constant)]
        datasets=[n.args[0].value for n in ast.walk(function) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='source_features' and n.args and isinstance(n.args[0],ast.Constant)]
        check('actual_generator_selects_NE50_class_not_name_or_rank',datasets==['ne_50m_rivers_lake_centerlines.geojson'] and set(gets)=={'featurecla'})
        check('frozen_primary_preimpoundment_context_bytes',sha(root/'validation/old-world-map-v1/covering-reference/kirsehir-1956-provider-preview.jpg')=='57d5fc8f3c76b8cac0bcc99376dde1fc5e2ba2948d7d2b1e4b1cc0ca286f94d2')
    rows=read(root/'CURRENT-REGION-CROSSWALK.json');region_labels=labels(regions,rows);access=[];port_regressions=[]
    crossing=np.zeros(river.shape,bool)
    for x,y in cyan:crossing[y,x]=True
    for rid in sorted(set(map(int,region_labels[river]))):
        region=region_labels==rid;_,n0=ndi.label(region);_,nblue=ndi.label(region&~river);post,ncyan=ndi.label(region&(~river|crossing));row=rows[rid-1]
        access.append({'id':rid,'region':row['region'],'before_color_components':n0,'blue_only_barrier_components':nblue,'cyan_passable_same_region_components':ncyan})
        for px,pgy in row['ports_game_xy']:
            tx,tgy=row['city_game_xy'];a,b=int(post[2039-tgy,tx]),int(post[2039-pgy,px])
            if not(a>0 and a==b):port_regressions.append({'region':row['region'],'port':[px,pgy]})
    check('no_affected_town_port_static_regression',not port_regressions)
    steps=np.diff(elevation)
    result={'status':'PASS_SCHEMATIC_SOURCE_EXPERIMENT','checks':checks,'actual_native_feature_sha256':EXPECTED_FEATURE_SHA,'new_river_pixels':201,'blue_pixels':180,'cyan_pixels':20,'white_cartographic_anchors':1,'crossing_sites':12,'new_raw_bytes':223,'unchanged_parent_commit':'84c87b9cbfe206e95dd3ffd777f56fb6fdd7b347','reference':{'full_NE10_vertices':356,'full_dense_samples':len(dense),'native_to_reference_max_tiles':float(forward.max()),'reference_to_native_max_tiles':float(reverse.max()),'conservative_continuous_reverse_bound_tiles':float(reverse.max())+.036,'limit':'Generalized modern river/dated1950primary context; not medieval exact banks. Primary map datum not identified; no exact-primary distance certification.'},'actual_signed_centre_profile':{'values_m':elevation.tolist(),'maximum_positive_step_m':float(np.maximum(steps,0).max()),'accumulated_positive_rise_m':float(np.maximum(steps,0).sum()),'note':'Coarse bank/grid centre sampling; no monotonic physical-flow or engineering accuracy claim and no terrain flattening'},'access_screen':access,'remaining_same_region_blue_barrier_splits':[a['id'] for a in access if a['cyan_passable_same_region_components']>a['before_color_components']],'port_regressions':port_regressions,'engine_navigation_tested':False,'native_compilation_tested':False,'physical_flow_certified':False,'locations_finalized':False}
    return result,bytes(restored)


def verify(root,full_sources=True):return inspect(root,full_sources)[0]
