"""Schematic Kizilirmak coverage from the full frozen River geometry.

No native terrain or markers are changed. A discrete Frechet constraint preserves
the entire ordered source instead of shortcutting overlapping curve corridors.
Crossings reuse the explicit existing generic 16-edge policy, not dated sites.
"""
from collections import deque
import hashlib
import heapq
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

FOLDER='validation/old-world-map-v1/kizilirmak'
BOX=(3452,780,3536,853)
CRS='+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over'
RES=5146.083829366276
EDGE=(-9669491.515379231,8491941.965677958)


def derive(root):
    here=root/FOLDER;parent=root/'validation/old-world-map-v1/baseline'
    feature=here/'inputs/FROZEN-KIZILIRMAK-FEATURE.json'
    if hashlib.sha256(feature.read_bytes()).hexdigest()!='108dbff344f100e9a113b6d4694b1fbbfb11125f9bfa8bb03eec837f6ea7955a':raise ValueError('Wrong frozen River geometry')
    source=json.loads(feature.read_text(encoding='utf-8'));assert source['properties']['rivernum']==481 and source['properties']['name']=='Kiz?lirmak'
    if source['geometry']['type']!='MultiLineString' or [len(p) for p in source['geometry']['coordinates']]!=[356]:raise ValueError('Preserve all frozen source parts')
    ll=np.asarray(source['geometry']['coordinates'][0],float)
    fwd=Transformer.from_crs('EPSG:4326',CRS,always_xy=True,force_over=True);px,py=fwd.transform(ll[:,0],ll[:,1]);xy=np.column_stack(((px-EDGE[0])/RES-.5,(EDGE[1]-py)/RES-.5))
    dense=[]
    for a,b in zip(xy[:-1],xy[1:]):
        n=max(1,int(np.ceil(np.linalg.norm(b-a)/.05)));dense.extend(a+(b-a)*np.linspace(0,1,n+1)[:,None])
    dense=np.asarray(dense);ref=np.concatenate((dense[::5],dense[-1:]),axis=0)
    x0,y0,x1,y1=BOX;xx,yy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1));points=np.column_stack((xx.ravel(),yy.ravel()));distance=cKDTree(dense).query(points)[0].reshape(xx.shape)
    regions=np.asarray(Image.open(parent/'map_regions.tga').convert('RGB'));features=np.asarray(Image.open(parent/'map_features.tga').convert('RGB'))
    water=np.all(regions==[41,140,233],axis=2);markers=np.all(regions==0,axis=2)|np.all(regions==255,axis=2)
    barrier=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L'))!=0
    protected=ndi.maximum_filter(markers,size=3)|ndi.maximum_filter(np.any(features!=0,axis=2),size=3)|barrier
    hpath=root/'data/world/maps/base/map_heights.hgt'
    with hpath.open('rb') as f:w,h=struct.unpack('<II',f.read(8))
    if (w,h)!=(8161,4081):raise ValueError('Wrong signed height frame')
    heights=np.memmap(hpath,mode='r',dtype='<f4',offset=8,shape=(h,w))[::-1]
    height=np.asarray(heights[2*y0+1:2*y1:2,2*x0+1:2*x1:2],float)
    allowed=(distance<=2)&~water[y0:y1,x0:x1]&~protected[y0:y1,x0:x1]&(height>0)&np.isfinite(height)
    start_distance=np.linalg.norm(points-xy[0],axis=1).reshape(xx.shape);sy,sx=np.unravel_index(np.argmin(np.where(allowed,start_distance,np.inf)),xx.shape)
    start=(0,int(sy),int(sx));H,W=allowed.shape;N=len(ref)
    goals=allowed&ndi.binary_dilation(water)[y0:y1,x0:x1]&(((xx-ref[-1,0])**2+(yy-ref[-1,1])**2)<=4)
    costs={start:0};previous={start:None};queue=[(0,*start)];end=None
    while queue:
        cost,s,y,x=heapq.heappop(queue);key=(s,y,x)
        if cost!=costs[key]:continue
        if s==N-1 and goals[y,x]:end=key;break
        if s+1<N and (x+x0-ref[s+1,0])**2+(y+y0-ref[s+1,1])**2<=4:
            nk=(s+1,y,x)
            if cost<costs.get(nk,np.inf):costs[nk]=cost;previous[nk]=key;heapq.heappush(queue,(cost,*nk))
        for ny,nx in [(y-1,x),(y,x-1),(y,x+1),(y+1,x)]:
            if 0<=ny<H and 0<=nx<W and allowed[ny,nx] and (nx+x0-ref[s,0])**2+(ny+y0-ref[s,1])**2<=4:
                step=round(1000000*(1+4*distance[ny,nx]**2+(abs(height[ny,nx]-height[y,x])/400)**2))
                nc=cost+step;nk=(s,ny,nx)
                if nc<costs.get(nk,np.inf):costs[nk]=nc;previous[nk]=key;heapq.heappush(queue,(nc,*nk))
    if end is None:raise ValueError('No complete ordered protected route within fixed 2-tile corridor')
    state=[];key=end
    while key is not None:state.append(key);key=previous[key]
    path=[]
    for s,y,x in state[::-1]:
        point=(x+x0,y+y0)
        if not path or point!=path[-1]:path.append(point)
    if len(set(path))!=len(path):raise ValueError('Native route repeats a cell; no silent loop erasure')
    river=np.zeros(water.shape,dtype=bool)
    for x,y in path:river[y,x]=True
    degree=ndi.convolve(river.astype('u1'),np.array([[0,1,0],[1,0,1],[0,1,0]],dtype='u1'))[river]
    if len(path)!=201 or int((degree==1).sum())!=2 or int((degree==2).sum())!=199:raise ValueError('Unexpected coarse ordered topology')
    return path,river,~water,height,dense


