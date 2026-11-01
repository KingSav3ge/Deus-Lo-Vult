"""Read-only independent native/reference consumer; no producer imports.

Every delivered feature pixel is compared on the full native frame. Both complete
frozen reference selections are sampled on the full frame, never the old route ROI.
Exact fixed-unit distances are source fidelity screens, not native river physics.
"""
import argparse
from collections import deque
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import struct
from urllib.parse import parse_qs,urlparse
import zipfile

import numpy as np
from PIL import Image
from pyproj import Proj
from scipy import ndimage as ndi

HERE=Path(__file__).resolve().parent
UNITS=1000000
STEP=50000
BASE='data/world/maps/base/'


def ident(path):
    with path.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=sha)


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def insist(condition,message):
    if not condition:raise ValueError(message)


def decode(path):
    """Independent raw native TGA reader, including orientation (not Pillow)."""
    raw=path.read_bytes()
    insist(not raw.startswith(b'version https://git-lfs.github.com/spec/v1'),'TGA pointer')
    insist(len(raw)>=18 and raw[0:3]==bytes([0,0,2]) and raw[16]==24,'TGA must be raw type2/24bit/no ID')
    w,h=struct.unpack_from('<HH',raw,12)
    insist((w,h)==(4080,2040) and len(raw)==24969644,'TGA frame/length')
    image=np.frombuffer(raw,dtype=np.uint8,count=w*h*3,offset=18).reshape(h,w,3)[:,:,::-1]
    if not raw[17]&32:image=image[::-1]
    if raw[17]&16:image=image[:,::-1]
    return image


def source_bindings(root):
    binding=read(HERE/'inputs/baseline.json')
    for p,v in list(binding['metadata'].items())+[(('data/'+p),v) for p,v in binding['native_data'].items()]:
        insist(ident(root/p)==v,'Wrong selected native/reference bytes: '+p)
    insist(len(binding['native_data'])==391 and binding['commit']=='4cac49448cf89e734ff06c945ae0b9a94c608cd2','Frozen .7 391-file source inventory required')
    insist({p.relative_to(root/'data').as_posix() for p in (root/'data').rglob('*') if p.is_file()}==set(binding['native_data']),
            'Source native inventory differs')
    return binding


def river_path(image):
    anchor=(2997,683)
    insist(image[683,2997].tolist()==[255,255,255],'Exact white source anchor')
    legal={255,65535,16777215}  # blue, cyan, white; do not infer flow through greens
    codes=image.astype(np.uint32)@np.array([65536,256,1],dtype=np.uint32)
    group={anchor};queue=deque([anchor]);height,width=codes.shape
    def neighbours(point):
        x,y=point
        return [(a,b) for a,b in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)] if 0<=a<width and 0<=b<height]
    while queue:
        for point in neighbours(queue.popleft()):
            x,y=point
            if int(codes[y,x]) in legal and point not in group:group.add(point);queue.append(point)
    graph={point:[q for q in neighbours(point) if q in group] for point in group}
    insist(len(group)==35 and sum(len(n)==1 for n in graph.values())==2
            and max(map(len,graph.values()))==2 and len(graph[anchor])==1
            and sum(image[y,x].tolist()==[255,255,255] for x,y in group)==1,'Whole unbranched 35-node component')
    path=[];previous=None;point=anchor
    while point is not None:
        path.append(point);following=[q for q in graph[point] if q!=previous]
        previous,point=point,following[0] if following else None
    insist(len(path)==35,'Full component traversal')
    return path


def project_lines(lines,config):
    projection=Proj(config['proj_string']);left,top=config['projected_top_left_edge'];step=config['metres_per_projected_pixel']
    output=[]
    for line in lines:
        coordinates=np.asarray(line);x,y=projection(coordinates[:,0],coordinates[:,1])
        points=np.rint(np.column_stack([(x-left)/step-.5,(top-y)/step-.5])*UNITS).astype(np.int64)
        output.extend(np.stack([points[:-1],points[1:]],axis=1).tolist())
    return output


