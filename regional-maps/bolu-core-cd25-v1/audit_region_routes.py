"""Independent marker/terrain-mask route screen; no engine navigation claim.

Palette comes from native descr_regions, not the crosswalk. Routes use cardinal
same-region cells with positive finite centre height, non-water ground and no
physical barrier. A conservative wet-crossing screen is recorded separately;
slope costs and engine movement are NOT inferred.
"""
import argparse
from collections import deque
import hashlib
import json
import re
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd

HERE=Path(__file__).resolve().parent


def identity(path):
    raw=path.read_bytes()
    if raw.startswith(b'version https://git-lfs.github.com/spec/v1'):
        raise ValueError('LFS pointer: '+str(path))
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def definitions(root):
    raw=(root/'data/world/maps/base/descr_regions.txt').read_text(encoding='utf-8-sig')
    lines=[s for line in raw.splitlines() if (s:=line.split(';',1)[0].strip()) and not s.lower().startswith('legion:')]
    return [(lines[i],lines[i+1],list(map(int,lines[i+4].split()))) for i in range(len(lines)-8)
            if re.fullmatch(r'\d{1,3}\s+\d{1,3}\s+\d{1,3}',lines[i+4]) and lines[i+8].startswith('religions')]


def route_info(region,passable,start,finish):
    color,cn=nd.label(region)
    qualified,qn=nd.label(region&passable)
    tc,pc=int(color[start]),int(color[finish])
    tq,pq=int(qualified[start]),int(qualified[finish])
    return dict(color_route=bool(tc>0 and tc==pc),dry_terrain_mask_route=bool(tq>0 and tq==pq),
                color_components=cn,dry_mask_components=qn)


def source_crossing_route(region,dry,wet,start,finish):
    labels,_=nd.label((region&dry)|wet)
    a,b=int(labels[start]),int(labels[finish])
    return bool(a>0 and a==b)


def shortest_cardinal_path(mask,start,finish):
    if not mask[start] or not mask[finish]:return []
    queue=deque([start]);previous={start:None}
    h,w=mask.shape
    while queue:
        y,x=queue.popleft()
        if (y,x)==finish:break
        for ny,nx in [(y-1,x),(y,x-1),(y,x+1),(y+1,x)]:
            if 0<=ny<h and 0<=nx<w and mask[ny,nx] and (ny,nx) not in previous:
                previous[(ny,nx)]=(y,x);queue.append((ny,nx))
    if finish not in previous:return []
    path=[];point=finish
    while point is not None:path.append(point);point=previous[point]
    return path[::-1]


def crossing_owners(labels,green,wet_valid):
    """Only same-region banks qualify; touching another region stays unresolved."""
    components,n=nd.label(green)
    allowed={};ambiguous=[]
    for i in range(1,n+1):
        bridge=components==i
        wet=bridge&wet_valid
        if not wet.any():continue
        # Cardinal source banks and dry bridge carriers, no diagonal affiliation.
        banks=nd.binary_dilation(bridge)&(labels>0)
        owners=set(map(int,np.unique(labels[banks])))
        owners.discard(0)
        if len(owners)==1:
            rid=owners.pop();allowed.setdefault(rid,[]).append(wet)
        else:ambiguous.append(dict(component=i,touching_region_indices=sorted(owners),wet_tiles=int(wet.sum())))
    return allowed,ambiguous


