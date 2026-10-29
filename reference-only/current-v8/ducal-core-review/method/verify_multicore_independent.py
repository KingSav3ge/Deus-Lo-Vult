"""Independent read-only verification for the three-core V8 West Africa overlay.

Uses only reusable parsing, flood-fill and integer-cost helpers from the prior
independent verifier. No builder or build-produced validation is imported.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import zipfile
from collections import Counter
import numpy as np
from PIL import Image

from verify_overlay_independent import sha,decode,records,positions,vote,flood,integer_costs,localisations,owners,VOTE_ORDER

BASE='data/world/maps/base/'
PARENT='DLVA8_EA_Gold_Coast_Bight_07_Region'
IFE='DLVA8R_Ife_Core_Region'
BENIN='DLVA8R_Benin_Core_Region'
EXISTING08='DLVA8_EA_Gold_Coast_Bight_08_Region'
EXISTING12='DLVA8_EA_Gold_Coast_Bight_12_Region'
SEA=(41,140,233)

def run(task,candidate_dir):
    source_dir=task/'source-v8/ascendance-geography-factions-v8'
    overlay=candidate_dir/'overlay'
    checks={};details={}
    original=np.asarray(Image.open(source_dir/(BASE+'map_regions.tga')))
    png=Image.open(candidate_dir/'map_regions.native.png');a=np.asarray(png)
    tga_path=overlay/(BASE+'map_regions.tga');tga=np.asarray(Image.open(tga_path))
    h,w=original.shape[:2]
    checks['native2762x1520_RGB_and_lossless_TGA']=png.mode=='RGB' and png.size==(2762,1520) and original.shape==a.shape and np.array_equal(a,tga)
    header=tga_path.read_bytes()[:18]
    checks['TGA_uncompressed_truecolor24_bottom_origin']=header[1]==0 and header[2]==2 and header[16]==24 and header[17]==0
    olddefs=records(source_dir/(BASE+'descr_regions.txt'));newdefs=records(overlay/(BASE+'descr_regions.txt'))
    oldby={r['id']:r for r in olddefs};newby={r['id']:r for r in newdefs}
    children=[IFE,BENIN]
    checks['1801_to1803_definitions_exact_two_newIDs']=len(olddefs)==1801 and len(newdefs)==1803 and set(newby)-set(oldby)==set(children)
    checks['all_original_definition_fields_and_bytes_preserved']=all(newby.get(k)==v for k,v in oldby.items()) and (overlay/(BASE+'descr_regions.txt')).read_bytes().startswith((source_dir/(BASE+'descr_regions.txt')).read_bytes())
    checks['all_definitionIDs_and_RGB_unique']=len(newby)==len(newdefs)==len({r['rgb'] for r in newdefs})
    checks['two_new_colours_unused_nonreserved']=all(newby[k]['rgb'] not in {r['rgb'] for r in olddefs}|{SEA,(0,0,0),(255,255,255)} and not positions(original,newby[k]['rgb']) for k in children)
    checks['new_townIDs_unique']=all(sum(r['town']==newby[k]['town'] for r in newdefs)==1 for k in children)
    oldcities=positions(original,(0,0,0));newcities=positions(a,(0,0,0));oldports=positions(original,(255,255,255));newports=positions(a,(255,255,255))
    oc,octies=vote(original,olddefs,oldcities);nc,ncties=vote(a,newdefs,newcities)
    op,opties=vote(original,olddefs,oldports);np_,npties=vote(a,newdefs,newports)
    checks['two_added_cities_1779to1781_ports608_exact']=len(oldcities)==1779 and len(newcities)==1781 and oldcities<=newcities and oldports==newports and len(oldports)==608
    checks['every_existing_marker_pixel_and_affiliation_exact']=all(np.array_equal(original[y,x],a[y,x]) and nc[(x,y)]==oc[(x,y)] for x,y in oldcities) and op==np_
    parentcities={p for p,rid in oc.items() if rid==PARENT};parentports={p for p,rid in op.items() if rid==PARENT}
    oldcentre=(2038,1079)
    checks['source_parent_city_and_no_port']=parentcities=={oldcentre} and not parentports
    checks['original_city_3x3_guard_exact']=np.array_equal(original[1078:1081,2037:2040],a[1078:1081,2037:2040])
    footprint=positions(original,oldby[PARENT]['rgb'])|parentcities|parentports
    checks['original_parent_footprint3010']=len(footprint)==3010
    parts={}
    centres={PARENT:oldcentre}
    for rid in [PARENT]+children:
        parts[rid]=positions(a,newby[rid]['rgb'])|{p for p,x in nc.items() if x==rid}|{p for p,x in np_.items() if x==rid}
    for rid in children:
        matching={p for p,x in nc.items() if x==rid}
        checks[rid+'_exactly_one_new_city']=len(matching)==1 and matching<=newcities-oldcities
        if len(matching)==1:
            centres[rid]=next(iter(matching))
            x,y=centres[rid]
            checks[rid+'_city_all_eight_neighbours_own_colour']=all(tuple(int(v) for v in a[y+dy,x+dx])==newby[rid]['rgb'] for dx,dy in VOTE_ORDER)
    union=set().union(*parts.values())
    changed={(int(x),int(y)) for y,x in np.argwhere(np.any(original!=a,axis=2))}
    checks['three_part_union_exact_no_overlap']=union==footprint and sum(map(len,parts.values()))==len(union)
    checks['all_external_pixels_exact']=changed<=footprint
    checks['changed_pixels_exactly_new_children_union']=changed==parts[IFE]|parts[BENIN]
    checks['coastline_water_mask_exact']=np.array_equal(np.all(original==SEA,axis=2),np.all(a==SEA,axis=2))
    reach={}
    for rid,pts in parts.items():
        reached,dist=flood(pts,centres[rid]);reach[rid]=max(dist.values())
        checks[rid+'_cardinal_connected_and_bounded']=reached==pts and 100<=len(pts)<=3500 and reach[rid]<=100
    for name,pts in [('authorized-parent-mask.png',footprint),('changed-pixel-mask.png',changed)]:
        mask=np.asarray(Image.open(candidate_dir/name))
        measured={(int(x),int(y)) for y,x in np.argwhere(mask!=0)}
        checks[name+'_binary_exact']=mask.shape==(h,w) and set(np.unique(mask))=={0,255} and measured==pts
    waste=[r for r in olddefs if r['town']=='wasteland']
    checks['all_four_wastelands_exact']=len(waste)==4 and all(not (positions(original,r['rgb'])&changed) for r in waste)
    # Effective overlay contract, including exact source protection against the ZIP.
    overlay_paths={p.relative_to(overlay).as_posix() for p in overlay.rglob('*') if p.is_file()}
    localization_names=['expanded_geo.txt','historical_campaign_regions_and_settlement_names.txt','imperial_campaign_regions_and_settlement_names.txt','nogarrison_dlv_campaign_regions_and_settlement_names.txt','vanillastyle_dlv_campaign_regions_and_settlement_names.txt']
    expected={BASE+'map_regions.tga',BASE+'descr_regions.txt','data/world/maps/campaign/Ascendance_Editing/descr_regions_and_settlement_name_lookup.txt','NEW-GEOGRAPHIC-REGIONS.csv'}|{'data/text/'+x for x in localization_names}
    checks['only_nine_authorized_overlay_paths']=overlay_paths==expected
    checks['physical_layers_absent_from_overlay']=all(not (overlay/(BASE+x)).exists() for x in ['map_heights.tga','map_ground_types.tga','map_features.tga','map_climates.tga','map_fog.tga','map_roughness.tga','map_trade_routes.tga','descr_terrain.txt'])
    strat='data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
    oldowners=owners(source_dir/strat)
    checks['all547owners_fullscenario_byte_exact']=len(oldowners)==547 and not (overlay/strat).exists()
    checks['all_three_cores_remain_unassigned']=all(rid not in oldowners for rid in [PARENT]+children)
    archive=task/'ascendance-geography-factions-v8.source.zip'
    failures=[];count=0
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            rel=Path(*Path(info.filename).parts[1:]);count+=1;p=source_dir/rel
            if not p.is_file() or hashlib.sha256(z.read(info)).hexdigest()!=sha(p):
                failures.append(rel.as_posix())
    checks['472_frozen_source_files_match_downloadedZIP']=count==472 and not failures
    checks['source_archive_pin_exact']=sha(archive)=='a8edeed54bb3e4f7064a041373efe0ee09482d68c50f1beb0f98fa51b37ae14f'
    newtowns={newby[rid]['town'] for rid in children}
    for name in localization_names:
        rel='data/text/'+name
        oldloc,oldcounts=localisations(source_dir/rel);newloc,newcounts=localisations(overlay/rel)
        checks[name+'_all_original_bytes_keys_and_values_exact']=(overlay/rel).read_bytes().startswith((source_dir/rel).read_bytes()) and all(newloc.get(k)==v and newcounts[k]==oldcounts[k] for k,v in oldloc.items())
        checks[name+'_two_newregion_and_town_keys_once']=set(newloc)-set(oldloc)==set(children)|newtowns and all(newcounts[k]==1 and newloc[k] for k in set(children)|newtowns)
    lookup='data/world/maps/campaign/Ascendance_Editing/descr_regions_and_settlement_name_lookup.txt'
    lc=Counter(decode(overlay/lookup).split())
    checks['lookup_source_bytes_exact_and_newIDs_once']=(overlay/lookup).read_bytes().startswith((source_dir/lookup).read_bytes()) and all(lc[k]==1 for k in set(children)|newtowns)
    with (source_dir/'NEW-GEOGRAPHIC-REGIONS.csv').open(encoding='utf-8-sig',newline='') as f:
        oldcsv={r['region']:r for r in csv.DictReader(f)}
    with (overlay/'NEW-GEOGRAPHIC-REGIONS.csv').open(encoding='utf-8-sig',newline='') as f:
        csvrows=list(csv.DictReader(f));newcsv={r['region']:r for r in csvrows}
    checks['districtCSV480to482_unique']=len(oldcsv)==480 and len(csvrows)==len(newcsv)==482
    checks['all_other_districtCSV_rows_exact']=all(newcsv.get(k)==v for k,v in oldcsv.items() if k!=PARENT)
    checks['parent_CSV_non_geometric_payload_exact']=all(newcsv[PARENT][k]==v for k,v in oldcsv[PARENT].items() if k not in {'tiles','maximum_city_cardinal_steps','boundary_basis'})
    for rid in [PARENT]+children:
        row=newcsv[rid];x,y=centres[rid]
        checks[rid+'_CSV_footprint_city_reach_owner_exact']=int(row['tiles'])==len(parts[rid]) and int(row['maximum_city_cardinal_steps'])==reach[rid] and [int(row['city_x']),int(row['city_y'])]==[x,h-1-y] and row['owner']==''
    heights=np.asarray(Image.open(source_dir/(BASE+'map_heights.tga')))[1::2,1::2,0]
    ground=np.asarray(Image.open(source_dir/(BASE+'map_ground_types.tga')))[1::2,1::2]
    features=np.asarray(Image.open(source_dir/(BASE+'map_features.tga')))
    for rid in children:
        x,y=centres[rid]
        checks[rid+'_source_centre_positive_height_ground_and_no_feature']=int(heights[y,x])>0 and tuple(int(v) for v in ground[y,x]) in {(0,128,0),(128,128,64)} and tuple(int(v) for v in features[y,x])==(0,0,0)
        checks[rid+'_source_entire3x3_ring_grassland_positive_height_no_feature']=bool(np.all(heights[y-1:y+2,x-1:x+2]>0) and np.all(ground[y-1:y+2,x-1:x+2]==(0,128,0)) and np.all(features[y-1:y+2,x-1:x+2]==0))
    # Recompute all three cardinal shortest paths with exact scaled-integer costs.
    priority=[PARENT,IFE,BENIN]
    costs={rid:integer_costs(footprint,centres[rid],heights) for rid in priority}
    expected_parts={rid:set() for rid in priority};ties=[]
    for p in footprint:
        best=min(priority,key=lambda rid:costs[rid][p]);expected_parts[best].add(p)
        if sum(costs[rid][p]==costs[best][p] for rid in priority)>1:
            ties.append(p)
    difference={rid:expected_parts[rid]^parts[rid] for rid in priority}
    checks['independent_integer_terrain_geodesic_reproduction_exact']=not any(difference.values())
    details['integer_terrain_reproduction']={'cost':'5+abs(native height_R step)','tie_priority':priority,'mathematically_equal_cost_pixels':len(ties),'differences_by_region':{rid:[list(p) for p in sorted(v)] for rid,v in difference.items()}}
    # Recalculate core points rather than trusting previously sampled memberships.
    reg=json.loads((task/'regional-audit/ne-registration/registration.json').read_text(encoding='utf-8'))
    sens=json.loads((task/'regional-audit/ne-registration/sensitivity.json').read_text(encoding='utf-8'))
    models=[('main',reg['parameters'])]+[(r['model'],r['parameters']) for r in reg['model_stability']]+[(r['model'],r['parameters']) for r in sens['models']]
    oldpalette={r['rgb']:r['id'] for r in olddefs};newpalette={r['rgb']:r['id'] for r in newdefs}
    model_results=[]
    cores=[('Ile_Ife',[4.56,7.49],{IFE}),('Abomey',[1.99,7.19],{PARENT}),('Benin_City',[5.63,6.34],{BENIN,EXISTING08}),('Old_Oyo',[4.42,8.95],{EXISTING12})]
    for name,p in models:
        matrix=np.array([[p[1],p[2]],[p[4],p[5]]]);offset=np.array([p[0],p[3]])
        for core,ll,allowed in cores:
            xy=np.linalg.solve(matrix,np.array(ll)-offset)+[2000,1050];x,y=np.rint(xy).astype(int)
            oldrid=oldpalette.get(tuple(int(v) for v in original[y,x]),oc.get((x,y)))
            rid=newpalette.get(tuple(int(v) for v in a[y,x]),nc.get((x,y)))
            model_results.append({'model':name,'core':core,'image_xy':xy.tolist(),'sample_image_xy':[int(x),int(y)],'source_region':oldrid,'candidate_region':rid,'allowed_candidate_regions':sorted(allowed),'correct':rid in allowed})
    checks['ten_NE_affine_models_recomputed']=len(models)==10
    for core,ll,allowed in cores:
        checks[core+'_all10_models_correct']=all(r['correct'] for r in model_results if r['core']==core)
    checks['no_Benin_model_in_Ife']=all(r['candidate_region']!=IFE for r in model_results if r['core']=='Benin_City')
    details['model_core_membership']=model_results
    details['model_candidate_regions_by_core']={core:dict(Counter(r['candidate_region'] for r in model_results if r['core']==core)) for core,ll,allowed in cores}
    with (candidate_dir/'stable-id-crosswalk.csv').open(encoding='utf-8-sig',newline='') as f:
        crossrows=list(csv.DictReader(f));crossby={r['result_region']:r for r in crossrows}
    checks['crosswalk_exact_three_unique_resultIDs']=len(crossrows)==len(crossby)==3 and set(crossby)==set(parts)
    checks['crosswalk_all_parentID_town_RGB_coords_counts_and_reach_exact']=all(r['source_region']==PARENT and r['settlement']==newby[rid]['town'] and tuple(map(int,r['rgb'].split(',')))==newby[rid]['rgb'] and [int(r['city_x']),int(r['city_y'])]==[centres[rid][0],h-1-centres[rid][1]] and r['owner']=='' and int(r['footprint_pixels'])==len(parts[rid]) and int(r['coloured_pixels'])==len(positions(a,newby[rid]['rgb'])) and int(r['maximum_cardinal_steps'])==reach[rid] for rid,r in crossby.items())
    plan=json.loads((candidate_dir/'west-africa-refinement-plan.json').read_text(encoding='utf-8'))
    checks['plan_exact_source_parent_and_current_anchors']=plan['source_region']==PARENT and plan['source_footprint_pixels']==len(footprint) and plan['boundary_method']['initial_retained_anchor_image_xy']==list(oldcentre) and plan['boundary_method']['initial_child_anchor_image_xy']==[list(centres[IFE]),list(centres[BENIN])]
    checks['plan_proposed_children_current_centres_and_IDs']=len(plan['proposed_children'])==2 and {r['region'] for r in plan['proposed_children']}==set(children) and all(r['settlement']==newby[r['region']]['town'] and r['approx_core_image_xy']==list(centres[r['region']]) and r['approx_core_game_xy']==[centres[r['region']][0],h-1-centres[r['region']][1]] for r in plan['proposed_children'])
    manifest=json.loads((candidate_dir/'overlay-manifest.json').read_text(encoding='utf-8'))
    checks['manifest_exact_pathset_hashes_sizes']=set(manifest['files'])==overlay_paths and all(sha(source_dir/rel)==m['expected_v8_sha256'] and sha(overlay/rel)==m['candidate_sha256'] and (overlay/rel).stat().st_size==m['bytes'] for rel,m in manifest['files'].items())
    details['counts']={'parent_source_footprint':len(footprint),'changed_pixels':len(changed),'protected_external_pixels':h*w-len(footprint),'result_footprints':{rid:len(pts) for rid,pts in parts.items()},'result_coloured_pixels':{rid:len(positions(a,newby[rid]['rgb'])) for rid in parts},'new_RGB':{rid:newby[rid]['rgb'] for rid in children},'new_cities_game_xy':{rid:[centres[rid][0],h-1-centres[rid][1]] for rid in children},'maximum_cardinal_steps':reach,'existing_marker_ties':{'cities_before':len(octies),'cities_after':len(ncties),'ports_before':len(opties),'ports_after':len(npties)}}
    report={'status':'PASS' if all(checks.values()) else 'ISSUES_FOUND','checks':checks,'failed_checks':[k for k,v in checks.items() if not v],'details':details,'independent_builder_imported':False,'read_only':True,'engine_runtime_tested':False,'historical_frontier_certified':False,'scope':'Three editing cores inside one original 3010-tile parent; not a complete world historical-region certification. Registration model spread is conditional sensitivity, not a confidence interval.','source_map_sha256':sha(source_dir/(BASE+'map_regions.tga')),'candidate_map_sha256':sha(tga_path)}
    (candidate_dir/'independent-verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'failed_checks':report['failed_checks'],'checks_count':len(checks),'counts':details['counts'],'integer_cost_differences':{rid:len(v) for rid,v in difference.items()}},indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task-root',type=Path,default=Path(__file__).resolve().parent)
    parser.add_argument('--candidate',type=Path,default=None)
    args=parser.parse_args();task=args.task_root.resolve()
    run(task,args.candidate.resolve() if args.candidate else task/'deliverable/v8-west-africa-core-review')
