"""Read-only channel identity/date diagnosis; preserves the original reference scores."""
import argparse
from fractions import Fraction
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from urllib.parse import parse_qs,urlparse
import zipfile

import numpy as np
from PIL import Image
from pyproj import Proj

HERE=Path(__file__).resolve().parent
PARENT='6833a9f8bd6fce70aa8669862a01bb0a1f4c168b'
BASELINE='4cac49448cf89e734ff06c945ae0b9a94c608cd2'
TARGET=(3004,666)


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))


def require(c,m):
    if not c:raise ValueError(m)


def identity(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return {'bytes':p.stat().st_size,'sha256':h}


def verify_inputs(root):
    spec=read(HERE/'inputs/frozen-source.json')
    require(spec['source_baseline']==BASELINE and spec['parent_review_commit']==PARENT,'Wrong frozen source pins')
    for p,v in spec['source_files'].items():require(identity(root/p)==v,'Frozen source changed: '+p)
    capture=read(HERE/'CAPTURE-INVENTORY.json')
    actual={p.relative_to(HERE).as_posix() for p in (HERE/'inputs').rglob('*') if p.is_file()}
    require(actual==set(capture['files']),'Exact captured input inventory')
    for p,v in capture['files'].items():require(identity(HERE/p)==v,'Captured input changed: '+p)
    return spec


def old_consumer(root):
    p=root/'regional-maps/alpine-rhine-route-v1/qualify_candidate.py'
    spec=importlib.util.spec_from_file_location('frozen_alpine_consumer_6833',p)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def raw_features(root):
    folder=root/'regional-maps/rhone-height-diagnosis-v1/inputs/alpine-rhine-swiss-reference';initial=read(folder/'SELECTED.json');merged={}
    for i,name in enumerate(initial['receipt_paths']):
        r=read(folder/name);raw=(folder/r['path']).read_bytes()
        require(r['page']==i and identity(folder/r['path'])=={'bytes':r['bytes'],'sha256':r['sha256']},'Raw page/receipt identity')
        for f in json.loads(raw)['results']:
            key=(f['layerBodId'],str(f['featureId']));require(key not in merged or merged[key]==f,'Conflicting duplicate feature')
            merged[key]=f
    require(len(merged)==3182,'Exact captured raw unique inventory')
    return list(merged.values())


def projected_segments(features,config):
    p=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];res=config['metres_per_projected_pixel'];segments=[]
    for f in features:
        a=np.asarray(f['geometry']['coordinates'],dtype=float);x,y=p(a[:,0],a[:,1])
        points=np.rint(np.column_stack([(x-left)/res-.5,(top-y)/res-.5])*1e6).astype('int64')
        for i,(a,b) in enumerate(zip(points,points[1:])):
            segments.append({'a':a.tolist(),'b':b.tolist(),'featureId':str(f['featureId']).strip(),
                             'name':f['properties']['name'].strip(),'hoc':f['properties']['hoc'],
                             'segment_index_zero_based':i,'geographic_endpoints':f['geometry']['coordinates'][i:i+2]})
    return segments


def nearest(point,segments,resolution):
    px,py=[int(v*1e6) for v in point];best=None
    for s in segments:
        ax,ay=s['a'];bx,by=s['b'];dx,dy=bx-ax,by-ay;dot=(px-ax)*dx+(py-ay)*dy;norm=dx*dx+dy*dy
        t=max(Fraction(0),min(Fraction(1),Fraction(dot,norm))) if norm else Fraction(0)
        x,y=ax+t*dx,ay+t*dy;d=(px-x)**2+(py-y)**2
        if best is None or d<best[0]:best=(d,t,x,y,s)
    d,t,x,y,s=best
    return {**s,'distance_projected_m':math.sqrt(float(d))/1e6*resolution,'squared_microtiles':str(d),
            'segment_parameter':str(t),'nearest_native_image_xy':[float(x/1000000),float(y/1000000)]}


