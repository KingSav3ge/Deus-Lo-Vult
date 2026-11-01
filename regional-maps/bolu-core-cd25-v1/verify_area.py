"""Strict area evidence consumer; imports neither producer."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
SOURCE='cd25dcbf4a99e652f0adf759a3afed986041047a'
FILES={f'{name}-{kind}.npy' for name in ('land','sea') for kind in ('labels','water','dry','fine-land')}|{
    'AREA-REPORT.json','ROUGHNESS-LOCAL-RULE.json','RIVER-COVERAGE.json','MATERIAL-RIVER-CROSSING.json'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def identity(path):
    with path.open('rb') as f:
        return {'bytes':path.stat().st_size,'sha256':hashlib.file_digest(f,'sha256').hexdigest()}


def subset_equal(old,new):
    """Original named measures retain exact integers and 1e-5 numeric tolerance."""
    if isinstance(old,dict):
        return isinstance(new,dict) and all(k in new and subset_equal(v,new[k]) for k,v in old.items())
    if isinstance(old,list):
        return isinstance(new,list) and len(old)==len(new) and all(subset_equal(a,b) for a,b in zip(old,new))
    if isinstance(old,float):
        return isinstance(new,(int,float)) and np.isfinite(new) and abs(old-new)<=1e-5
    return type(old)==type(new) and old==new


def verify(root,evidence):
    checks={}
    def check(name,value):
        if not value:raise ValueError(name)
        checks[name]=True
    manifest=read(evidence/'AREA-RECEIPT.json');report=read(evidence/'AREA-REPORT.json')
    refs=read(HERE/'REFERENCE-SOURCES.json');baseline=read(HERE/'inputs/baseline.json')
    check('exact_cd25_not_old_pilot',manifest['source']==report['source']==refs['source']==baseline['commit']==SOURCE)
    check('complete_POSIX_twelve_file_inventory',set(manifest['files'])==FILES
          and not any('\\' in n for n in manifest['files'])
          and {p.relative_to(evidence).as_posix() for p in evidence.rglob('*') if p.is_file()}==FILES|{'AREA-RECEIPT.json'})
    check('own_strict_payload_hashes',all(identity(evidence/n)==v for n,v in manifest['files'].items()))
    check('source_input_inventory_complete',set(manifest['source_inputs'])=={'inputs/baseline.json','inputs/pleiades-anchors.json','REFERENCE-SOURCES.json'}
          and all(identity(HERE/n)==v for n,v in manifest['source_inputs'].items()))
    check('current_source_and_frozen_reference_bindings',all(identity(root/n)==v for n,v in refs['root_bindings'].items())
          and all(identity(root/n)==v for n,v in report['bindings'].items()))
    check('source_only_qualification_flags',manifest['native_writes'] is False and manifest['candidate_applied'] is False
          and manifest['engine_navigation_qualified'] is False and report['engine_navigation_qualified'] is False
          and report['location_coordinates_finalized'] is False and report['native_or_source_writes'] is False)
    check('initial_area_named_measurements_preserved',subset_equal(read(HERE/'evidence/initial-area/AREA-REPORT.json'),report))
    check('both_dependency_bounds_explicit',{k:v['box'] for k,v in report['window_checks'].items()}=={
        'land':[3398,775,3511,894],'sea':[3328,776,3426,832]})
    for name,cells,nodes,marks in [('land',13447,54253,49),('sea',5488,22261,31)]:
        w=report['window_checks'][name];box=w['box']
        im=np.asarray(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB').crop(tuple(box)))
        water=np.all(im==[41,140,233],axis=2)
        check(name+'_native_water_mask_exact',np.array_equal(water,np.load(evidence/f'{name}-water.npy',allow_pickle=False)))
        check(name+'_fine_land_mask_exact_initial_capture',np.array_equal(
            np.load(evidence/f'{name}-fine-land.npy',allow_pickle=False),
            np.load(HERE/f'evidence/initial-area/{name}-fine-land.npy',allow_pickle=False)))
        check(name+'_node_mask_marker_integrity',w['regional_cells']==cells and w['HGT_TGA_node_count']==nodes
            and w['local_marker_count']==marks and w['marker_bijection'] and not w['unknown_RGBs']
            and not w['marker_pixel_affiliation_failures'] and w['HGT_TGA_bit_mismatches']==w['HGT_nonfinite']==0
            and w['region_HGT_land_sign_mismatches']==w['ground_water_region_mismatches']==0
            and w['source_barrier_ground_mismatches']==w['roughness_bad_pixels']==0)
        f=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB').crop(tuple(box)))
        check(name+'_actual_native_features_black',not np.any(f) and w['river_blue_cyan_source_cells']==w['green_cells']==0)
    focus=report['local_focus'];shore=focus['Heraclea_port']
    check('Bolu_288_land_patch_matches_fine_context',focus['Bolu']['box']==[3414,796,3432,812]
          and focus['Bolu']['land_cells']==288 and focus['Bolu']['water_cells']==0 and focus['Bolu']['fine_coast_difference_cells']==[])
    check('Heraclea_eight_adjacent_shore_cells_remain_provisional',shore['box']==[3408,786,3423,798]
          and shore['land_cells']==96 and shore['water_cells']==84
          and shore['fine_coast_difference_cells']==[[3421,786],[3418,788],[3417,789],[3413,791],[3414,791],[3412,792],[3409,796],[3410,796]]
          and shore['fine_difference_max_distance_to_opposite_native_cell_tiles']==1.)
    rough=read(evidence/'ROUGHNESS-LOCAL-RULE.json')
    check('roughness_rule_and_water_zeros_reproduce',subset_equal(read(HERE/'evidence/initial-area/ROUGHNESS-LOCAL-RULE.json'),rough)
          and all(v['roughness_vs_frozen_5x5_relief_rule_mismatches']==v['native_water_roughness_nonzero']==0 for v in rough.values()))
    river=read(evidence/'MATERIAL-RIVER-CROSSING.json')
    check('two_initial_continuous_intersections_reproduce',subset_equal(read(HERE/'evidence/initial-area/MATERIAL-RIVER-CROSSING.json'),river)
          and len(river['intersections'])==2 and [x['route_edge'] for x in river['intersections']]==[67,69])
    coverage=read(evidence/'RIVER-COVERAGE.json')
    check('full_in_frame_river_context_not_cherry_picked',[(v['NE10_feature_index'],v['nearest_sample_native_cells']) for v in coverage['rivers']]
          ==[(78,35),(710,185),(1077,27),(1221,40)]
          and next(v for v in coverage['rivers'] if v['NE10_feature_index']==710)['in_window_densified_points']==1251)
    check('diagnostic_pair_not_approved_crossing',report['river_dependency']=={
        'reference_feature_index':710,'diagnostic_intersections':2,'native_hydro_cells':0,
        'association_approved':False,'crossing_selected':False,'river_candidate_written':False})
    paths=report['sea_paths']
    check('static_water_controls_not_native_navigation',[(k,paths[k]['edges']) for k in ['BlackSea','Marmara','Aegean']]==[
        ('BlackSea',13),('Marmara',67),('Aegean',116)]
        and paths['Aegean']['through_Bosphorus_box'] and paths['Aegean']['through_Dardanelles_box'])
    check('eleven_existing_natural_strait_cuts_attributed',sum(len(v['new_water_cells']) for v in report['existing_natural_strait_repairs'])==11
          and all(v['classification']=='MINIMAL_NATURAL_STRAIT_REPAIR' for v in report['existing_natural_strait_repairs']))
    return {'status':'PASS','checks':checks,'source':SOURCE,'qualification':'bounded_current_source_area_only',
            'initial_measurements_compared':True,'native_or_location_changes':False,'engine_navigation_qualified':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',required=True,type=Path);p.add_argument('--evidence',required=True,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.baseline_root.resolve(),a.evidence.resolve()),indent=2))