def swiss_selection(acquisition):
    initial=read(acquisition/'SELECTED.json');merged={};pages=[]
    expected_names=[f'page-{i:02d}.receipt.json' for i in range(17)]
    insist(initial['acquisition_complete'] is True and initial['bbox']==[8.6,46.5,9.8,47.55]
            and initial['receipt_paths']==expected_names,'Complete17page bounded Swiss acquisition')
    exact_files={'SELECTED.json'}|set(expected_names)|{n.replace('.receipt.json','.json') for n in expected_names}
    insist({p.name for p in acquisition.iterdir() if p.is_file()}==exact_files,'Exact raw Swiss capture inventory')
    for i,name in enumerate(expected_names):
        receipt=read(acquisition/name);raw=(acquisition/f'page-{i:02d}.json').read_bytes()
        insist(receipt['page']==i and receipt['path']==f'page-{i:02d}.json' and len(raw)==receipt['bytes']
                and hashlib.sha256(raw).hexdigest()==receipt['sha256'],'Raw Swiss page identity')
        u=urlparse(receipt['url']);query=parse_qs(u.query)
        expected={'layers':'all:ch.swisstopo.vec200-hydrography','geometryType':'esriGeometryEnvelope',
                  'tolerance':'0','returnGeometry':'true','geometryFormat':'geojson','sr':'4326',
                  'limit':'200','lang':'en','offset':str(i*200)}
        insist(u.scheme=='https' and u.netloc=='api3.geo.admin.ch'
                and u.path=='/rest/services/ech/MapServer/identify' and set(query)==set(expected)|{'geometry'}
                and all(query.get(k)==[v] for k,v in expected.items())
                and list(map(float,query['geometry'][0].split(',')))==[8.6,46.5,9.8,47.55],
                'Frozen Swiss query scope/pagination')
        rows=json.loads(raw)['results']
        insist(receipt['rows']==len(rows) and len(rows)==([202]*4+[200]*12+[178])[i],
                'First exhausted source page')
        pages.append({'page':i,'rows':len(rows),'sha256':receipt['sha256']})
        for feature in rows:
            insist(feature['layerBodId']=='ch.swisstopo.vec200-hydrography','Unexpected Swiss feature layer')
            key=(feature['layerBodId'],str(feature['featureId']))
            insist(key not in merged or merged[key]==feature,'Duplicate Swiss feature changed')
            merged[key]=feature
    def select(names):
        return [f for f in merged.values() if f.get('properties',{}).get('name','').strip() in names
                and f['properties'].get('hoc')=='Natural' and f['geometry']['type']=='LineString']
    original=select(['Rhein','Vorderrhein'])
    insist(len(merged)==3182==initial['raw_unique_features'] and len(original)==13==initial['selected_features']
            and initial['features']==original and initial['selected_names']==['Rhein','Vorderrhein']
            and initial['name_counts']=={'Rhein':13,'Vorderrhein':0},'Preserved initial provider-name selection')
    selected=select(['Rhein','Rein Anteriur'])
    counts={name:sum(f['properties']['name'].strip()==name for f in selected) for name in ['Rhein','Rein Anteriur']}
    insist(len(selected)==19 and counts=={'Rhein':13,'Rein Anteriur':6},'Explicit derived Romansh-name selection')
    return selected,pages,counts


def references(root):
    acquisition=root/'regional-maps/rhone-height-diagnosis-v1/inputs/alpine-rhine-swiss-reference'
    selected,pages,counts=swiss_selection(acquisition)
    config=read(root/'regional-maps/old-world-physical-v1/inputs/projection.json')
    swiss=project_lines([f['geometry']['coordinates'] for f in selected],config)
    method=root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    with zipfile.ZipFile(method) as archive:raw=archive.read('sources/ne_10m_rivers_lake_centerlines.geojson')
    insist(hashlib.sha256(raw).hexdigest()=='bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a',
            'Frozen Natural Earth raw source identity')
    matches=[f for f in json.loads(raw)['features'] if all(f['properties'].get(k)==v for k,v in
              [('name','Rhein'),('rivernum',105),('featurecla','River')])]
    insist(len(matches)==1,'Unique Natural Earth Alpine Rhine selector')
    geometry=matches[0]['geometry']
    insist(geometry['type']=='MultiLineString' and [len(line) for line in geometry['coordinates']]==[2,31,21],
            'Complete disjoint Natural Earth line inventory')
    # Line0 is the separate lower/lake-outlet reach. Never connect distinct lines.
    ne=project_lines([geometry['coordinates'][1],geometry['coordinates'][2]],config)
    insist(len(swiss)==145 and len(ne)==50,'Whole selected reference segment inventories')
    return {'Swiss':swiss,'NaturalEarth':ne},config,{'Swiss_pages':pages,'Swiss_unique_raw_features':3182,'Swiss_requested_limit':200,'Swiss_observed_rows':[202]*4+[200]*12+[178],
           'Swiss_selected_lines':19,'Swiss_provider_name_counts':counts,'Swiss_source_segments':145,
           'Swiss_initial_selection_preserved':['Rhein','Vorderrhein'],
           'Swiss_derived_explicit_selection':['Rhein','Rein Anteriur'],
           'NE_selector':{'name':'Rhein','rivernum':105,'featurecla':'River','line_indices':[1,2]},
           'NE_source_segments':50,'NE_excluded_line0':'Separate lower/lake-outlet reach, not connected to selected lines',
           'attribution':['©swisstopo','Natural Earth public-domain physical geography'],
           'limit':'Complete captured bounded named-natural selections, not every headwater/lake outlet, worldwide hydrography or medieval channel truth.'}


