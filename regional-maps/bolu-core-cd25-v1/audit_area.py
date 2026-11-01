"""Read-only current-source pilot dependency coverage. Writes scratch evidence only."""
import argparse
from pathlib import Path
import sys,json,zipfile,io,re,hashlib
from collections import deque
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
from pyproj import Geod

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description='Reproduce bounded current cd25 area checks; no candidate is applied')
parser.add_argument('--baseline-root',required=True,type=Path)
parser.add_argument('--output',required=True,type=Path)
args=parser.parse_args()
ROOT=args.baseline_root.resolve();OUT=args.output.resolve()
if OUT.exists():raise ValueError('Output must be a NEW directory')
if OUT.is_relative_to(ROOT/'data'):raise ValueError('No outputs inside active data')
from area_support import tga,hgt,ll_for_nodes,region_xy,identity,RES,stats
from area_dependencies import complete

ROWS=json.loads((ROOT/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
BYNAME={r['region']:r for r in ROWS};BYRGB={tuple(r['rgb']):r for r in ROWS}
SEA=np.array([41,140,233],dtype='u1')
WINDOWS={'land':[3398,775,3511,894],'sea':[3328,776,3426,832]}
base=ROOT/'data/world/maps/base'
expected=json.loads((HERE/'inputs/baseline.json').read_text(encoding='utf-8'))['native_data']
bound={}
for name in ['descr_regions.txt','map_regions.tga','map_features.tga','map_heights.tga','map_heights.hgt','map_ground_types.tga','map_roughness.tga']:
    path=base/name;got=identity(path);assert got==expected['world/maps/base/'+name],name;bound[path.relative_to(ROOT).as_posix()]=got
old=json.loads((HERE/'inputs/baseline.json').read_text(encoding='utf-8'))
for name in ['CURRENT-REGION-CROSSWALK.json','REGION-COUNT-CONTRACT.json','PHYSICAL-ACCESS-CONTRACT.json','validation/world-redraw-v3/physical-barrier-mask.png']:
    got=identity(ROOT/name);assert got==old['metadata'][name],name;bound[name]=got

regions=tga(base/'map_regions.tga');features=tga(base/'map_features.tga')
height=tga(base/'map_heights.tga');signed=hgt(base/'map_heights.hgt')
ground=tga(base/'map_ground_types.tga');rough=tga(base/'map_roughness.tga')
barrier=np.asarray(Image.open(ROOT/'validation/world-redraw-v3/physical-barrier-mask.png'))==255
refs=json.loads((HERE/'REFERENCE-SOURCES.json').read_text(encoding='utf-8'))
for n,v in refs['root_bindings'].items():
    if identity(ROOT/n)!=v:raise ValueError('Wrong source reference: '+n)
z=zipfile.ZipFile(ROOT/refs['method_archive']['path'])
for n,v in refs['method_archive']['members'].items():
    raw=z.read(n)
    if len(raw)!=v['bytes'] or hashlib.sha256(raw).hexdigest()!=v['sha256']:raise ValueError('Wrong raw archive member: '+n)
OUT.mkdir(parents=True)
reference=np.load(io.BytesIO(z.read('grid/reference-land-with-lakes.npy')),allow_pickle=False)
rawland=json.loads(z.read('sources/ne_10m_land.geojson'))
source_dem=np.load(io.BytesIO(z.read('grid/elevation-metres.npy')),allow_pickle=False)
crossings=np.asarray(Image.open(ROOT/'validation/map-refinement-v1/strategic-crossings.png'))==255
channel=np.asarray(Image.open(ROOT/'validation/map-refinement-v1/gameplay-channel-water.png'))==255
definition_lines=[s for line in (base/'descr_regions.txt').read_text(encoding='utf-8-sig').splitlines()
                  if (s:=line.split(';',1)[0].strip()) and not s.lower().startswith('legion:')]
defs=[]
for i in range(len(definition_lines)-8):
    if re.fullmatch(r'\d{1,3}\s+\d{1,3}\s+\d{1,3}',definition_lines[i+4]) and definition_lines[i+8].startswith('religions'):
        defs.append((definition_lines[i],definition_lines[i+1],list(map(int,definition_lines[i+4].split()))))
assert defs==[(r['region'],r['settlement'],r['rgb']) for r in ROWS]

def bfs(mask,start,end):
    if not mask[start] or not mask[end]:return []
    q=deque([start]);seen={start:None};h,w=mask.shape
    while q:
        a=q.popleft()
        if a==end:break
        y,x=a
        for b in [(y-1,x),(y,x-1),(y,x+1),(y+1,x)]:
            if 0<=b[0]<h and 0<=b[1]<w and mask[b] and b not in seen:seen[b]=a;q.append(b)
    if end not in seen:return []
    p=[];a=end
    while a is not None:p.append(a);a=seen[a]
    return p[::-1]

def raster_ne10(box):
    x0,y0,x1,y1=box;out=np.zeros((y1-y0,x1-x0),bool)
    for f in rawland['features']:
        g=f['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        for rings in polys:
            outer=np.asarray(rings[0]);xy=region_xy(outer[:,0],outer[:,1])
            if xy[:,0].max()<x0 or xy[:,0].min()>x1 or xy[:,1].max()<y0 or xy[:,1].min()>y1:continue
            canvas=Image.new('1',(x1-x0,y1-y0));d=ImageDraw.Draw(canvas)
            d.polygon(list(map(tuple,xy-np.array([x0,y0]))),fill=1)
            for hole in rings[1:]:
                a=np.asarray(hole);hxy=region_xy(a[:,0],a[:,1]);d.polygon(list(map(tuple,hxy-[x0,y0])),fill=0)
            out|=np.asarray(canvas,dtype=bool)
    return out

def window(name,box):
    x0,y0,x1,y1=box;im=np.array(regions[y0:y1,x0:x1]);feat=np.array(features[y0:y1,x0:x1])
    water=np.all(im==SEA,axis=2);mark=np.all(im==0,axis=2)|np.all(im==255,axis=2)
    labels=np.zeros(water.shape,dtype=np.int64);unknown=[]
    for rgb in np.unique(im.reshape(-1,3),axis=0):
        key=tuple(rgb);m=np.all(im==rgb,axis=2)
        if key in BYRGB:labels[m]=BYRGB[key]['index']
        elif key not in [tuple(SEA),(0,0,0),(255,255,255)]:unknown.append(list(map(int,rgb)))
    marker_rows=[];expectedmarkers=set()
    for r in ROWS:
        for kind,pp in [('town',[r['city_game_xy']] if r['city_game_xy'] else []),('port',r['ports_game_xy'])]:
            for x,gy in pp:
                y=2039-gy
                if x0<=x<x1 and y0<=y<y1:
                    expectedmarkers.add((x,y));correct=bool(np.all(im[y-y0,x-x0]==(0 if kind=='town' else 255)))
                    labels[y-y0,x-x0]=r['index']
                    cardinal=[];votes={}
                    for dy,dx in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
                        row=BYRGB.get(tuple(regions[y+dy,x+dx]));v=row['index'] if row else 0
                        if v:votes[v]=votes.get(v,0)+1
                        if abs(dx)+abs(dy)==1 and v:cardinal.append(v)
                    affiliation=bool(votes.get(r['index']) and all(v<votes[r['index']] for k,v in votes.items() if k!=r['index']) and cardinal and all(k==r['index'] for k in cardinal))
                    wetneighbors=[[x+dx,y+dy] for dy,dx in [(-1,0),(0,-1),(0,1),(1,0)] if np.all(regions[y+dy,x+dx]==SEA)]
                    marker_rows.append({'region':r['region'],'kind':kind,'image_xy':[x,y],'pixel_contract':correct,'affiliation':affiliation,'wet_neighbors':wetneighbors,'barrier':bool(barrier[y,x]),'height_m':float(signed[2*y+1,2*x+1]),'ground':ground[2*y+1,2*x+1].tolist()})
    actualmarkers={(int(x+x0),int(y+y0)) for y,x in np.argwhere(mark)}
    centre=np.array(signed[2*y0+1:2*y1:2,2*x0+1:2*x1:2]);g=np.array(ground[2*y0+1:2*y1:2,2*x0+1:2*x1:2]);b=barrier[y0:y1,x0:x1]
    gwater=np.zeros(water.shape,bool)
    for color in [[64,0,0],[128,0,0],[196,0,0],[0,0,64]]:gwater|=np.all(g==color,axis=2)
    dry=(~water)&~gwater&~b&~np.all(g==[64,64,64],axis=2)&np.isfinite(centre)&(centre>0)
    rgb=np.array(height[2*y0:2*y1+1,2*x0:2*x1+1]);hh=np.array(signed[2*y0:2*y1+1,2*x0:2*x1+1])
    land=np.all(rgb==rgb[...,:1],axis=2)&(rgb[...,0]>0)
    decoded=np.where(land,rgb[...,0].astype(float)*(9511.272/255),-3122.256*(255-rgb[...,2].astype(float))/255).astype('float32')
    rr=np.array(rough[2*y0:2*y1,2*x0:2*x1])
    ref=reference[y0:y1,x0:x1];mismatch=(~water)!=ref
    fine=raster_ne10(box);fine_difference=fine!=(~water)
    coast=ndi.maximum_filter(water,size=3)!=ndi.minimum_filter(water,size=3)
    nwater,nw=ndi.label(water);nland,nl=ndi.label(~water)
    hydro=np.all(feat==[0,0,255],axis=2)|np.all(feat==[0,255,255],axis=2)|np.all(feat==255,axis=2)
    green=np.all(feat==[0,255,0],axis=2)
    report={'box':box,'regional_cells':water.size,'local_region_ids':len(set(labels.ravel())-{0}),'unknown_RGBs':unknown,
            'local_marker_count':len(marker_rows),'marker_bijection':expectedmarkers==actualmarkers,'marker_pixel_affiliation_failures':[r for r in marker_rows if not r['pixel_contract'] or not r['affiliation']],
            'water_cells':int(water.sum()),'land_cells':int((~water).sum()),'water_components_clipped':nw,'land_components_clipped':nl,
            'accepted_reference_land_disagreements':[[int(x+x0),int(y+y0)] for y,x in np.argwhere(mismatch)],
            'reference_disagreements_on_markers':int((mismatch&mark).sum()),'reference_disagreements_on_strategic_crossings':int((mismatch&crossings[y0:y1,x0:x1]).sum()),
            'NE10_detailed_context_land_differences':int(fine_difference.sum()),'NE10_differences_over_one_tile_from_native_coast':int((fine_difference&~ndi.binary_dilation(coast)).sum()),
            'region_HGT_land_sign_mismatches':int(np.count_nonzero((centre>0)!=(~water))),'ground_water_region_mismatches':int(np.count_nonzero(gwater!=water)),
            'HGT_TGA_node_count':hh.size,'HGT_TGA_bit_mismatches':int(np.count_nonzero(hh.view('u4')!=decoded.view('u4'))),'HGT_nonfinite':int((~np.isfinite(hh)).sum()),
            'roughness_cells':rr.shape[0]*rr.shape[1],'roughness_bad_pixels':int((~np.all(rr==rr[...,:1],axis=2)|(rr[...,0]>47)).sum()),
            'source_barrier_cells':int(b.sum()),'source_barrier_ground_mismatches':int(np.count_nonzero((np.all(g==[64,64,64],axis=2)&~water)!=b)),
            'river_blue_cyan_source_cells':int(hydro.sum()),'hydro_on_native_water':int((hydro&water).sum()),'green_cells':int(green.sum()),'wet_green_cells':int((green&water).sum()),
            'native_centre_height_metres':stats(centre[~water]),'marker_rows':marker_rows,
            'NE10_only_context_difference_pixels':[[int(x+x0),int(y+y0)] for y,x in np.argwhere(fine_difference)]}
    np.save(OUT/(name+'-labels.npy'),labels,allow_pickle=False)
    np.save(OUT/(name+'-water.npy'),water,allow_pickle=False)
    np.save(OUT/(name+'-dry.npy'),dry,allow_pickle=False)
    np.save(OUT/(name+'-fine-land.npy'),fine,allow_pickle=False)
    return report,labels,water,dry

reports={};local={}
for name,box in WINDOWS.items():
    r,*a=window(name,box);reports[name]=r;local[name]=a

box=WINDOWS['land'];x0,y0,x1,y1=box;labels,water,dry=local['land'];core=np.array([3420.3299404471427,804.0259417539678]);ci=np.rint(core).astype(int)
def route_xy(mask,start,end):
    p=bfs(mask,(start[1]-y0,start[0]-x0),(end[1]-y0,end[0]-x0))
    return [[int(x+x0),int(y+y0)] for y,x in p]
epath=route_xy((labels==347)&dry,[3487,871],[3417,790]);bpath=route_xy(dry,ci,[3429,804])
route={'Eregli_actual_dry_same_region_edges':len(epath)-1 if epath else None,'Eregli_path_xy':epath,
       'Bithynium_core_to_inherited_town_physical_dry_edges':len(bpath)-1 if bpath else None,
       'Bithynium_core_region_index':int(labels[ci[1]-y0,ci[0]-x0]),'Bithynium_town_region_index':int(labels[804-y0,3429-x0])}
for name in ['Bithynium_Province','Eregli_Province']:
    r=BYNAME[name];m=labels==r['index'];_,n=ndi.label(m)
    route[name]={'tiles_including_markers':int(m.sum()),'expected_tiles':r['candidate_tiles'],'cardinal_components':n}
# Recompute the recipe from current labels/core, not any old delivery ledger.
yg,xg=np.mgrid[y0:y1,x0:x1];delta=np.array([3429,804])-core
t=np.clip(((xg-core[0])*delta[0]+(yg-core[1])*delta[1])/(delta@delta),0,1)
recipe_mask=(np.hypot(xg-core[0]-t*delta[0],yg-core[1]-t*delta[1])<=3)&(xg>=3414)&(xg<3432)&(yg>=796)&(yg<812)&(labels==347)
changes={'pixels':[{'image_xy':[int(x+x0),int(y+y0)],'before_RGB':[89,189,101]} for y,x in np.argwhere(recipe_mask)]}
protected=ndi.maximum_filter(np.all(regions[y0:y1,x0:x1]==0,axis=2)|np.all(regions[y0:y1,x0:x1]==255,axis=2),size=3)|ndi.maximum_filter(np.any(features[y0:y1,x0:x1]!=0,axis=2),size=3)|ndi.maximum_filter(water,size=5)|barrier[y0:y1,x0:x1]
route['inactive64_all_current_original_RGB']=all(np.array_equal(regions[y,x],p['before_RGB']) for p in changes['pixels'] for x,y in [p['image_xy']])
route['inactive64_current_protection_hits']=sum(bool(protected[y-y0,x-x0]) for p in changes['pixels'] for x,y in [p['image_xy']])
anchors=json.loads((HERE/'inputs/pleiades-anchors.json').read_text(encoding='utf-8'))['places'];anchor_rows=[]
for f in anchors:
    lon,lat=float(f['reprLong']),float(f['reprLat']);xy=region_xy([lon],[lat])[0];x,y=np.rint(xy).astype(int)
    row=BYRGB.get(tuple(regions[y,x]));v=float(signed[2*y+1,2*x+1]);g=ground[2*y+1,2*x+1]
    anchor_rows.append({'id':f['id'],'name':f['title'],'repr_lonlat':[lon,lat],'continuous_image_xy':xy.tolist(),'sample_image_xy':[int(x),int(y)],'region':row['region'] if row else 'marker/water','signed_height':v,'ground':g.tolist(),'barrier':bool(barrier[y,x])})
geod=Geod(ellps='WGS84');identity_distances=[]
for rid,kind,anchor_id in [('Bithynium_Province','town','844879'),('Eregli_Province','town','648614'),('Eregli_Province','port','844944')]:
    row=BYNAME[rid];x,gy=row['city_game_xy'] if kind=='town' else row['ports_game_xy'][0];y=2039-gy
    lon,lat=ll_for_nodes(2*x+1,2*y+1);a=next(x for x in anchors if x['id']==anchor_id)
    _,_,metres=geod.inv(lon,lat,float(a['reprLong']),float(a['reprLat']))
    xy=region_xy([float(a['reprLong'])],[float(a['reprLat'])])[0]
    identity_distances.append({'region':rid,'kind':kind,'anchor':anchor_id,'current_image_xy':[x,y],'current_lonlat':[float(lon),float(lat)],'anchor_offset_projected_m':float(np.linalg.norm(np.array([x,y])-xy)*RES),'anchor_offset_geodesic_m':metres})

# Static local sea routes from actual contracted port's wet cardinal neighbour.
sx0,sy0,sx1,sy1=WINDOWS['sea'];sw=local['sea'][1];wet=next(r for r in reports['sea']['marker_rows'] if r['region']=='Eregli_Province' and r['kind']=='port')['wet_neighbors']
controls={};sea_routes={}
for name,ll in [('BlackSea',[31.5,41.8]),('Marmara',[28.4,40.6]),('Aegean',[26.1,39.9])]:
    xy=np.rint(region_xy([ll[0]],[ll[1]])[0]).astype(int);inside=bool(sx0<=xy[0]<sx1 and sy0<=xy[1]<sy1)
    controls[name]={'lonlat':ll,'image_xy':xy.tolist(),'inside':inside,'water':bool(inside and sw[xy[1]-sy0,xy[0]-sx0])}
    if inside and controls[name]['water']:
        paths=[bfs(sw,(wy-sy0,wx-sx0),(xy[1]-sy0,xy[0]-sx0)) for wx,wy in wet];paths=[p for p in paths if p];path=min(paths,key=len) if paths else []
        pxy=[[int(x+sx0),int(y+sy0)] for y,x in path]
        sea_routes[name]={'edges':len(path)-1 if path else None,'image_path':pxy,'through_Bosphorus_box':any(3368<=x<3382 and 789<=y<805 for x,y in pxy),'through_Dardanelles_box':any(3329<=x<3348 and 812<=y<829 for x,y in pxy)}

report={'source':'cd25dcbf4a99e652f0adf759a3afed986041047a','pilot_inactive':'430d333b3fb3af06d015b07af8b3142efedcc13d','bindings':bound,'definition_crosswalk_exact':len(defs),
        'window_checks':reports,'routes_and_pilot_context':route,'anchors':anchor_rows,'marker_anchor_offsets':identity_distances,'sea_controls':controls,'sea_paths':sea_routes,
        'native_or_source_writes':False,'engine_navigation_qualified':False,'location_coordinates_finalized':False}
complete(ROOT,OUT,report,regions,ground,rough,signed,local,z,source_dem)
(OUT/'AREA-REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
files={p.relative_to(OUT).as_posix():identity(p) for p in sorted(OUT.rglob('*')) if p.is_file()}
receipt={'schema':'dlva-bolu-area/1','source':report['source'],'files':files,
         'source_inputs':{n:identity(HERE/n) for n in ['inputs/baseline.json','inputs/pleiades-anchors.json','REFERENCE-SOURCES.json']},
         'native_writes':False,'candidate_applied':False,'engine_navigation_qualified':False}
(OUT/'AREA-RECEIPT.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({'status':'MEASURED_CURRENT_SOURCE_ONLY','output':str(OUT),'source':report['source'],'windows':{k:v['regional_cells'] for k,v in reports.items()}},indent=2))