def audit(root,delivery):
    expected=json.loads((HERE/'inputs/baseline.json').read_text(encoding='utf-8'))
    input_paths=['data/world/maps/base/descr_regions.txt','data/world/maps/base/map_regions.tga',
                 'data/world/maps/base/map_ground_types.tga','data/world/maps/base/map_heights.hgt',
                 'data/world/maps/base/map_features.tga']
    for name in input_paths:
        if identity(root/name)!=expected['native_data'][name.removeprefix('data/')]:
            raise ValueError('Wrong source: '+name)
    if identity(root/'CURRENT-REGION-CROSSWALK.json')!=expected['metadata']['CURRENT-REGION-CROSSWALK.json']:
        raise ValueError('Wrong source crosswalk')
    if identity(root/'validation/world-redraw-v3/physical-barrier-mask.png')!=expected['metadata']['validation/world-redraw-v3/physical-barrier-mask.png']:
        raise ValueError('Wrong physical barrier mask')
    native=definitions(root)
    rows=json.loads((root/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    if len(native)!=1874 or native!=[(r['region'],r['settlement'],r['rgb']) for r in rows]:
        raise ValueError('Native definitions/crosswalk mismatch')
    byname={name:i+1 for i,(name,_,_) in enumerate(native)}
    lut=np.zeros(16777216,dtype=np.uint16)
    for i,(_,_,rgb) in enumerate(native,1):lut[int(np.dot(rgb,[65536,256,1]))]=i
    ground=np.asarray(Image.open(root/'data/world/maps/base/map_ground_types.tga').convert('RGB'))[1::2,1::2]
    with (root/'data/world/maps/base/map_heights.hgt').open('rb') as f:
        width,height=struct.unpack('<II',f.read(8))
    if (width,height)!=(8161,4081):raise ValueError('Wrong HGT frame')
    heights=np.memmap(root/'data/world/maps/base/map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(height,width))[::-1][1::2,1::2]
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    water=np.zeros(barrier.shape,dtype=bool)
    for rgb in [[64,0,0],[128,0,0],[196,0,0],[0,0,64]]:water|=np.all(ground==rgb,axis=2)
    grey=np.all(ground==[64,64,64],axis=2)
    dry_passable=(~water)&(~grey)&(~barrier)&np.isfinite(heights)&(heights>0)
    features=np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    green=np.all(features==[0,255,0],axis=2)
    wet_valid=green&water&(~barrier)&np.isfinite(heights)&(heights<0)
    results={}
    for label,region_path in [('baseline',root/'data/world/maps/base/map_regions.tga'),
                              ('candidate',delivery/'candidate/map_regions.tga')]:
        image=np.asarray(Image.open(region_path).convert('RGB'))
        code=image.astype(np.uint32)@np.array([65536,256,1],dtype=np.uint32)
        labels=lut[code]
        actual_city=set(map(tuple,np.argwhere(np.all(image==0,axis=2))))
        actual_port=set(map(tuple,np.argwhere(np.all(image==255,axis=2))))
        expected_city=set();expected_port=set();bad_votes=[]
        for r in rows:
            rid=byname[r['region']]
            for kind,locations in [('city',[r['city_game_xy']] if r['city_game_xy'] else []),('port',r['ports_game_xy'])]:
                for x,gy in locations:
                    y=2039-gy
                    (expected_city if kind=='city' else expected_port).add((y,x))
                    votes={};cardinal=[]
                    for dy,dx in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
                        v=int(labels[y+dy,x+dx])
                        if v:votes[v]=votes.get(v,0)+1
                        if abs(dx)+abs(dy)==1 and v:cardinal.append(v)
                    if (not votes.get(rid) or any(n>=votes[rid] for i,n in votes.items() if i!=rid)
                            or not cardinal or any(i!=rid for i in cardinal)):
                        bad_votes.append([r['region'],kind,[x,gy]])
        if (len(expected_city)!=1844 or len(expected_port)!=625 or actual_city!=expected_city
                or actual_port!=expected_port or bad_votes):raise ValueError('Marker bijection/affiliation mismatch')
        for r in rows:
            rid=byname[r['region']]
            for x,gy in ([r['city_game_xy']] if r['city_game_xy'] else [])+r['ports_game_xy']:
                labels[2039-gy,x]=rid
        bridge_masks,ambiguous_bridges=crossing_owners(labels,green,wet_valid)
        slices=nd.find_objects(labels,max_label=1874)
        ports=[]
        for r in rows:
            if not r['ports_game_xy']:continue
            rid=byname[r['region']];sy,sx=slices[rid-1]
            region=labels[sy,sx]==rid
            tx,tgy=r['city_game_xy'];ty=2039-tgy
            for px,pgy in r['ports_game_xy']:
                py=2039-pgy;start=(ty-sy.start,tx-sx.start);finish=(py-sy.start,px-sx.start)
                dry=route_info(region,dry_passable[sy,sx],start,finish)
                augmented=region&dry_passable[sy,sx]
                for mask in bridge_masks.get(rid,[]):augmented|=mask[sy,sx]
                connected,_=nd.label(augmented);a,b=int(connected[start]),int(connected[finish])
                # A second explicit design interpretation allows unassigned,
                # approved wet-green cells even when other regions touch their
                # banks. No other region's colored land may be traversed.
                shared_route=source_crossing_route(region,dry_passable[sy,sx],wet_valid[sy,sx],start,finish)
                ports.append(dict(region=r['region'],town_game_xy=[tx,tgy],port_game_xy=[px,pgy],
                                  **dry,with_documented_same_region_wet_crossings=bool(a>0 and a==b),
                                  with_source_wet_green_cells_only=shared_route,
                                  town_mask_passable=bool(dry_passable[ty,tx]),port_mask_passable=bool(dry_passable[py,px])))
        results[label]=dict(region_native_identity=identity(region_path),definition_palette_source='native descr_regions.txt',
                            definition_crosswalk_join_count=1874,city_marker_bijection=1844,port_marker_bijection=625,
                            local_affiliation_failures=bad_votes,ambiguous_wet_crossing_components=ambiguous_bridges,
                            port_regions=ports)
        # A reviewable concrete dry path for the changed donor region, generated
        # with a deque rather than reusing component labeling or producer paths.
        path=shortest_cardinal_path((labels==347)&dry_passable,(871,3487),(790,3417))
        if not path:raise ValueError('No independently traced Ereğli dry path')
        for one,two in zip(path,path[1:]):
            if abs(one[0]-two[0])+abs(one[1]-two[1])!=1:raise ValueError('Noncardinal route edge')
        results[label]['eregli_dry_path']=dict(image_xy=[[x,y] for y,x in path],
                    cardinal_graph_steps=len(path)-1,finite_positive_height_all=bool(all(np.isfinite(heights[y,x]) and heights[y,x]>0 for y,x in path)),
                    minimum_centre_height_m=float(min(heights[y,x] for y,x in path)),
                    interpretation='Unweighted cardinal dry raster path; not gameplay travel time, clearance or native movement.')
    before={r['region']:r for r in results['baseline']['port_regions']}
    after={r['region']:r for r in results['candidate']['port_regions']}
    regressions=[name for name,r in before.items() if r['dry_terrain_mask_route'] and not after[name]['dry_terrain_mask_route']]
    unresolved=[name for name,r in after.items() if not r['dry_terrain_mask_route']]
    crossing_unresolved=[name for name,r in after.items() if not r['with_documented_same_region_wet_crossings']]
    crossing_regressions=[name for name,r in before.items() if r['with_documented_same_region_wet_crossings']
                          and not after[name]['with_documented_same_region_wet_crossings']]
    source_regressions=[name for name,r in before.items() if r['with_source_wet_green_cells_only']
                       and not after[name]['with_source_wet_green_cells_only']]
    eregli=after['Eregli_Province']
    if regressions or crossing_regressions or source_regressions or not eregli['dry_terrain_mask_route']:raise ValueError('Candidate terrain-mask route regression')
    return dict(status='PASS_NO_DRY_TERRAIN_MASK_ROUTE_REGRESSIONS',baseline_commit=expected['commit'],
                scope='native definition join, explicit marker bijection and independent terrain-mask connectivity screen',
                coordinate_convention='image_y=2039-game_y',input_identities={p:identity(root/p) for p in input_paths},
                candidate_regions=625,mask_route_regressions=regressions,
                baseline_dry_mask_routes=sum(r['dry_terrain_mask_route'] for r in before.values()),
                candidate_dry_mask_routes=sum(r['dry_terrain_mask_route'] for r in after.values()),
                dry_mask_nonroutes_requiring_interpretation=unresolved,
                baseline_with_same_region_wet_crossings=sum(r['with_documented_same_region_wet_crossings'] for r in before.values()),
                candidate_with_same_region_wet_crossings=sum(r['with_documented_same_region_wet_crossings'] for r in after.values()),
                wet_crossing_route_regressions=crossing_regressions,
                unresolved_even_with_conservative_wet_crossings=crossing_unresolved,
                baseline_with_source_wet_green_cells_only=sum(r['with_source_wet_green_cells_only'] for r in before.values()),
                candidate_with_source_wet_green_cells_only=sum(r['with_source_wet_green_cells_only'] for r in after.values()),
                source_crossing_route_regressions=source_regressions,
                unresolved_with_source_wet_green_cells_only=[name for name,r in after.items() if not r['with_source_wet_green_cells_only']],
                eregli_route=eregli,results=results,
                limitations=['This is a cardinal raster connectivity screen, not observed habitability or engine navigation.',
                             'The mask excludes ground-water cells, grey impassable terrain and the audited physical barrier, and requires positive finite signed centre height.',
                             'No slope/army clearance, path costs, sea navigation or engine rules are modeled.',
                             'Wet crossing screen allows only source green components whose cardinal banks touch one region, with water ground and negative finite height. Multi-region banks remain unresolved.',
                             'A separate source-crossing profile allows all approved wet-green WATER cells, but never traverses another region\'s colored land or assigns the crossing to a polity. This is still not engine-navigation proof.',
                             'No town, port, ownership, source or installed/cache changes. Downstream location/faction finalization remains held.'],
                editor_or_native_navigation_tested=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',required=True,type=Path);p.add_argument('--delivery',required=True,type=Path)
    args=p.parse_args()
    print(json.dumps(audit(args.baseline_root.resolve(),args.delivery.resolve()),indent=2))