def clip_to_frame(a,b,width=4080,height=2040):
    ax,ay=map(int,a);bx,by=map(int,b);dx,dy=bx-ax,by-ay
    low,high=Fraction(0),Fraction(1)
    bounds=[Fraction(-UNITS,2),Fraction(-UNITS,2),Fraction((2*width-1)*UNITS,2),Fraction((2*height-1)*UNITS,2)]
    for p,q in [(-dx,ax-bounds[0]),(dx,bounds[2]-ax),(-dy,ay-bounds[1]),(dy,bounds[3]-ay)]:
        if p==0:
            if q<0:return None
        elif p<0:low=max(low,Fraction(q,p))
        else:high=min(high,Fraction(q,p))
        if low>high:return None
    return [(ax+low*dx,ay+low*dy),(ax+high*dx,ay+high*dy)]


def full_frame_samples(segments):
    points=set()
    for a,b in segments:
        clipped=clip_to_frame(a,b)
        if clipped is None:continue
        (ax,ay),(bx,by)=clipped
        span=max(abs(bx-ax),abs(by-ay));n=max(1,math.ceil(span/STEP))
        for j in range(n+1):
            t=Fraction(j,n);points.add((round(ax+t*(bx-ax)),round(ay+t*(by-ay))))
    insist(bool(points),'No complete source curve intersects full native frame')
    return sorted(points)


def point_to_segments(point,segments):
    px,py=map(int,point);best_n=None;best_d=1
    for a,b in segments:
        ax,ay=map(int,a);bx,by=map(int,b);dx,dy=bx-ax,by-ay;vx,vy=px-ax,py-ay
        length=dx*dx+dy*dy;dot=vx*dx+vy*dy
        if not length or dot<=0:n,d=vx*vx+vy*vy,1
        elif dot>=length:n,d=(px-bx)**2+(py-by)**2,1
        else:n,d=(vx*dy-vy*dx)**2,length
        if best_n is None or n*best_d<best_n*d:best_n,best_d=n,d
    insist(best_n is not None,'Missing source segments')
    return Fraction(best_n,best_d)


def native_segments(path):
    p=[(int(x)*UNITS,int(y)*UNITS) for x,y in path]
    return list(zip(p[:-1],p[1:]))


def fidelity(segments,old_path,new_path,resolution):
    points=full_frame_samples(segments);old=native_segments(old_path);new=native_segments(new_path)
    reverse_old=[point_to_segments(p,old) for p in points];reverse_new=[point_to_segments(p,new) for p in points]
    bad=[i for i,(a,b) in enumerate(zip(reverse_old,reverse_new)) if b>a]
    dense_before=full_frame_samples(old);dense_after=full_frame_samples(new)
    forward_before=[point_to_segments(p,segments) for p in dense_before]
    forward_after=[point_to_segments(p,segments) for p in dense_after]
    def metric(values,cover):
        scale=resolution/UNITS
        return {'samples':len(values),'sum_squared_fixed_units':str(sum(values)),
                'maximum_squared_fixed_units':str(max(values)),
                'mean_distance_projected_m':sum(math.sqrt(float(v)) for v in values)/len(values)*scale,
                'maximum_distance_projected_m':math.sqrt(float(max(values)))*scale,
                'conservative_continuous_curve_max_bound_m':(math.sqrt(float(max(values)))+cover)*scale}
    return {'whole_captured_segments':len(segments),'full_native_frame':[4080,2040],
            'roi_clipping_used':False,'sampling_max_coordinate_step_fixed_units':STEP,
            'sampling_cover_bound_fixed_units':40000,
            'reverse_before':metric(reverse_old,40000),'reverse_after':metric(reverse_new,40000),
            'forward_dense_before':metric(forward_before,40000),'forward_dense_after':metric(forward_after,40000),
            'reverse_pointwise_nonworsening':not bad,'reverse_regressions':len(bad),
            'forward_dense_max_nonworsening':max(forward_after)<=max(forward_before),
            'forward_dense_sum_squared_nonworsening':sum(forward_after)<=sum(forward_before),
            'source_sample_points_microtiles':[list(p) for p in points],
            'reverse_before_squared_fixed_units':[str(v) for v in reverse_old],
            'reverse_after_squared_fixed_units':[str(v) for v in reverse_new]}