def map_dates(folder):
    definitions=read(folder.parent/'map-layer-definitions.json')
    layers={x['name']:x for x in definitions['selected_layers']}
    require(layers['ch.swisstopo.hiks-dufour']['title']=='Dufourkarte Erstausgabe' and definitions['Dufour_legend_data_status']=='31.12.1864','Official first-edition layer scope')
    for name,layer in [('dufour-metadata','ch.swisstopo.hiks-dufour.metadata'),('siegfried-metadata','ch.swisstopo.hiks-siegfried.metadata')]:
        receipt=read(folder/(name+'.json.receipt.json'));query=parse_qs(urlparse(receipt['url']).query)
        require(receipt['status']==200 and identity(folder/(name+'.json'))=={'bytes':receipt['bytes'],'sha256':receipt['sha256']},'Metadata response fingerprint')
        require(query['layers']==['all:'+layer] and query['geometryType']==['esriGeometryPoint'] and query['sr']==['4326']
                and list(map(float,query['geometry'][0].split(',')))==[9.5476833,47.5066109], 'Actual endpoint metadata query')
    data={}
    for name,time in [('dufour-first',None),('siegfried-1890','1890'),('siegfried-1930','1930')]:
        p=folder/(name+'.png');r=read(folder/(name+'.png.receipt.json'));q=parse_qs(urlparse(r['url']).query)
        require(r['status']==200 and identity(p)=={'bytes':r['bytes'],'sha256':r['sha256']},'Map response fingerprint')
        require(q['REQUEST']==['GetMap'] and q['CRS']==['EPSG:2056'] and q['WIDTH']==['1200'] and q['HEIGHT']==['900'], 'Map registration/frame request')
        with Image.open(p) as image:require(image.format=='PNG' and image.size==(1200,900),'Map pixels, not a service error')
        require(q.get('TIME')==([time] if time else None),'Historical map time request changed')
        require(q['LAYERS']==(['ch.swisstopo.hiks-dufour'] if time is None else ['ch.swisstopo.hiks-siegfried']),'Historical layer identity changed')
        data[name]={'layer':q['LAYERS'][0],'requested_time':time,'frame':[1200,900],
                    'bbox_LV95':list(map(float,q['BBOX'][0].split(','))),
                    'whole_mosaic_uniform_sheet_date_certified':False}
    du=read(folder/'dufour-metadata.json')['results']
    require(len(du)==1 and du[0]['featureId']=='004 + 005' and du[0]['properties']['name']=='Frauenfeld, St.Gallen','Dufour point sheet identity')
    meta=read(folder/'siegfried-metadata.json')['results']
    data['dufour-first']['date_scope']='Official first-edition layer; collection status1864, not an individually established sheet publication year'
    data['dufour-first']['point_sheet']='004 + 005 / Frauenfeld, St.Gallen'
    for year,release in [(1890,1885),(1930,1928)]:
        match=[f for f in meta if f['properties']['year']==year]
        require(len(match)==1 and match[0]['properties']['releasekey']==release and match[0]['properties']['number']=='078',
                'Requested year must resolve to actual Rorschach sheet edition')
        data['siegfried-'+str(year)]['point_sheet_metadata']=match[0]['properties']
    return data


def replay_primary_generator(root,config,frozen,path):
    raw=HERE/'inputs/ne50-generator.geojson';receipt=read(HERE/'inputs/archived-generator-source-receipt.json')
    with zipfile.ZipFile(root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip') as z:
        archive_receipt=z.read(receipt['member'])
    require(hashlib.sha256(archive_receipt).hexdigest()==receipt['member_sha256'],'Archived primary receipt member identity')
    def find(value):
        if isinstance(value,dict):
            if value.get('path')=='natural-earth/ne_50m_rivers_lake_centerlines.geojson':return value
            for v in value.values():
                found=find(v)
                if found:return found
        elif isinstance(value,list):
            for v in value:
                found=find(v)
                if found:return found
    require(find(json.loads(archive_receipt))==receipt['source'],'Primary receipt extraction must reproduce')
    require(identity(raw)=={'bytes':receipt['source']['bytes'],'sha256':receipt['source']['sha256']},'Recovered primary source must match archived exact bytes')
    primary=read(raw)
    chosen=[f for f in primary['features'] if f['properties'].get('name')=='Rhein' and f['properties'].get('featurecla')=='River']
    require(len(chosen)==1 and len(primary['features'])==462,'Unique original primary Rhein River feature')
    p=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];res=config['metres_per_projected_pixel']
    mask=np.zeros((2040,4080),dtype=bool)
    def cardinal(a,b):
        x0,y0=map(int,a);x,y=x0,y0;tx,ty=map(int,b);dx,dy=tx-x0,ty-y0;sx=int(np.sign(dx));sy=int(np.sign(dy))
        yield x,y
        while (x,y)!=(tx,ty):
            if x==tx:y+=sy
            elif y==ty:x+=sx
            elif abs((x+sx-x0)*dy-(y-y0)*dx)<=abs((x-x0)*dy-(y+sy-y0)*dx):x+=sx
            else:y+=sy
            yield x,y
    for line in chosen[0]['geometry']['coordinates']:
        for aa,bb in zip(line,line[1:]):
            a,b=np.array(aa),np.array(bb);steps=max(1,int(np.ceil(np.max(np.abs(b-a))/.12)))
            ll=a+(b-a)*np.linspace(0,1,steps+1)[:,None];x,y=p(ll[:,0],ll[:,1])
            points=np.rint(np.column_stack([(x-left)/res-.5,(top-y)/res-.5])).astype(int)
            for a,b in zip(points,points[1:]):
                for x,y in cardinal(a,b):
                    if 0<=x<4080 and 0<=y<2040:mask[y,x]=True
    with Image.open(root/'validation/map-refinement-v1/reference-land-with-lakes.png') as image:land=np.asarray(image)==255
    mask&=land
    virtual=np.zeros((2040,4080,3),dtype='uint8');virtual[mask]=[0,0,255];virtual[683,2997]=255
    replay=frozen.river_path(virtual)
    require(replay==path,'Independent primary-source rasterization does not reproduce native35-node component')
    return {'primary_source_sha256':identity(raw)['sha256'],'primary_source_bytes':raw.stat().st_size,
            'public_recovery_receipt':read(HERE/'inputs/ne50-generator.receipt.json'),
            'exact_35_node_sequence_reproduced':True,'image_xy':[list(p) for p in replay],
            'primary_River_line1_last2_vertices':chosen[0]['geometry']['coordinates'][1][-2:],
            'Lake_Centerline_features_excluded':True,'white_and_cyan_semantics_reconstructed':False,
            'method':'Independent implementation of archived prepare_rivers0.12degree densification/cardinal tie policy plus frozen reference-land mask; colors ignored for component geometry',
            'native_raster_written':False,'historical_date_intent_proven':False}