def generic_crossings(path,river,land):
    occupied=np.zeros(land.shape,bool);sites=[]
    for y,x in np.argwhere(river):
        x=int(x);y=int(y)
        if occupied[y,x] or (x,y)==path[0]:continue
        y0,y1=max(0,y-3),min(2040,y+4);x0,x1=max(0,x-3),min(4080,x+4)
        banks,n=ndi.label(land[y0:y1,x0:x1]&~river[y0:y1,x0:x1])
        if n<2:continue
        spans=[[(x,y)]]+[[(x,y),(x+dx,y+dy)] for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)] if river[y+dy,x+dx]]
        chosen=None
        for span in spans:
            if path[0] in span:continue
            groups=set()
            for xx,yy in span:
                for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                    bx,by=xx+dx,yy+dy
                    if x0<=bx<x1 and y0<=by<y1 and banks[by-y0,bx-x0]:groups.add(int(banks[by-y0,bx-x0]))
            if len(groups)>=2:chosen=span;break
        if chosen is None:continue
        sites.append({'anchor_image_xy':[x,y],'span_image_xy':[list(p) for p in chosen]})
        q=deque([(x,y,0)]);seen={(x,y)}
        while q:
            xx,yy,d=q.popleft();occupied[yy,xx]=True
            if d>=15:continue
            for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                p=(xx+dx,yy+dy)
                if 0<=p[0]<4080 and 0<=p[1]<2040 and river[p[1],p[0]] and p not in seen:seen.add(p);q.append((*p,d+1))
    return sites


def apply(root,path_to_features,receipt_path):
    original=path_to_features.read_bytes()
    if hashlib.sha256(original).hexdigest()!='d07f1e804df940a851cb83e1a7a7c613022b1432a958ddeedeb1ae857b2dc99e':raise ValueError('Fresh combined European stage required, not a stacked Kizilirmak payload')
    path,river,land,height,dense=derive(root);sites=generic_crossings(path,river,land);cyan={tuple(p) for s in sites for p in s['span_image_xy']}
    if len(sites)!=12 or len(cyan)!=20:raise ValueError('Generic crossing policy changed')
    image=np.array(Image.open(path_to_features).convert('RGB'));pixels=[]
    for x,y in path:
        if image[y,x].tolist()!=[0,0,0]:raise ValueError('River intersects existing feature')
        color=[255,255,255] if (x,y)==path[0] else ([0,255,255] if (x,y) in cyan else [0,0,255])
        pixels.append({'image_xy':[x,y],'before_RGB':[0,0,0],'after_RGB':color});image[y,x]=color
    Image.fromarray(image).save(path_to_features,compression=None)
    result={'baseline_source_commit':'b3b84e4b88bbbea56fdfe12614a154b691132b3d','qualified_parent_candidate':'84c87b9cbfe206e95dd3ffd777f56fb6fdd7b347','before_sha256':hashlib.sha256(original).hexdigest(),'after_sha256':hashlib.sha256(path_to_features.read_bytes()).hexdigest(),'changed_pixels':201,'cartographic_white_source':list(path[0]),'sea_adjacent_terminal':list(path[-1]),'cyan_generic_opportunities':sites,'cyan_pixels':20,'pixels':pixels,'routing_policy':{'reference_corridor_native_tiles':2,'reference_densification_max_step_tiles':.05,'ordered_constraint':'discrete Frechet <=.25tile source advance /2tile bound','native_step_cost':'integer round(1000000*(1+4*nearest_reference_distance_tiles^2+(abs_signed_height_step_m/400)^2)); deterministic state tie order','source':{'feature_array_index':710,'rivernum':481,'name_raw':'Kiz?lirmak'},'generic_crossings':'existing 16-graph-edge opportunity policy, local7x7 distinct banks,1or2cyan cells; no dated/historical site claim'},'all_native_heights_and_markers_unchanged':True,'native_navigation_tested':False,'physical_flow_certified':False}
    receipt_path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');return result
