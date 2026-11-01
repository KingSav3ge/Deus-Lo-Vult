"""Inventory evidence coverage and diagnose the authored Suez connectivity tradeoff.

No native output is written. The land-restoration experiment is a BOOLEAN policy
counterfactual, not a native candidate or an accepted historical reconstruction.
"""
import argparse
import ast
from collections import deque
import hashlib
import json
from pathlib import Path
import struct
import zipfile

import numpy as np
from PIL import Image
from pyproj import Proj
from scipy import ndimage as ndi

HERE=Path(__file__).resolve().parent
BASELINE='4cac49448cf89e734ff06c945ae0b9a94c608cd2'


def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))


def ident(p):
    with p.open('rb') as f:h=hashlib.file_digest(f,'sha256').hexdigest()
    return {'bytes':p.stat().st_size,'sha256':h}


def require(c,m):
    if not c:raise ValueError(m)


def rgb(p):
    with Image.open(p) as image:return np.asarray(image.convert('RGB'))


def binary(p):
    with Image.open(p) as image:
        a=np.asarray(image);require(image.mode=='L' and a.shape==(2040,4080) and np.isin(a,[0,255]).all(),'Bounded binary mask format')
        return a==255


def raw_ground(p):
    with p.open('rb') as f:h=f.read(18)
    w,hh=struct.unpack_from('<HH',h,12);require(h[:3]==bytes([0,0,2]) and h[16]==24 and (w,hh)==(8161,4081),'Ground raw TGA frame')
    a=np.memmap(p,mode='r',dtype='uint8',offset=18,shape=(hh,w,3))[:,:,::-1]
    if not h[17]&32:a=a[::-1]
    if h[17]&16:a=a[:,::-1]
    return a


def route(mask,start,end):
    if not mask[start[1],start[0]] or not mask[end[1],end[0]]:return None
    pending=deque([start]);parent={start:None};h,w=mask.shape
    while pending:
        x,y=pending.popleft()
        if (x,y)==end:
            path=[];point=end
            while point is not None:path.append(point);point=parent[point]
            return path[::-1]
        for p in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]:
            a,b=p
            if 0<=a<w and 0<=b<h and mask[b,a] and p not in parent:parent[p]=(x,y);pending.append(p)
    return None


def select_suez(channels):
    labels,n=ndi.label(channels);sizes=np.bincount(labels.ravel())
    require(sorted(map(int,sizes[1:]))==[116,212,272] and int(channels.sum())==600,'Exact inherited three-passage inventory')
    index=int(np.flatnonzero(sizes==212)[0]);mask=labels==index;y,x=np.where(mask)
    require([int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)]==[3494,995,3512,1034],'Suez geographic footprint identity')
    return mask


def counterfactual(land,reference,suez):
    restore=suez&reference
    require(not np.any(land[suez]) and int(restore.sum())==162,'Authored Suez212 water/162 reference-dry cells')
    after=land|restore
    require(np.array_equal(after!=land,restore),'Exact counterfactual footprint')
    reverse=after.copy();reverse[restore]=land[restore]
    require(np.array_equal(reverse,land),'Exact Boolean reversal')
    return after,restore