def main(root,output):
    require(not output.exists(),'Preserve existing evidence; output must be new')
    bindings=verify_inputs(root);frozen=old_consumer(root)
    frozen.source_bindings(root) # all391 native inputs, current .7 metadata and original references
    refs,config,provenance=frozen.references(root)
    source=frozen.decode(root/'data/world/maps/base/map_features.tga');path=frozen.river_path(source)
    original=read(root/'regional-maps/alpine-rhine-route-v1/delivery/CONSUMER-VALIDATION.json')
    original_metrics={}
    for name,segs in refs.items():
        observed=frozen.fidelity(segs,path,path,config['metres_per_projected_pixel'])
        previous=original['reference_coverage'][name]
        require(observed['reverse_before']==previous['reverse_before'] and observed['forward_dense_before']==previous['forward_dense_before'],
                'Original frozen reference/source metrics must stay exact')
        original_metrics[name]={'reverse_source':previous['reverse_before'],'forward_source':previous['forward_dense_before'],
                                'original_candidate_after':previous['forward_dense_after'],'metrics_replaced':False}
    features=raw_features(root)
    selected=[f for f in features if f.get('properties',{}).get('name','').strip() in ['Rhein','Rein Anteriur']
              and f['properties'].get('hoc')=='Natural' and f['geometry']['type']=='LineString']
    excluded=[f for f in features if f.get('properties',{}).get('name','').strip()=='Alter Rhein'
              and f['properties'].get('hoc')=='Natural' and f['geometry']['type']=='LineString']
    require(len(selected)==19 and len(excluded)==7,'Separate original/old-name inventories')
    original_segments=projected_segments(selected,config);old_segments=projected_segments(excluded,config)
    require(len(original_segments)==145 and len(old_segments)==51,'Full separate segment inventories')
    p=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];res=config['metres_per_projected_pixel']
    lon,lat=p(left+(TARGET[0]+.5)*res,top-(TARGET[1]+.5)*res,inverse=True)
    original_near=nearest(TARGET,original_segments,res);old_near=nearest(TARGET,old_segments,res)
    require(original_near['featureId']=='{1D4739D6-D3C5-4757-A3C5-4E75EADAF37F}' and original_near['segment_index_zero_based']==12,'Inherited nearest original feature/segment')
    require(old_near['featureId']=='{F5B6319A-9E87-4D9C-B46B-A7B6E1FF9751}' and old_near['segment_index_zero_based']==3,'Independent old-name feature/segment')
    require(abs(original_near['distance_projected_m']-original_metrics['Swiss']['forward_source']['maximum_distance_projected_m'])<1e-7,'Worst endpoint reproduces dense forward maximum')
    method=root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    with zipfile.ZipFile(method) as z:
        raw=z.read('sources/ne_10m_rivers_lake_centerlines.geojson');all_ne=json.loads(raw)['features']
        ne=[f for f in all_ne if f['properties'].get('name')=='Rhein' and f['properties'].get('rivernum')==105 and f['properties'].get('featurecla')=='River']
        require(len(ne)==1,'Original exact NE River selector')
        ne_tail=ne[0]['geometry']['coordinates'][1][-4:]
        generator=z.read('terrain-audit/generate_world_terrain.py');nav=z.read('engine-audit/topology/navriver_preservation.py')
        archive_source_gap='sources/ne_50m_rivers_lake_centerlines.geojson' not in z.namelist()
    primary_replay=replay_primary_generator(root,config,frozen,path)
    dated_maps=map_dates(HERE/'inputs/maps')
    per_node=[{'image_xy':list(point),'original_named_selection':nearest(point,original_segments,res),
               'excluded_Alter_Rhein_separately':nearest(point,old_segments,res)} for point in path]
    report={'status':'SOURCE_SCOPE_MISMATCH_SUPPORTED_EXACT_HISTORICAL_INTENT_UNRESOLVED','source_baseline':BASELINE,
            'parent_source_review':PARENT,'original_selectors_preserved':['Rhein','Rein Anteriur'],
            'original_source_and_candidate_metrics':original_metrics,'new_union_reference_created':False,
            'original_selection_changed':False,'native_terminal':{'image_xy':list(TARGET),'game_xy':[3004,1373],
               'WGS84_lon_lat':[lon,lat],'feature_RGB':source[666,3004].tolist(),'original_nearest':original_near,
               'excluded_Alter_Rhein_nearest':old_near},
            'original_selected_lines':19,'original_selected_segments':145,'excluded_Alter_Rhein_lines':7,
            'excluded_Alter_Rhein_segments':len(old_segments),'excluded_features':excluded,'native35node_comparison':per_node,
            'original_NE_River_line1_last4_vertices':ne_tail,'historical_map_registration':dated_maps,
            'historical_sources':read(HERE/'inputs/historical-sources.json'),
            'generator_provenance_limit':{'generator_member':'terrain-audit/generate_world_terrain.py',
                 'generator_sha256':hashlib.sha256(generator).hexdigest(),'primary_river_source_literal':'ne_50m_rivers_lake_centerlines.geojson',
                 'primary_source_member_absent_from_frozen_method_archive':archive_source_gap,
                 'primary_source_exact_hash_recovered_and_replayed':primary_replay,
                 'navriver_code_sha256':hashlib.sha256(nav).hexdigest(),
                 'NE10m_bounded_fallback_names_in_navriver_code':['Guadalquivir','Tekeze'],
                 'NE10m_Rhein_comparator_not_proven_primary_generator':True},
            'finding':'The 16.33km score measures distance to an incomplete named reference selection. Native terminal alignment is broadly compatible with the western old mouth shown by official pre1900 maps and the excluded modern Alter Rhein feature. It is not evidence to move the native river toward the post1900 engineered channel.',
            'intent':'EXACT_NATIVE_COMPONENT_REPRODUCED_FROM_ORIGINAL_NE50_WESTERN_MOUTH; historical fixture/medieval channel intention and per-pixel date precision remain unproven',
            'date_limits':['hoc=Natural is not a temporal validity field; the captured feature has no medieval date contract.',
                           'First-edition Dufour and1885 Rorschach map evidence is nineteenth-century, not a1428 survey.',
                           'WMS requested1890/1930 resolves at the endpoint to sheet releases1885/1928; other mosaic sheets may have other dates or no coverage.',
                           'The excluded Alter Rhein final segment extends toward the lake; its generalized line endpoint is not certified as a dated shoreline.',
                           'The existing NE10m River tail follows the western mouth; its generic River label is not proof of current main-channel identity or native generator authorship.'],
            'decision':'NO_PIXEL_OR_HEIGHT_CORRECTION_JUSTIFIED_FROM_THIS_RESIDUAL; preserve old selectors, scores, source bytes and rejected shortcuts',
            'next_evidence':'A dated intended-channel/shoreline specification for the selected fixture and a separately versioned attributed reference are required before any new native amendment. Any later candidate retains full-frame symmetric, topology/protected-marker, actual HGT, scope and raw reversal gates.',
            'native_files_modified':False,'new_native_candidate':False,'old_candidates_applied':False,
            'native_editor_navigation_gameplay_tested':False,'geography_ready_for_locations':False}
    output.mkdir(parents=True);(output/'DIAGNOSIS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return {'status':report['status'],'original_native_files_checked':391,'native_component_nodes':len(path),
            'unchanged_reference_samples':{n:[v['reverse_source']['samples'],v['forward_source']['samples']] for n,v in original_metrics.items()},
            'original_nearest_projected_m':original_near['distance_projected_m'],
            'excluded_Alter_Rhein_separate_distance_projected_m':old_near['distance_projected_m'],
            'WGS84_lon_lat':[lon,lat],'exact_primary_source35node_replay':primary_replay['exact_35_node_sequence_reproduced'],'native_edits':False,'new_union_reference':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(main(a.source.resolve(),a.output.resolve()),indent=2))
