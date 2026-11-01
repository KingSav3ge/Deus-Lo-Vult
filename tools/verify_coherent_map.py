"""Independent actual-native consumer for the coherent b3 region successor.

Imports no producer. Region carrier amendments are bounded explicitly; physical
water/coast/marker/height/roughness/feature protection is not relaxed.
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

from verify_old_world_map import BASELINE, FOLDER, labels, edges, sha, read
import verify_feature_union as feature_union

EXPECTED_AREAS={430:(5782,3880),921:(6097,7999),347:(2061,1553),756:(77,431),822:(120,274),
                1662:(2846,2160),1674:(3013,3699),418:(196,157),799:(345,384)}
EXPECTED_PAIRS={(430,921):1902,(347,756):354,(347,822):153,(1662,1674):686,(418,799):39}
EXPECTED_MAP_SHA='6c490c73f9c91825a142a27f801f6f8efeb794d8c631a15d4c1e5269e8c50419'


def verify(root):
    base=root/FOLDER/'baseline';receipt=read(root/FOLDER/'COHERENT-REGION-CORRECTIONS.json');checks={}
    def check(name,good):
        if not good:raise ValueError(name)
        checks[name]=True
    source_build=read(base/'CURRENT-BUILD.json');old=read(base/'CURRENT-REGION-CROSSWALK.json');rows=read(root/'CURRENT-REGION-CROSSWALK.json')
    original=(base/'map_regions.tga').read_bytes();path=root/'data/world/maps/base/map_regions.tga';raw=path.read_bytes()
    check('exact_b3_build_snapshot_metadata',sha(base/'CURRENT-BUILD.json')=='b8875279a25830ad074cbc473159124587c6ab9b59ed28f388520e3b784bba4c')
    check('exact_b3_crosswalk_snapshot_metadata',sha(base/'CURRENT-REGION-CROSSWALK.json')=='45edac643488fe285635e8daad9bc2ff973ec703118eb74412883d9d5c8813fe')
    check('exact_current_b3_source_and_original_region_bytes',receipt['baseline_commit']==BASELINE and
          hashlib.sha256(original).hexdigest()==receipt['before_sha256']=='ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c')
    check('candidate_matches_exact_reviewed_bytes_and_own_receipt',sha(path)==receipt['after_sha256']==EXPECTED_MAP_SHA)
    check('exact_391_native_inventory',set(p.relative_to(root/'data').as_posix() for p in (root/'data').rglob('*') if p.is_file())==set(source_build['native_data']) and len(source_build['native_data'])==391)
    check('all_389_other_native_files_exact_b3',all(p in {'world/maps/base/map_regions.tga','world/maps/base/map_features.tga'} or
          ((root/'data'/p).stat().st_size==v['bytes'] and sha(root/'data'/p)==v['sha256']) for p,v in source_build['native_data'].items()))
    check('actual_feature_union_and_exact_parent_reversal',feature_union.verify(root,full_references=False)['status']=='PASS_SOURCE_EXPERIMENT')
    before=np.asarray(Image.open(base/'map_regions.tga').convert('RGB'));after=np.asarray(Image.open(path).convert('RGB'))
    check('exact_native_frame_header_trailer',before.shape==after.shape==(2040,4080,3) and len(original)==len(raw)==24969644 and original[:18]==raw[:18] and original[24969618:]==raw[24969618:])
    check('derived_PNG_decoded_pixels_match',np.array_equal(after,np.asarray(Image.open(root/'map_regions.native.png').convert('RGB'))))
    a,b=labels(before,old),labels(after,rows);changed=np.any(before!=after,axis=2);yy,xx=np.where(changed)
    pairs={(int(i),int(j)):int(((a==i)&(b==j)&changed).sum()) for i,j in np.unique(np.column_stack((a[changed],b[changed])),axis=0)}
    check('exact_3134_pixels_and_five_ID_pairs',int(changed.sum())==3134==receipt['changed_pixels'] and pairs==EXPECTED_PAIRS)
    native_changed=sum(i!=j for i,j in zip(original,raw))
    check('exact_9402_raw_channel_bytes',native_changed==9402)
    listed=receipt['pixels'];check('unique_ledger_exact_actual_delta',len(listed)==len({tuple(p['image_xy']) for p in listed})==3134 and
          {(int(x),int(y)) for y,x in zip(yy,xx)}=={tuple(p['image_xy']) for p in listed})
    check('every_ledger_before_after_RGB_independently_matches',all(before[p['image_xy'][1],p['image_xy'][0]].tolist()==p['before_RGB'] and after[p['image_xy'][1],p['image_xy'][0]].tolist()==p['after_RGB'] for p in listed))
    source_comp,n=ndi.label(a==430);sat=(source_comp>0)&(source_comp!=source_comp[1239,3738])
    check('Taif_exact_whole_satellite_not_connector',n==2 and np.array_equal(sat,changed&(a==430)))
    for donor,recipient,expected,city in [(1662,1674,686,(3440,355)),(418,799,39,(3613,880))]:
        cc,n=ndi.label(a==donor);cx,cy=city;sat=(cc>0)&(cc!=cc[cy,cx])
        check('exact_reviewed_inland_satellite_'+str(donor),n==2 and int(sat.sum())==expected and np.array_equal(sat,changed&(a==donor)) and set(map(int,b[sat]))=={recipient})
    marker=np.all(before==0,axis=2)|np.all(before==255,axis=2);water=np.all(before==[41,140,233],axis=2)
    feature=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    protected=ndi.maximum_filter(marker,size=3)|ndi.maximum_filter(np.any(feature!=0,axis=2),size=3)|ndi.maximum_filter(water,size=5)|barrier
    coastal=changed&(a==347)&(b==822);noncoastal=changed&~coastal
    check('noncoastal_changes_have_zero_marker_feature_coast_barrier_hits',not np.any(noncoastal&protected))
    check('coastal_carrier_amendment_has_zero_marker_pixel_feature_barrier_hits',not np.any(coastal&(marker|ndi.maximum_filter(np.any(feature!=0,axis=2),size=3)|barrier)))
    # Recover the approved complete 154-cell coastal body independently from
    # actual labels, including its unchanged white marker, never from a mask
    # supplied by the producer.
    intermediate=a.copy();intermediate[(a==347)&(b==756)]=756
    cc,n=ndi.label(intermediate==347);component=cc==cc[790,3417]
    expected_coastal=coastal.copy();expected_coastal[790,3417]=True
    check('approved_amendment_is_exact_154_cell_coastal_component',n==2 and int(component.sum())==154 and np.array_equal(component,expected_coastal))
    check('all_marker_pixels_and_water_geometry_exact',np.array_equal(np.all(before==0,axis=2),np.all(after==0,axis=2)) and
          np.array_equal(np.all(before==255,axis=2),np.all(after==255,axis=2)) and np.array_equal(water,np.all(after==[41,140,233],axis=2)))
    expected=copy.deepcopy(old)
    for i,(was,now) in EXPECTED_AREAS.items():
        check('baseline_area_'+str(i),old[i-1]['candidate_tiles']==was);expected[i-1]['candidate_tiles']=now
    expected[346]['ports_game_xy']=[];expected[821]['ports_game_xy']=[[3417,1249]]
    check('only_nine_areas_and_one_approved_port_association_change',rows==expected)
    association=receipt['port_association']
    check('exact_declared_unchanged_port_association',association['image_xy']==[3417,790] and association['game_xy']==[3417,1249]
          and association['before_id']==347 and association['after_id']==822 and association['coordinates_or_pixel_moved'] is False and association['historical_site_final'] is False)
    lines=[s for line in (root/'data/world/maps/base/descr_regions.txt').read_text(encoding='utf-8-sig').splitlines() if (s:=line.split(';',1)[0].strip()) and not s.lower().startswith('legion:')]
    defs=[(lines[i],lines[i+1],list(map(int,lines[i+4].split()))) for i in range(len(lines)-8) if re.fullmatch(r'\d{1,3}\s+\d{1,3}\s+\d{1,3}',lines[i+4]) and lines[i+8].startswith('religions')]
    check('all_1874_native_definitions_IDs_RGBs_complete',len(rows)==len(defs)==1874 and defs==[(r['region'],r['settlement'],r['rgb']) for r in rows])
    legal={tuple(r['rgb']) for r in rows}|{(0,0,0),(255,255,255),(41,140,233)}
    counts=np.bincount(b.ravel(),minlength=1875)
    check('legal_palette_every_active_inactive_area_exact',all(tuple(c) in legal for c in np.unique(after.reshape(-1,3),axis=0)) and
          all(int(counts[r['index']])==r['candidate_tiles'] for r in rows) and set(np.unique(a))==set(np.unique(b)))
    # Independent explicit native marker bijection and cardinal affiliation.
    seen=set();towns=ports=0
    for row in rows:
        for kind,positions in [('city',[row['city_game_xy']] if row['city_game_xy'] else []),('port',row['ports_game_xy'])]:
            for x,gy in positions:
                y=2039-gy;color=0 if kind=='city' else 255
                if (x,y) in seen or not np.all(after[y,x]==color):raise ValueError('marker_bijection')
                seen.add((x,y));towns+=kind=='city';ports+=kind=='port'
                if not any(0<=nx<4080 and 0<=ny<2040 and after[ny,nx].tolist()==row['rgb'] for nx,ny in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]):raise ValueError('cardinal_marker_affiliation')
    check('1844_town_625_port_pixel_bijection_and_affiliation',towns==1844 and ports==625 and len(seen)==int(marker.sum())==2469 and all(len(r['ports_game_xy'])<=1 for r in rows))
    check('nine_changed_regions_single_town_components',all(ndi.label(b==i)[1]==1 for i in EXPECTED_AREAS))
    check('Bolu_identity_core_inside_correct_town_connected_district',b[804,3420]==b[804,3429]==756)
    ea,eb=edges(a),edges(b);added=eb-ea;removed=ea-eb
    check('exact_declared_whole_map_adjacency_delta',added==set(map(tuple,receipt['adjacency_added'])) and removed==set(map(tuple,receipt['adjacency_removed'])))
    check('all_547_fixture_assignments_and_positions_preserved',sum(bool(r['owner']) for r in rows)==547 and sha(root/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt')==source_build['native_data']['world/maps/campaign/Ascendance_Editing/descr_strat.txt']['sha256'])
    reverted=after.copy()
    for p in listed:x,y=p['image_xy'];reverted[y,x]=p['before_RGB']
    s=io.BytesIO();Image.fromarray(reverted).save(s,format='TGA',compression=None)
    check('exact_raw_TGA_reversal_including_header_trailer',s.getvalue()==original)
    reverse=(root/'CURRENT-REGION-CROSSWALK.json').read_bytes()
    port=b'[\r\n      [\r\n        3417,\r\n        1249\r\n      ]\r\n    ]'
    for region,was,now in [('Eregli_Province',b'[]',port),('Tios_Province',port,b'[]')]:
        pat=rb'("region": "'+region.encode()+rb'"[\s\S]*?"ports_game_xy": )'+re.escape(was)
        reverse,hits=re.subn(pat,lambda m:m[1]+now,reverse)
        if hits!=1:raise ValueError('crosswalk_reverse_port_tokens')
    for i,(was,now) in EXPECTED_AREAS.items():
        pat=rb'("region": "'+old[i-1]['region'].encode()+rb'"[\s\S]*?"candidate_tiles": )'+str(now).encode()+rb'\b'
        reverse,hits=re.subn(pat,lambda m:m[1]+str(was).encode(),reverse)
        if hits!=1:raise ValueError('crosswalk_reverse_area_tokens')
    check('exact_CRLF_crosswalk_reversal',reverse==(base/'CURRENT-REGION-CROSSWALK.json').read_bytes())
    return {'status':'PASS','baseline_commit':BASELINE,'checks':checks,'changed_pixels':3134,'changed_raw_TGA_bytes':9402,
            'pairs':{f'{i}->{j}':n for (i,j),n in pairs.items()},'protected_cells':int(protected.sum()),
            'amended_region_carrier_cells':154,'unchanged_port_image_xy':[3417,790],
            'adjacency_added':sorted(added),'adjacency_removed':sorted(removed),
            'candidate_map_sha256':sha(path),'source25_integration':'REQUIRED_NOT_WAIVED','editor_opened':False,'native_gameplay_tested':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True,type=Path);a=p.parse_args()
    print(json.dumps(verify(a.root.resolve()),indent=2))