def validate_intent(root,spec):
    require(spec['archive_member']=='engine-audit/topology/gameplay_corridors.py','Exact corridor source member')
    with zipfile.ZipFile(root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip') as z:
        raw=z.read(spec['archive_member']);validation=read_json_bytes(z.read(spec['authorization_evidence_member']))
    require(hashlib.sha256(raw).hexdigest()==spec['sha256'],'Corridor method source hash')
    target=None
    for node in ast.walk(ast.parse(raw.decode('utf-8'))):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='dict':
            try:fields={k.arg:ast.literal_eval(k.value) for k in node.keywords}
            except (ValueError,TypeError):continue
            if fields.get('id')=='suez_gameplay':target=fields
    require(target==spec['suez_design'] and spec['classification']=='USER_APPROVED_GAMEPLAY_GEOGRAPHY'
            and validation['authorization']==spec['authorization'],'Preserve existing user-approved exception; do not relabel as a medieval canal')
    return spec


def read_json_bytes(raw):return json.loads(raw.decode('utf-8-sig'))


def inventory(root,binding,config):
    build=read(root/'CURRENT-BUILD.json')
    require(ident(HERE/'inputs/old614-CURRENT-BUILD.json')==binding['old_build_identity'],'Frozen614 metadata identity')
    old=read(HERE/'inputs/old614-CURRENT-BUILD.json')
    require({k:v for k,v in old['native_data'].items() if k.startswith('world/maps/base/')}==binding['old_base_native_entries'],'614 base entries reproduce from pinned metadata')
    current_base={k:v for k,v in build['native_data'].items() if k.startswith('world/maps/base/')}
    require(len(current_base)==13 and current_base==binding['old_base_native_entries'],'13 active base-map identities unchanged from614 terrain control')
    require({p.name for p in (root/'data/world/maps/base').iterdir() if p.is_file()}=={Path(k).name for k in current_base},'Exact source base-map file inventory; no cache/source mixture')
    formats={}
    for path,expected in current_base.items():
        p=root/'data'/path;require(ident(p)==expected,'Fresh current base-map identity: '+path)
        if p.suffix.lower()=='.tga':
            with p.open('rb') as f:h=f.read(18)
            require(not h.startswith(b'version '),'LFS pointer')
            formats[path]={'TGA_type':h[2],'bpp':h[16],'dimensions':list(struct.unpack_from('<HH',h,12)),'descriptor':h[17]}
        elif p.suffix=='.hgt':
            with p.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
            require((w,h)==(8161,4081) and p.stat().st_size==8+4*w*h,'HGT frame/length')
            formats[path]={'dimensions':[w,h],'encoding':'little-endian signed float32; finite/sign/decode full-grid proof REUSED'}
    project=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];res=config['metres_per_projected_pixel']
    terrain=[]
    paths=[root/'regional-maps/old-world-physical-v1/inputs/sources.json']+sorted((root/'regional-maps/old-world-physical-sequence/increments').glob('*/inputs/sources.json'))
    for p in paths:
        s=read(p);name='Alps' if 'old-world-physical-v1' in str(p) else p.parts[-3]
        terrain.append({'area':name,'geographic_lon_lat_box':s['geographic_scope_degrees'],'apron_degrees':s['geographic_apron_degrees'],
                        'physical_node_box_half_open':s['physical_node_box_half_open'],
                        'rectangular_source_sample_nodes':(s['physical_node_box_half_open'][2]-s['physical_node_box_half_open'][0])*(s['physical_node_box_half_open'][3]-s['physical_node_box_half_open'][1]),'source_pin':s['baseline_commit'],
                        'receipt_path':p.relative_to(root).as_posix(),'receipt_identity':ident(p),'active_on_current_main':False,
                        'layers':['height TGA','signed HGT','roughness'],'source_reference':'Terrarium z5 control/z7 candidate/z8 comparison, shared provider hierarchy',
                        'date_scope':'Modern elevation; tile modification time is not survey date or medieval validity',
                        'coverage_limit':'Bounded frozen sample box/apron, not a whole country/continent or engine qualification'})
    checks=[
      {'area':'Active cropped frame','bounds':'4080x2040; no playable expansion','layers':'13 base-map files, three geography contracts',
       'source_pin':BASELINE,'fresh':'13 actual byte identities/header frames and current bindings; frame inverse/point inclusion',
       'reused':'391-file source integrity, full signed-height decoding, static topology and published source chain at exact-byte equivalent controls',
       'finding':'The13 base-map entries are still identical to614 terrain control; current .7 metadata/source naming differs.',
       'gap':'No current whole-map geographic/medieval accuracy or engine qualification;391 integrity is not geography.',
       'placement':'Global contracts preserve1844towns/625ports/547owners; positions remain provisional.'},
      {'area':'Named European terrain boxes','bounds':'See six explicit boxes below','layers':'height/HGT/roughness',
       'source_pin':'61422607177de62a4ea4b076778196146d21be43','fresh':'Receipt identity and declared bounds; active base-byte comparison',
       'reused':'Original bounded candidate/independent source QA; NOT rerun or activated',
       'finding':'J04 retains Pyrenees/Balkans/Carpathians/Britain; Alps/Iberia held. All candidates inactive on4cac.',
       'gap':'105 increased platform-adjacent edges and two accumulated-rise residuals remain in J04; independent surveyed terrain/native rendering unqualified.',
       'placement':'Six boxes do not cover Europe entirely, still less North Africa or West Asia.'},
      {'area':'Rhône/Alpine Rhine local studies','bounds':'Separate35-node components; NOT whole rivers','layers':'features and unchanged HGT diagnostics',
       'source_pin':'d266(.6);6833(.7);b1b93(.6);ac5c38d(.7)','fresh':'No repeated micro-audit; pins/receipt identities retained',
       'reused':'Windows-qualified bounded source/replay/reference studies reported by01a18f92',
       'finding':'Source-bank/grid alias and old-mouth reference identity diagnosed; no terrain lowering. Route proposals remain inactive.',
       'gap':'No complete river history, mesh physics, engine navigation or whole-basin accuracy.',
       'placement':'These local results cannot qualify general location placement.'},
      {'area':'Anatolian region pilot','bounds':'64 Ereğli/Bithynium cells on .5 only','layers':'region raster/crosswalk, source-mask route checks',
       'source_pin':'430d333b3fb3af06d015b07af8b3142efedcc13d; baselinee39441e',
       'fresh':'Current inclusion is optional review only; no candidate applied',
       'reused':'Windows26 consumer/13 regression checks and independent64pixel reversal/scope',
       'finding':'Reviewable local region increment, not active on .7.',
       'gap':'Location/historical identity/region layout across the Old World remains unsettled.',
       'placement':'Do not move towns/ports to make a malformed region fit; geography first.'},
      {'area':'In-frame North Africa and West Asia','bounds':'Current frame intersection; nominal source domain -40..135E is NOT actual coverage',
       'layers':'coast/land/ground, coarse heights/roughness/climate, features and physical barriers',
       'source_pin':BASELINE,'fresh':'Frame clipping inventory and bounded Suez causal/static checks only',
       'reused':'Generalized modern land/lakes/NE50 river generation and physical-mask receipts',
       'finding':'No fine regional terrain pass is active or independently geographically qualified here.',
       'gap':'Major basin continuity, coast history, valley/pass slopes and broad access-mask accuracy need bounded regional evidence.',
       'placement':'Nile/North Africa/Levant/Anatolia/Persia readiness cannot be inferred from European candidate boxes.'},
      {'area':'Approved crop exclusions','bounds':'South frame edge latitude about-18.78; east limit varies by latitude',
       'layers':'all layers outside frame absent','source_pin':'Current projection/frame_crop contract',
       'fresh':'Actual inverse frame edges and inclusion probes',
       'reused':'User-approved crop/east extension retained',
       'finding':'Delhi, Beijing and southern Africa exemplify absent coverage; this is approved scope, not an asset defect.',
       'gap':'No whole connected Afro-Eurasia coverage claim is possible. No silent expansion.',
       'placement':'No locations outside the actual frame; Americas remain deferred.'}]
    east=[]
    for lat in [-18,0,30,45,60,75]:
        _,y=project(-60,lat);east.append({'latitude':lat,'frame_east_edge_longitude':float(project(left+4080*res,y,inverse=True)[0])})
    probes=[]
    for name,lo,la in [('Paris',2.35,48.85),('Cairo',31.2,30),('Khartoum',32.5,15.6),('Delhi',77.2,28.6),('Beijing',116.4,39.9),('Cape Town',18.42,-33.93)]:
        x,y=project(lo,la);x,y=(x-left)/res-.5,(top-y)/res-.5
        probes.append({'name':name,'lon_lat':[lo,la],'native_image_xy':[x,y],'inside_frame':-.5<=x<4079.5 and -.5<=y<2039.5})
    return {'baseline_commit':BASELINE,'native_manifest_files':len(build['native_data']),
            'fresh_native_files_hashed':13,'full391_hash_rerun_this_task':False,'base_map_same_as614':True,'format_inventory':formats,
            'frame':{'region':[4080,2040],'height':[8161,4081],'metres_per_projected_cell':res,
                     'latitude_edges':[float(project(0,top-2040*res,inverse=True)[1]),float(project(0,top,inverse=True)[1])],
                     'east_limits':east,'inclusion_probes':probes,'no_expansion':True},
            'coverage_rows':checks,'inactive_European_terrain_sample_boxes':terrain,
            'ranked_gaps':[
                {'rank':1,'gap':'Suez approved exception: source connectivity versus unobserved engine crossing','extent':'212 passage cells; separates835238/914008-cell land components in this cropped source',
                 'impact':'High: continental landmask connectivity and direct local maritime route','reproducibility':'High: exact212/162 masks and reference/source receipts',
                 'confidence':'High for explicit user-approved exception, source geometry and modern date; engine behavior unobserved','selected':True,'action':'Bounded source fault hypothesis tested and cleared; preserve approved exception, prepare exact native evidence requirements'},
                {'rank':2,'gap':'In-frame Africa/West Asia terrain and major-basin geographic qualification','extent':'Large areas outside six European candidate boxes',
                 'impact':'High for later location suitability/access','reproducibility':'Medium: coarse sources pinned; need independent bounded benchmarks',
                 'confidence':'High that coverage is missing; specific terrain fault not yet proven','selected':False},
                {'rank':3,'gap':'Actual crop versus assumed whole connected Old World','extent':'Much of eastern Asia/southern Africa outside frame',
                 'impact':'High scope/placement limit','reproducibility':'High from current projection/crop','confidence':'High; approved scope, not a bug','selected':False},
                {'rank':4,'gap':'Region/location readiness after geography','extent':'Broad in-frame Old World; only a64-cell pilot qualified as source',
                 'impact':'High downstream; currently blocked by geography','reproducibility':'Existing marker/crosswalk audits are strong static controls',
                 'confidence':'No broad historical placement qualification','selected':False}],
            'limits':'Done board records and global format/topology/source checks do not certify geographic, native or placement readiness.'}


