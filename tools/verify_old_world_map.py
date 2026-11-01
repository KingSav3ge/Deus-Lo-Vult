"""Verify the current-Main native region increment without waiving source gates.

This consumer imports no candidate producer. Existing source25/manifests/legacy
chain integration remains a separate required gate, owned by integration.
"""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import re

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

BASELINE='b3b84e4b88bbbea56fdfe12614a154b691132b3d'
FOLDER='validation/old-world-map-v1'


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def labels(image,rows):
    code=image.astype('uint32')@np.array([65536,256,1],dtype='uint32')
    lut=np.zeros(16777216,dtype='uint16')
    for r in rows:lut[int(np.dot(r['rgb'],[65536,256,1]))]=r['index']
    result=lut[code]
    for r in rows:
        for x,gy in ([r['city_game_xy']] if r['city_game_xy'] else [])+r['ports_game_xy']:
            result[2039-gy,x]=r['index']
    return result


def edges(array):
    found=set()
    for a,b in [(array[:,:-1],array[:,1:]),(array[:-1],array[1:])]:
        selected=(a>0)&(b>0)&(a!=b)
        keys=np.unique(np.minimum(a[selected],b[selected]).astype('uint32')*65536+np.maximum(a[selected],b[selected]))
        found.update((int(k)//65536,int(k)%65536) for k in keys)
    return found


def verify(root):
    folder=root/FOLDER;baseline=folder/'baseline';receipt=read(folder/'TAIF-FIRST-CORRECTION.json')
    checks={}
    def check(name,value):
        if not value:raise ValueError(name)
        checks[name]=True
    check('exact_b3_source_pin',receipt['baseline_commit']==BASELINE)
    source_build=read(baseline/'CURRENT-BUILD.json');source_rows=read(baseline/'CURRENT-REGION-CROSSWALK.json')
    rows=read(root/'CURRENT-REGION-CROSSWALK.json')
    original=(baseline/'map_regions.tga').read_bytes();actual=(root/'data/world/maps/base/map_regions.tga').read_bytes()
    check('qualified_original_region_bytes',hashlib.sha256(original).hexdigest()==receipt['before_sha256']
          =='ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c')
    check('actual_candidate_region_bytes',hashlib.sha256(actual).hexdigest()==receipt['after_sha256'])
    other=[]
    check('exact_391_native_path_inventory',
          {p.relative_to(root/'data').as_posix() for p in (root/'data').rglob('*') if p.is_file()}
          ==set(source_build['native_data']) and len(source_build['native_data'])==391)
    for name,expected in source_build['native_data'].items():
        path=root/'data'/name
        if name=='world/maps/base/map_regions.tga':continue
        if path.stat().st_size!=expected['bytes'] or sha(path)!=expected['sha256']:other.append(name)
    check('all_other_390_native_files_exact_b3',not other and len(source_build['native_data'])==391)
    before=np.asarray(Image.open(baseline/'map_regions.tga').convert('RGB'))
    after=np.asarray(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB'))
    check('native_frame_header_trailer_preserved',before.shape==after.shape==(2040,4080,3)
          and len(original)==len(actual)==24969644 and original[:18]==actual[:18]
          and original[18+4080*2040*3:]==actual[18+4080*2040*3:])
    check('derived_root_png_matches_actual_native',np.array_equal(after,np.asarray(Image.open(root/'map_regions.native.png').convert('RGB'))))
    old_labels,new_labels=labels(before,source_rows),labels(after,rows)
    changed=np.any(before!=after,axis=2);yy,xx=np.where(changed)
    check('exact_1902_unique_pixels_and_5706_native_bytes',int(changed.sum())==1902==len(receipt['pixels'])
          and len({tuple(p['image_xy']) for p in receipt['pixels']})==1902
          and sum(a!=b for a,b in zip(original,actual))==5706)
    check('actual_delta_exact_ledger',{(int(x),int(y)) for y,x in zip(yy,xx)}=={tuple(p['image_xy']) for p in receipt['pixels']})
    check('only_Taif430_to_existing_Najd_district921',set(map(int,old_labels[changed]))=={430}
          and set(map(int,new_labels[changed]))=={921})
    comp,n=ndi.label(old_labels==430);town=comp[1239,3738];satellite=(comp!=0)&(comp!=town)
    check('exact_whole_unmarked_inland_satellite',n==2 and np.array_equal(satellite,changed)
          and [int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]==[3720,1115,3769,1183])
    marker=np.all(before==0,axis=2)|np.all(before==255,axis=2)
    feature=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    water=np.all(before==[41,140,233],axis=2)
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    protection=ndi.maximum_filter(marker,size=3)|ndi.maximum_filter(np.any(feature!=0,axis=2),size=3)|ndi.maximum_filter(water,size=5)|barrier
    check('zero_marker_feature_coast_barrier_halo_hits',not np.any(changed&protection))
    check('all_1844_towns_625_ports_exact_native_pixels',int(np.all(after==0,axis=2).sum())==1844
          and int(np.all(after==255,axis=2).sum())==625
          and np.array_equal(np.all(before==0,axis=2),np.all(after==0,axis=2))
          and np.array_equal(np.all(before==255,axis=2),np.all(after==255,axis=2)))
    check('whole_map_water_geometry_exact',np.array_equal(water,np.all(after==[41,140,233],axis=2)))
    lines=[s for line in (root/'data/world/maps/base/descr_regions.txt').read_text(encoding='utf-8-sig').splitlines()
           if (s:=line.split(';',1)[0].strip()) and not s.lower().startswith('legion:')]
    definitions=[(lines[i],lines[i+1],list(map(int,lines[i+4].split()))) for i in range(len(lines)-8)
                 if re.fullmatch(r'\d{1,3}\s+\d{1,3}\s+\d{1,3}',lines[i+4]) and lines[i+8].startswith('religions')]
    check('all_1874_definition_RGB_ID_relationships_complete',len(rows)==len(definitions)==1874
          and definitions==[(r['region'],r['settlement'],r['rgb']) for r in rows])
    expected_rows=copy.deepcopy(source_rows);expected_rows[429]['candidate_tiles']=3880;expected_rows[920]['candidate_tiles']=7999
    check('only_two_derived_areas_change_all_identity_marker_owner_fields_exact',rows==expected_rows)
    counts=np.bincount(new_labels.ravel(),minlength=1875)
    check('every_active_inactive_region_area_matches_actual_map',all(int(counts[r['index']])==r['candidate_tiles'] for r in rows)
          and set(np.unique(old_labels))==set(np.unique(new_labels)))
    check('Taif_town_body_single_connected_component',ndi.label(new_labels==430)[1]==1)
    check('recipient_component_count_does_not_increase',ndi.label(new_labels==921)[1]<=ndi.label(old_labels==921)[1])
    old_edges,new_edges=edges(old_labels),edges(new_labels)
    check('only_declared_Taif_Salma_contact_removed',new_edges-old_edges==set() and old_edges-new_edges=={(430,919)})
    check('all_547_fixture_assignments_exact_b3',sha(root/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt')
          ==source_build['native_data']['world/maps/campaign/Ascendance_Editing/descr_strat.txt']['sha256']
          and sum(bool(r['owner']) for r in rows)==547)
    restored=after.copy()
    for p in receipt['pixels']:
        x,y=p['image_xy'];check_color=before[y,x].tolist()==p['before_RGB'] and after[y,x].tolist()==p['after_RGB']
        if not check_color:raise ValueError('Ledger RGB mismatch')
        restored[y,x]=p['before_RGB']
    stream=io.BytesIO();Image.fromarray(restored).save(stream,format='TGA',compression=None)
    check('exact_native_raw_byte_reversal',stream.getvalue()==original)
    reverse_cw=(root/'CURRENT-REGION-CROSSWALK.json').read_bytes()
    for name,new,old in [('Taif_Province',3880,5782),('Inapha_Province',7999,6097)]:
        pat=rb'("region": "'+name.encode()+rb'"[\s\S]*?"candidate_tiles": )'+str(new).encode()+rb'\b'
        reverse_cw,hits=re.subn(pat,lambda m:m[1]+str(old).encode(),reverse_cw)
        if hits!=1:raise ValueError('Expected exactly one area token')
    check('exact_CRLF_crosswalk_reversal',reverse_cw==(baseline/'CURRENT-REGION-CROSSWALK.json').read_bytes())
    return {'status':'PASS','checks':checks,'baseline_commit':BASELINE,'qualification':'native_region_increment_source_checks_only',
            'candidate_map_sha256':hashlib.sha256(actual).hexdigest(),'changed_pixels':1902,'adjacency_removed':[[430,919]],
            'protected_cells':int(protection.sum()),'source25_integration':'REQUIRED_NOT_WAIVED',
            'editor_opened':False,'native_gameplay_tested':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.root.resolve()),indent=2))
