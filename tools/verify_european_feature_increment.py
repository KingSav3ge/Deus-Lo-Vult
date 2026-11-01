"""Independent combined feature/native/reference consumer; no producer import."""
import argparse
from fractions import Fraction
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import zipfile

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

FOLDER='validation/old-world-map-v1'
BASELINE='b3b84e4b88bbbea56fdfe12614a154b691132b3d'
SOURCE_SHA='801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88'
EXPECTED={(2971,691):(0,255),(2972,692):(0,255),(2970,692):(255,0),(2971,693):(255,0),
          (3005,674):(255,0),(3006,673):(0,255)}


def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def load(p,name):
    spec=importlib.util.spec_from_file_location(name,p);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def verify(root,full_references=True,normalized_parent_bytes=None):
    folder=root/FOLDER;reference=folder/'european-feature-references';checks={}
    def check(name,value):
        if not value:raise ValueError(name)
        checks[name]=True
    path=root/'data/world/maps/base/map_features.tga';baseline=folder/'baseline/map_features.tga';receipt=read(folder/'EUROPEAN-FEATURE-CORRECTION.json')
    oldraw=baseline.read_bytes();raw=path.read_bytes() if normalized_parent_bytes is None else normalized_parent_bytes
    check('exact_b3_feature_baseline',sha(baseline)==receipt['before_sha256']==SOURCE_SHA and receipt['baseline_commit']==BASELINE)
    check('actual_combined_feature_matches_receipt',hashlib.sha256(raw).hexdigest()==receipt['after_sha256'])
    before=np.asarray(Image.open(baseline).convert('RGB'));after=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'))
    check('native_feature_frame_header_trailer_exact',before.shape==after.shape==(2040,4080,3) and len(oldraw)==len(raw)==24969644 and oldraw[:18]==raw[:18] and oldraw[24969618:]==raw[24969618:])
    actual={(int(x),int(y)) for y,x in np.argwhere(np.any(before!=after,axis=2))}
    check('six_disjoint_pixels_exact_whole_frame_scope',actual==set(EXPECTED) and len(receipt['pixels'])==6 and set(tuple(p['image_xy']) for p in receipt['pixels'])==actual)
    for xy,(was,now) in EXPECTED.items():
        x,y=xy;check('native_colors_'+str(x)+'_'+str(y),before[y,x].tolist()==[0,0,was] and after[y,x].tolist()==[0,0,now])
    check('exactly_six_raw_blue_channel_bytes',sum(a!=b for a,b in zip(oldraw,raw))==6)
    regions=np.asarray(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB'))
    marker=np.all(regions==0,axis=2)|np.all(regions==255,axis=2);sea=np.all(regions==[41,140,233],axis=2)
    fixed=np.any(before!=0,axis=2)&~np.all(before==[0,0,255],axis=2)
    changed=np.any(before!=after,axis=2);added=np.all(after==[0,0,255],axis=2)&~np.all(before==[0,0,255],axis=2)
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    check('sources_crossings_fords_and_marker_features_exact',np.array_equal(before[fixed|marker],after[fixed|marker]))
    check('new_blue_on_land_outside_marker_and_fixed_feature_halos',not np.any(added&(sea|ndi.maximum_filter(marker,size=3)|ndi.maximum_filter(fixed,size=3))))
    check('all_six_edits_outside_barriers',not np.any(changed&barrier))
    restored=bytearray(raw)
    for p in receipt['pixels']:
        x,y=p['image_xy'];was,now=EXPECTED[(x,y)]
        if p['before_RGB']!=[0,0,was] or p['after_RGB']!=[0,0,now]:raise ValueError('False feature ledger colors')
        row=y if raw[17]&32 else 2039-y;col=4079-x if raw[17]&16 else x;offset=18+3*(row*4080+col)
        restored[offset:offset+3]=bytes([was,0,0])
    check('exact_combined_feature_raw_byte_reversal',bytes(restored)==oldraw)
    result={'status':'PASS','checks':checks,'baseline_commit':BASELINE,'feature_sha256':hashlib.sha256(raw).hexdigest(),'changed_pixels':6,'changed_raw_bytes':6,'full_reference_replay':full_references,'verified_view':'actual_native' if normalized_parent_bytes is None else 'explicit_exact_normalized_European_parent_after_independent_Kizilirmak_reversal',
            'native_compilation_tested':False,'native_navigation_tested':False,'terrain_modified':False}
    if not full_references:return result
    inventory=read(reference/'FROZEN-INPUTS.json')['files']
    check('all_37_frozen_reference_inputs_and_historical_consumers_exact',len(inventory)==37 and all((reference/p).stat().st_size==v['bytes'] and sha(reference/p)==v['sha256'] for p,v in inventory.items()))
    rhone=load(reference/'rhone_frozen_consumer.py','frozen_rhone_reference_consumer');rhine=load(reference/'rhine_frozen_consumer.py','frozen_rhine_reference_consumer')
    check('projection_exact_original_frozen_grid',sha(root/'regional-maps/old-world-physical-v1/inputs/projection.json')=='91930c4453ce83ce23076bd32f57bfebb841d5e42901aa78537d2570cb4a4a3a')
    spec=read(root/'regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/sources.json')
    check('Rhone_raw_snapshot_exact',sha(root/spec['source_snapshot_archive_path'])==spec['source_snapshot_archive_sha256']=='3707fecdee2b6588375003945e43c68e0fe9eab08fc3dc31ec7f2d70492eb85b')
    refs_rhone,config,provenance_rhone=rhone.references(root)
    selected,pages,counts=rhine.swiss_selection(reference/'alpine-rhine-swiss-reference')
    swiss=rhine.project_lines([f['geometry']['coordinates'] for f in selected],config)
    method=root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    with zipfile.ZipFile(method) as z:ne_raw=z.read('sources/ne_10m_rivers_lake_centerlines.geojson')
    check('NaturalEarth_raw_geometry_exact',hashlib.sha256(ne_raw).hexdigest()=='bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a')
    selected_ne=[f for f in json.loads(ne_raw)['features'] if all(f['properties'].get(k)==v for k,v in [('name','Rhein'),('rivernum',105),('featurecla','River')])]
    check('Alpine_Rhine_unchanged_complete_line_selector',len(selected_ne)==1 and selected_ne[0]['geometry']['type']=='MultiLineString' and [len(p) for p in selected_ne[0]['geometry']['coordinates']]==[2,31,21])
    ne=rhine.project_lines([selected_ne[0]['geometry']['coordinates'][1],selected_ne[0]['geometry']['coordinates'][2]],config)
    check('all_four_frozen_reference_segment_inventories',len(refs_rhone['Swiss'])==1086 and len(refs_rhone['NaturalEarth'])==45 and len(swiss)==145 and len(ne)==50)
    with (root/'data/world/maps/base/map_heights.hgt').open('rb') as f:w,h=struct.unpack('<II',f.read(8))
    check('signed_height_frame_exact',(w,h)==(8161,4081))
    heights=np.memmap(root/'data/world/maps/base/map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1]
    results={}
    for name,module,refs in [('Rhone',rhone,refs_rhone),('AlpineRhine',rhine,{'Swiss':swiss,'NaturalEarth':ne})]:
        oldpath,newpath=module.river_path(before),module.river_path(after)
        check(name+'_whole35node_topology_source_endpoints_exact',len(oldpath)==len(newpath)==35 and oldpath[0]==newpath[0] and oldpath[-1]==newpath[-1])
        fidelity={label:module.fidelity(curves,oldpath,newpath,config['metres_per_projected_pixel']) for label,curves in refs.items()}
        for label,g in fidelity.items():check(name+'_'+label+'_full_frame_symmetric_nonworsening',g['reverse_pointwise_nonworsening'] and g['forward_dense_max_nonworsening'] and g['forward_dense_sum_squared_nonworsening'])
        for x,y in ([(2971,691),(2972,692)] if name=='Rhone' else [(3006,673)]):
            check(name+'_new_blue_original_3quarter_tile_bound_'+str(x),module.point_to_segments((x*module.UNITS,y*module.UNITS),refs['Swiss'])<=Fraction(9,16)*module.UNITS**2)
        bp,ap=module.profile(oldpath,heights),module.profile(newpath,heights)
        check(name+'_actual_unchanged_height_profile_nonworsening',bp['finite'] and ap['finite'] and ap['maximum_positive_step_m']<=bp['maximum_positive_step_m'] and ap['accumulated_positive_rise_m']<bp['accumulated_positive_rise_m'])
        results[name]={'before_profile':bp,'after_profile':ap,'fidelity':fidelity}
    check('inherited_Rhone_hillside_not_lowered',[float(heights[1387,5951]),float(heights[1387,5949])]==[783.28125,1566.5625])
    result['routes']=results;result['reference_scope']={'Rhone':provenance_rhone,'AlpineRhine':{'pages':pages,'names':counts,'NE_selected_line_indices':[1,2],'NE_excluded_line0':'separate lake-outlet/lower reach; original selector unchanged'},'limit':'Complete frozen modern named-course selections, not whole rivers, medieval exact channels or engine behavior.'}
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();result=verify(a.root.resolve());a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'checks':len(result['checks']),'feature_sha256':result['feature_sha256'],'full_reference_replay':True}))
