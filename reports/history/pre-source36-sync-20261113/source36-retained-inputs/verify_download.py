"""Verify an extracted review with Python, NumPy and Pillow; no builder cache needed."""
from pathlib import Path
import argparse,hashlib,json,re,struct
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
SEA=(41,140,233)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def run(folder):
    manifest=json.loads((folder/'PACKAGE-CONTENTS.json').read_text(encoding='utf-8'));counts=manifest['counts'];contract=json.loads((folder/'REGION-COUNT-CONTRACT.json').read_text(encoding='utf-8'));frame=contract['frame'];checks={};bad=[]
    for name,meta in manifest['files'].items():
        p=folder/name
        if not(p.is_file() and p.stat().st_size==meta['bytes'] and sha(p)==meta['sha256']):bad.append(name)
    checks['all_manifest_payload_hashes_match']=not bad
    base=folder/'data/world/maps/base';a=np.asarray(Image.open(base/'map_regions.tga').convert('RGB'));h,w=a.shape[:2]
    checks['region_dimensions']=(w,h)==(frame['width'],frame['height'])
    checks['lossless_PNG_matches_engine_TGA']=np.array_equal(a,np.asarray(Image.open(folder/'map_regions.native.png').convert('RGB')))
    current=json.loads((folder/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    palette={tuple(r['rgb']):r['region'] for r in current};checks['unique_registered_RGBs']=len(palette)==counts['region_definitions']
    black=np.all(a==0,axis=2);white=np.all(a==255,axis=2);water=np.all(a==SEA,axis=2);land=~water
    checks['town_port_counts']=int(black.sum())==counts['city_markers'] and int(white.sum())==counts['port_markers']
    code=(a[...,0].astype('uint32')<<16)|(a[...,1].astype('uint32')<<8)|a[...,2]
    legal={(r<<16)|(g<<8)|b for r,g,b in palette}|{0,16777215,(SEA[0]<<16)|(SEA[1]<<8)|SEA[2]}
    checks['exact_registered_region_RGBs_only']=set(map(int,np.unique(code)))<=legal
    failures=[]
    for row in current:
        for kind,positions in [('city',[row['city_game_xy']] if row['city_game_xy'] else []),('port',row['ports_game_xy'])]:
            for x,gy in positions:
                y=h-1-gy;expected=0 if kind=='city' else 255;votes={};cardinal=[]
                if not np.all(a[y,x]==expected):failures.append([row['region'],kind,'position']);continue
                for dy in (-1,0,1):
                    for dx in (-1,0,1):
                        if not(dx or dy) or not(0<=y+dy<h and 0<=x+dx<w):continue
                        colour=tuple(a[y+dy,x+dx]);rid=palette.get(colour)
                        if rid:votes[rid]=votes.get(rid,0)+1
                        if abs(dx)+abs(dy)==1 and rid:cardinal.append(rid)
                own=votes.get(row['region'],0)
                if not own or any(v>=own for k,v in votes.items() if k!=row['region']) or not cardinal or any(k!=row['region'] for k in cardinal):failures.append([row['region'],kind,'affiliation'])
    checks['all_marker_positions_and_local_ID_votes']=not failures
    checks['owned_settlement_count']=sum(bool(r['owner']) and bool(r['city_game_xy']) for r in current)==counts['owned_towns']
    pin_failures=[];byname={r['region']:r for r in current};retired=set(contract['retired_region_IDs'])
    for pin in contract['baseline_marker_pins']:
        row=byname[pin['region']]
        if pin['region'] in retired:
            if row['active'] or row['city_game_xy'] or row['ports_game_xy'] or row['owner']:pin_failures.append([pin['region'],'retired_metadata'])
            continue
        x=pin['game_xy'][0]-frame['crop_left'];y=contract['baseline_dimensions'][1]-1-pin['game_xy'][1]-frame['crop_top'];value=0 if pin['kind']=='city' else 255
        good=0<=x<w and 0<=y<h and bool(np.all(a[y,x]==value)) and row['settlement']==pin['settlement'] and row['owner']==pin['owner']
        good=good and (row['city_game_xy']==[x,h-1-y] if pin['kind']=='city' else [x,h-1-y] in row['ports_game_xy'])
        if not good:pin_failures.append([pin['region'],pin['kind']])
    checks['audited_marker_pins_with_explicit_runtime_amendments']=not pin_failures
    checks['existing547owner_scenario_payload_exact']=sha(folder/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt')==contract['scenario_sha256']
    checks['all1835_V2_definition_IDs_ordered_prefix']=[r['region']for r in current[:len(contract['baseline_region_order'])]]==contract['baseline_region_order']
    mandatory=set(contract.get('mandatory_inactive_wasteland_regions',[]))
    checks['former_population_forest_exclusion_inactive']=all(not r['active'] and r['candidate_tiles']==0 and r['wasteland'] and not r['city_game_xy'] and not r['ports_game_xy'] and not np.any(np.all(a==r['rgb'],axis=2))for r in current if r['region']in mandatory) and mandatory<=set(r['region']for r in current)
    active_codes={(r['rgb'][0]<<16)|(r['rgb'][1]<<8)|r['rgb'][2]for r in current if r['active']}
    checks['active_inactive_RGBs_match_crosswalk']=set(map(int,np.unique(code)))-{0,16777215,(SEA[0]<<16)|(SEA[1]<<8)|SEA[2]}==active_codes

    access=json.loads((folder/'PHYSICAL-ACCESS-CONTRACT.json').read_text(encoding='utf-8'))
    barrier_file=folder/access['mask_path'];barrier=np.asarray(Image.open(barrier_file).convert('L'))==255
    checks['physical_access_mask_hash_frame_and_count']=sha(barrier_file)==access['mask_sha256'] and barrier.shape==(h,w) and int(barrier.sum())==access['barrier_tiles']
    native_ground=np.asarray(Image.open(base/'map_ground_types.tga').convert('RGB'))[1::2,1::2];blocked=np.all(native_ground==(64,64,64),axis=2)&land
    checks['native_impassable_land_exact_audited_physical_mask']=np.array_equal(blocked,barrier)
    wasteland_codes={(r['rgb'][0]<<16)|(r['rgb'][1]<<8)|r['rgb'][2]for r in current if r['wasteland'] and r['active']}
    checks['all_townless_exclusions_inside_physical_mask']=not np.any(np.isin(code,list(wasteland_codes))&~barrier)
    checks['physical_mask_land_only_and_avoids_all_markers']=not np.any(barrier&(water|black|white))
    del native_ground
    ht=np.asarray(Image.open(base/'map_heights.tga').convert('RGB'));nh,nw=ht.shape[:2]
    with (base/'map_heights.hgt').open('rb') as f:header=struct.unpack('<II',f.read(8))
    checks['height_dimensions_and_HGT_length']=(nw,nh)==(2*w+1,2*h+1) and header==(nw,nh) and (base/'map_heights.hgt').stat().st_size==8+4*nw*nh
    values=np.memmap(base/'map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(nh,nw))[::-1]
    terrain=(base/'descr_terrain.txt').read_text(encoding='utf-8-sig');lo=float(re.search(r'min_sea_height\s+(-?[\d.]+)',terrain)[1]);hi=float(re.search(r'max_land_height\s+(-?[\d.]+)',terrain)[1]);different=bad_sign=0
    for y in range(0,nh,64):
        rgb=ht[y:y+64];lm=np.all(rgb==rgb[...,:1],axis=2)&(rgb[...,0]>0);expected=np.empty(lm.shape,'float32')
        expected[lm]=(rgb[...,0][lm].astype('float64')*(hi/255)).astype('float32');expected[~lm]=(lo*(255-rgb[...,2][~lm].astype('float64'))/255).astype('float32')
        v=values[y:y+64];different+=int(np.count_nonzero(v!=expected));bad_sign+=int(np.count_nonzero(~np.isfinite(v)) + np.count_nonzero(v[lm]<=0)+np.count_nonzero(v[~lm]>=0))
    checks['HGT_bottom_up_exact_signed_TGA_decode']=different==bad_sign==0
    native_height=ht[1::2,1::2];native_land=np.all(native_height==native_height[...,:1],axis=2)&(native_height[...,0]>0);checks['region_and_height_native_land_agree']=np.array_equal(land,native_land)
    checks['physical_layer_dimensions']=all(Image.open(base/name).size==size for name,size in [('map_ground_types.tga',(nw,nh)),('map_climates.tga',(nw,nh)),('map_fog.tga',(nw,nh)),('map_features.tga',(w,h)),('map_trade_routes.tga',(w,h)),('map_roughness.tga',(2*w,2*h))])
    build=json.loads((folder/'CURRENT-BUILD.json').read_text(encoding='utf-8'))
    result=dict(status='PASS' if all(checks.values()) else 'FAIL',checks=checks,manifest_file_failures=bad,marker_failures=failures,runtime_tested=build['runtime_tested'],runtime_verified_playable=False)
    print(json.dumps(result,indent=2))
    if result['status']!='PASS':raise SystemExit(1)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--candidate',type=Path,required=True);run(p.parse_args().candidate.resolve())
