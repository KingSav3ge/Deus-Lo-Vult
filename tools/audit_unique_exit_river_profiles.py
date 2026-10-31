"""Read-only centre-height diagnostics on unchanged tree paths to a unique water terminal.

Cardinal raster profiles are not observed river flow, access or game behavior.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image
from audit_height_seams import open_hgt

RIVER = {(0,0,255),(0,255,255),(255,255,255)}


def source_path(features, anchor, water):
    x,y=anchor;h,w=features.shape[:2]
    if water.shape!=(h,w) or not (0<=x<w and 0<=y<h) or tuple(features[y,x])!=(255,255,255):
        raise ValueError('Anchor must be a white source on a matching region grid')
    root=(x,y);graph={};pending=deque([root]);queued={root}
    while pending:
        current=pending.popleft();x,y=current
        adjacent=[(nx,ny) for nx,ny in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]
                  if 0<=nx<w and 0<=ny<h and tuple(features[ny,nx]) in RIVER]
        graph[current]=adjacent
        for q in adjacent:
            if q not in queued:queued.add(q);pending.append(q)
    if sum(map(len,graph.values()))//2 != len(graph)-1:
        raise ValueError('River component is not a tree')
    if sum(tuple(features[y,x])==(255,255,255) for x,y in graph)!=1:
        raise ValueError('Multiple source markers in component')
    exits=[]
    for (x,y),adjacent in graph.items():
        if (x,y)==root or len(adjacent)>1:continue
        if any(water[ny,nx] for nx,ny in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]
               if 0<=nx<w and 0<=ny<h):exits.append((x,y))
    if len(exits)!=1:raise ValueError('Component has no unique water-adjacent terminal')
    parents={root:None};pending=deque([root])
    while pending:
        current=pending.popleft()
        for q in graph[current]:
            if q not in parents:parents[q]=current;pending.append(q)
    path=[];current=exits[0]
    while current is not None:path.append(current);current=parents[current]
    return path[::-1]


def profile(heights, path):
    values=np.array([heights[2*y+1,2*x+1] for x,y in path],dtype='float64')
    if not np.isfinite(values).all():raise ValueError('Nonfinite path heights')
    rises=np.diff(values);i=int(np.argmax(rises))
    return {'sampled_node_count':len(values),'centre_heights':values.tolist(),
            'maximum_positive_centre_step':max(0.,float(rises[i])),
            'total_positive_centre_rise':float(np.maximum(rises,0).sum()),
            'positive_centre_step_count':int(np.count_nonzero(rises>0)),
            'largest_step_from_region_xy':list(path[i]),'largest_step_to_region_xy':list(path[i+1])}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--anchor',type=int,nargs=2,action='append',required=True)
    args=p.parse_args();base=Path('data/world/maps/base')
    def sha(path):
        with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    if sha(args.source/base/'map_features.tga')!=sha(args.candidate/base/'map_features.tga'):
        raise ValueError('This comparison requires byte-identical feature geometry')
    if sha(args.source/base/'map_regions.tga')!=sha(args.candidate/base/'map_regions.tga'):
        raise ValueError('This comparison requires byte-identical region water geometry')
    features=np.asarray(Image.open(args.source/base/'map_features.tga').convert('RGB'))
    regions=np.asarray(Image.open(args.source/base/'map_regions.tga').convert('RGB'))
    water=np.all(regions==[41,140,233],axis=2)
    before=open_hgt(args.source/base/'map_heights.hgt');after=open_hgt(args.candidate/base/'map_heights.hgt')
    if before.shape!=after.shape or before.shape!=(2*features.shape[0]+1,2*features.shape[1]+1):
        raise ValueError('Height node grids disagree with region features')
    rows=[]
    for anchor in args.anchor:
        path=source_path(features,anchor,water)
        rows.append({'source_anchor_region_xy':anchor,'path_region_xy':[list(xy) for xy in path],
                     'before':profile(before,path),'after':profile(after,path)})
    result={'profiles':rows,'inputs':{'features_sha256':sha(args.source/base/'map_features.tga'),
            'regions_sha256':sha(args.source/base/'map_regions.tga'),
            'before_HGT_sha256':sha(args.source/base/'map_heights.hgt'),
            'after_HGT_sha256':sha(args.candidate/base/'map_heights.hgt')},'native_tested':False,
            'scope':'Cartographic anchor-to-unique-water-terminal tree path, sampling region-centre HGT values. Off-path branches excluded; cycles, multiple sources or ambiguous exits rejected; green crossings excluded. No flow, access, surveyed height or playability inferred.'}
    print(json.dumps(result,indent=2))