def main(root,output):
    require(not output.exists(),'Preserve existing evidence; output must be new')
    binding=read(HERE/'inputs/binding.json');require(binding['baseline_commit']==BASELINE,'Exact active baseline')
    for p,v in binding['files'].items():require(ident(root/p)==v,'Wrong active/source bytes: '+p)
    config=read(root/'regional-maps/old-world-physical-v1/inputs/projection.json');coverage=inventory(root,binding,config)
    regions=rgb(root/'data/world/maps/base/map_regions.tga');land=~np.all(regions==[41,140,233],axis=2)
    reference=binary(root/'validation/map-refinement-v1/reference-land-with-lakes.png')
    channels=binary(root/'validation/map-refinement-v1/gameplay-channel-water.png');suez=select_suez(channels)
    virtual,restore=counterfactual(land,reference,suez)
    before,_=ndi.label(land);after,_=ndi.label(virtual);bcounts=np.bincount(before.ravel());acounts=np.bincount(after.ravel())
    features=rgb(root/'data/world/maps/base/map_features.tga');green=np.all(features==[0,255,0],axis=2)
    green_labels,_=ndi.label(green);ids=[int(k) for k in np.unique(green_labels[suez&green]) if k]
    require(len(ids)==1,'Exactly one inherited Suez crossing component')
    bridge=green_labels==ids[0];by,bx=np.where(bridge)
    require(int(bridge.sum())==6 and int((bridge&land).sum())==2 and int((bridge&~land).sum())==4,'Exact Suez six-cell/two-bank crossing')
    via_bridge,_=ndi.label(land|bridge)
    proj=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];res=config['metres_per_projected_pixel']
    anchors={}
    for name,lo,la in [('Paris',2.35,48.85),('Cairo',31.2,30),('Sinai',33,30),('Khartoum',32.5,15.6)]:
        x,y=proj(lo,la);x,y=round((x-left)/res-.5),round((top-y)/res-.5)
        require(land[y,x],'Land probe is on land')
        anchors[name]={'image_xy':[x,y],'before_land_component_cells':int(bcounts[before[y,x]]),'virtual_after_land_component_cells':int(acounts[after[y,x]])}
    px,py=anchors['Paris']['image_xy'];cx,cy=anchors['Cairo']['image_xy']
    require(before[py,px]!=before[cy,cx] and after[py,px]==after[cy,cx],'Authored Suez cuts continental binary-land connection')
    require(via_bridge[py,px]==via_bridge[cy,cx],'This six-cell crossing alone joins the two source landmask banks')
    dry_ids=sorted(map(int,np.unique(before[bridge&land])));require(len(dry_ids)==2 and 0 not in dry_ids,'Two independently distinct land banks')
    bridge_points=sorted(zip(map(int,bx),map(int,by)));bridge_path=route(bridge,bridge_points[0],bridge_points[-1]);require(bridge_path is not None and len(bridge_path)==6,'Complete crossing is cardinal and unbranched')
    barrier=binary(root/'validation/world-redraw-v3/physical-barrier-mask.png');require(not np.any(barrier&bridge&land),'Two source bridge banks avoid physical barriers')
    yy,xx=np.where(suez);points=sorted(zip(xx.tolist(),yy.tolist()),key=lambda p:(p[1],p[0]));north,south=points[0],points[-1]
    active_path=route(suez,north,south);closed_path=route(suez&~restore,north,south)
    require(active_path is not None and closed_path is None,'Only the bounded local Suez water path is tested')
    hgt=root/'data/world/maps/base/map_heights.hgt'
    with hgt.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
    heights=np.memmap(hgt,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1];ground=raw_ground(root/'data/world/maps/base/map_ground_types.tga')
    watercolors={(64,0,0),(128,0,0),(196,0,0),(0,0,64)}
    centre_heights=heights[2*yy+1,2*xx+1]
    require(np.isfinite(centre_heights).all() and (centre_heights<0).all(),'Actual212 Suez centres have finite negative HGT')
    require(all(tuple(p) in watercolors for p in ground[2*yy+1,2*xx+1]),'Actual Suez water-ground centres')
    ry,rx=np.where(restore);node_samples=[]
    for dy in [0,1]:
        for dx in [0,1]:
            v=heights[2*ry+dy,2*rx+dx];require(np.isfinite(v).all() and (v<0).all(),'Actual162 artificial-cut full node bands')
            require(all(tuple(p) in watercolors for p in ground[2*ry+dy,2*rx+dx]),'Actual cut node water ground')
            node_samples.extend(map(float,v))
    markers=np.all(regions==0,axis=2)|np.all(regions==255,axis=2)
    require(not np.any(markers&suez),'Existing markers are not inside the water passage')
    lon,lat=proj(left+(xx+.5)*res,top-(yy+.5)*res,inverse=True)
    report={'status':'DIAGNOSED_APPROVED_SUEZ_EXCEPTION_STATIC_BRIDGE_NATIVE_HELD','baseline_commit':BASELINE,
            'source_geographic_scope_cell_centres_lon_lat':[float(lon.min()),float(lat.min()),float(lon.max()),float(lat.max())],
            'native_image_bbox_half_open':[3494,995,3512,1034],'active_passage_cells':212,'reference_dry_cells_cut_to_water':162,'reference_natural_water_cells':50,
            'scope_table_terrain_source_pin':'61422607177de62a4ea4b076778196146d21be43; inactive only',
            'fresh_active_evidence':{'13_native_base_files_and_bindings_exact':True,'active212_centres_finite_negative_water_ground':True,
                                    '162_artificial_cut_cells_full_node_bands_checked':len(node_samples),'cut_HGT_range':[min(node_samples),max(node_samples)],
                                    'global_marker_counts':{'towns':int(np.all(regions==0,axis=2).sum()),'ports':int(np.all(regions==255,axis=2).sum())},
                                    'marker_cells_inside_Suez':0},
            'land_component_anchor_probes':anchors,
            'approved_strategic_crossing':{'image_xy':[list(p) for p in bridge_path],'cells':6,'dry_bank_cells':2,'wet_cells':4,
                'distinct_source_land_banks':len(dry_ids),'land_plus_THIS_bridge_joins_Paris_Cairo':True,
                'other_global_green_crossings_used':False,'bank_barrier_cells':0,'static_semantics_only':True,
                'intent_source':validate_intent(root,read(HERE/'inputs/corridor-method.json'))},
            'virtual_counterfactual':{'kind':'BOOLEAN POLICY DIAGNOSTIC ONLY; not a historical/native candidate','restored_reference_dry_cells':162,
                 'changed_image_xy':[[int(x),int(y)] for x,y in zip(rx,ry)],'all_outside_cells_exact':bool(np.array_equal((virtual!=land),restore)),
                 'exact_boolean_reverse':True,'Paris_Cairo_landmask_components_join':True,'virtual_joined_land_component_cells':int(acounts[after[py,px]]),
                 'native_RGB_region_ids_ground_heights_or_feature_assignments_generated':False,
                 'original_600_water_passage_contract_would_fail_if_treated_as_native':True},
            'native_evidence_case':{'source_pin':BASELINE,'image_bridge_xy':[list(p) for p in bridge_path],
                'game_bridge_xy':[[x,2039-y] for x,y in bridge_path],
                'source_HGT_centres':[float(heights[2*y+1,2*x+1]) for x,y in bridge_path],
                'unobserved':['actual two-way army crossing','local naval transit','bridge rendering/clearance','compiled-map/cache identity on intended engine'],
                'source_heights_are_not_bridge_deck_heights':True,'no_new_game_launch_or_install_authorized_by_this_case':True},
            'bounded_water_mask_route':{'north_image_xy':list(north),'south_image_xy':list(south),'active_cardinal_path_edges':len(active_path)-1,
                'active_path_image_xy':[list(p) for p in active_path],'virtual_reference_restore_route_exists':False,
                'scope':'Path only inside inherited212-cell Suez passage. Whole oceans remain connected elsewhere; no engine navigation claim.'},
            'dated_primary_sources':read(HERE/'inputs/dated-sources.json'),
            'disposition':'Retain the explicitly user-approved gameplay exception and its six-cell army crossing. This source fault hypothesis is cleared: the water passage is intentional and the bridge joins two distinct source banks. Its label is gameplay geography, not a medieval canal. No new permission is required to retain the existing contract.',
            'exact_blocker':'Source checks cannot establish actual engine crossing/movement or the map as a whole. Existing Suez gameplay approval persists; no fresh user prompt is needed. A historical-isthmus correction is not authorized by finding an intentional exception and would need a separately scoped replacement contract, dated shore/lake evidence and source/native qualification.',
            'next_source_work':'Any separately authorized successor must preserve natural shore/lakes from dated evidence, choose region IDs without invented ownership, qualify local signed heights/ground/features, protect markers/platforms/crossings and prove full-frame topology/scope/reversal. No cumulative packet stacking.',
            'old_candidates_applied':False,'new_native_candidate':False,'canonical_native_files_modified':False,'native_compilation_navigation_gameplay_tested':False,'geography_ready_for_locations':False}
    output.mkdir(parents=True)
    for name,value in [('COVERAGE-INVENTORY.json',coverage),('SUEZ-DIAGNOSIS.json',report)]:
        (output/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')
    return {'status':report['status'],'fresh_base_native_hashes':13,'same13_as614':True,'active_Suez_cells':212,'artificial_reference_land_cuts':162,
            'before_land_component_cells':[anchors['Paris']['before_land_component_cells'],anchors['Cairo']['before_land_component_cells']],
            'virtual_joined_cells':report['virtual_counterfactual']['virtual_joined_land_component_cells'],'active_local_water_path_edges':len(active_path)-1,
            'virtual_local_water_path_exists':False,'actual_native_files_changed':0,'geography_ready_for_locations':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(main(a.source.resolve(),a.output.resolve()),indent=2))