def profile(path,heights):
    values=[float(heights[2*y+1,2*x+1]) for x,y in path];steps=[b-a for a,b in zip(values,values[1:])]
    return {'nodes':len(path),'image_xy':[list(p) for p in path],'centre_height_m':values,
            'maximum_positive_step_m':max([0.0]+steps),'accumulated_positive_rise_m':sum(max(0.0,v) for v in steps),
            'positive_step_count':sum(v>0 for v in steps),'finite':bool(np.all(np.isfinite(values)))}


def qualify(root,delivery):
    binding=source_bindings(root);checks={}
    def check(name,value):insist(bool(value),name);checks[name]=True
    check('exact_current_main391_native_inputs_and_frozen_reference_bindings',len(binding['native_data'])==391)
    manifest=read(delivery/'CANDIDATE.json')
    check('exact_baseline_and_held_route_only_scope',manifest['schema']=='dlva-alpine-rhine-route/1' and manifest['baseline_commit']==binding['commit'] and manifest['baseline_checkpoint']==binding['checkpoint']
          and manifest['changed_native_paths']==[BASE+'map_features.tga'] and manifest['promotable'] is False
          and manifest['native_runtime_tested'] is False and manifest['terrain_modified'] is False
          and manifest['regions_locations_ownership_modified'] is False)
    check('posix_inventory_and_each_actual_payload_hash_exact',set(manifest['files'])=={'candidate/map_features.tga','changes.json'}
          and {p.relative_to(delivery/'candidate').as_posix() for p in (delivery/'candidate').rglob('*') if p.is_file()}=={'map_features.tga'}
          and all(ident(delivery/p)==v for p,v in manifest['files'].items())
          and manifest['source_binding_sha256']==ident(HERE/'inputs/baseline.json')['sha256'])
    source=decode(root/BASE/'map_features.tga');candidate=decode(delivery/'candidate/map_features.tga')
    check('native_decoder_agrees_with_pillow',np.array_equal(candidate,np.asarray(Image.open(delivery/'candidate/map_features.tga').convert('RGB'))))
    actual=set((int(x),int(y)) for y,x in np.argwhere(np.any(source!=candidate,axis=2)))
    expected={(3005,674):([0,0,255],[0,0,0]),(3006,673):([0,0,0],[0,0,255])}
    delta=read(delivery/'changes.json');declared=delta['pixels']
    check('entire_native_frame_diff_exactly_two_proposed_pixels',actual==set(expected) and len(declared)==2==delta['changed_pixels']
          and {tuple(r['image_xy']) for r in declared}==set(expected) and delta['baseline_commit']==binding['commit'])
    for (x,y),(old,new) in expected.items():check('exact_colors_'+str(x)+'_'+str(y),source[y,x].tolist()==old and candidate[y,x].tolist()==new)
    old_raw=(root/BASE/'map_features.tga').read_bytes();new_raw=(delivery/'candidate/map_features.tga').read_bytes()
    # Each black/blue edit changes only the blue channel, not all three bytes.
    check('only_two_native_channel_bytes_changed',sum(a!=b for a,b in zip(old_raw,new_raw))==2 and len(old_raw)==len(new_raw))
    regions=decode(root/BASE/'map_regions.tga');markers=np.all(regions==0,axis=2)|np.all(regions==255,axis=2)
    changed=np.any(source!=candidate,axis=2);new_blue=np.all(candidate==[0,0,255],axis=2)&~np.all(source==[0,0,255],axis=2)
    fixed=np.any(source!=0,axis=2)&~np.all(source==[0,0,255],axis=2)
    sea=np.all(regions==[41,140,233],axis=2)
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))==255
    check('both_edits_outside_exact_physical_barrier_mask',not np.any(changed&barrier))
    check('all_nonblue_sources_fords_crossings_and_marker_features_exact',np.array_equal(candidate[fixed|markers],source[fixed|markers]))
    check('new_blue_on_existing_land_outside_3x3_markers_and_fixed_feature_neighbours',
          not np.any(new_blue&(sea|ndi.maximum_filter(markers,size=3)|ndi.maximum_filter(fixed,size=3))))
    check('town1844_port625_and_all_region_crosswalk_contracts_unchanged',int(np.all(regions==0,axis=2).sum())==1844
          and int(np.all(regions==255,axis=2).sum())==625 and not np.any(changed&markers))
    path_before=river_path(source);path_after=river_path(candidate)
    check('whole35node_component_same_endpoints_unique_source_unbranched',path_before[0]==path_after[0] and path_before[-1]==path_after[-1])
    refs,config,provenance=references(root)
    check('reconstructed_complete19Swiss_lines145segments_and_NE50segments',len(refs['Swiss'])==145 and len(refs['NaturalEarth'])==50)
    geometry={name:fidelity(segments,path_before,path_after,config['metres_per_projected_pixel']) for name,segments in refs.items()}
    for name,g in geometry.items():
        check(name+'_full_frame_symmetric_sampled_fidelity_nonworsening',g['reverse_pointwise_nonworsening']
              and g['forward_dense_max_nonworsening'] and g['forward_dense_sum_squared_nonworsening'])
    for x,y in [(3006,673)]:
        check('novel_blue_within_original_3quarter_tile_Swiss_bound_'+str(x)+'_'+str(y),
              point_to_segments((x*UNITS,y*UNITS),refs['Swiss'])<=Fraction(9,16)*UNITS*UNITS)
    hgt=root/BASE/'map_heights.hgt'
    with hgt.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
    check('signed_HGT_frame_unmodified', (w,h)==(8161,4081))
    heights=np.memmap(hgt,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1]
    before_profile,after_profile=profile(path_before,heights),profile(path_after,heights)
    check('actual_current_terrain_profile_no_larger_maximum_and_lower_accumulated_rise',before_profile['finite'] and after_profile['finite']
          and after_profile['maximum_positive_step_m']<=before_profile['maximum_positive_step_m']
          and after_profile['accumulated_positive_rise_m']<before_profile['accumulated_positive_rise_m'])
    inherited=[(2975,693),(2974,693)];old_edge=[float(heights[2*y+1,2*x+1]) for x,y in inherited]
    check('inherited_height_edge_remains_explicit_not_silently_lowered',old_edge==[783.28125,1566.5625])
    restored=bytearray(new_raw);descriptor=new_raw[17]
    for row in declared:
        x,y=row['image_xy'];old,new=expected[(x,y)]
        insist(row['before_RGB']==old and row['after_RGB']==new,'False delta ledger colors')
        rownum=y if descriptor&32 else 2039-y;col=4079-x if descriptor&16 else x
        offset=18+3*(rownum*4080+col);restored[offset:offset+3]=bytes(old[::-1])
    check('independent_raw_byte_reverse_exact_to_current_qualified_features',bytes(restored)==old_raw)
    check('other390_native_files_and_three_geography_contracts_bound_to_current_main',len(binding['native_data'])-1==390)
    return {'status':'PASS_SOURCE_REVIEW_NATIVE_HELD','baseline_commit':binding['commit'],'checks':checks,
            'candidate_feature_sha256':ident(delivery/'candidate/map_features.tga')['sha256'],
            'changed_pixels':2,'changed_native_bytes':2,'source_reference_provenance':provenance,
            'reference_coverage':geometry,'terrain_profile_before':before_profile,'terrain_profile_after':after_profile,
            'inherited_Rhone_hold':{'image_edge':[list(p) for p in inherited],'height_m':old_edge,
                 'diagnosis_commit':'b1b93eb2cf85be2db149b2d36ffd5001a6964c2b','disposition':'Source evidence supports hillside/grid alias; do not flatten. Native river-mesh interpretation remains unresolved'},
            'source_reference_limits':'Full-frame sampled comparisons of complete frozen selections. Conservative continuous cover bounds are diagnostics, not pointwise continuous certification.',
            'editor_render_tested':False,'native_compilation_tested':False,'native_navigation_tested':False,
            'geography_ready_for_locations':False,'terrain_or_region_packet_applied':False,'promotable':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',required=True,type=Path);p.add_argument('--delivery',required=True,type=Path)
    a=p.parse_args();print(json.dumps(qualify(a.baseline_root.resolve(),a.delivery.resolve()),indent=2))
