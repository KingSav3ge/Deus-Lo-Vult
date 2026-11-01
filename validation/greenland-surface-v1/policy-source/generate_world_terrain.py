"""Prepare and build one physical grid for the approved world-map redraw.

--prepare writes only geographic preprocessing arrays in ../grid and reports
here. --build additionally writes physical rasters to ../world-candidate, after
the root build has supplied final land/playable/context/wasteland masks. No
installed or frozen source is ever modified. DEM metres, climate categories and
hydrography all use world_grid.Grid's one inverse projection.
"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import argparse
import gc
import hashlib
import json
import math
import re
from collections import Counter
from functools import lru_cache

import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT),str(ROOT/'.python-deps'),str(ROOT.parent/'americas-region-map/.python-deps')]
from scipy import ndimage as ndi
from world_grid import Grid,draw_geographic_polygons,reference_masks
from physical_sampling import TerrariumSampler,KoppenSampler,CACHE
from m2_physical_encoding import GROUND,FEATURES,write_height_pair,categorical_tile_to_nodes

GRID=ROOT/'grid'
SOURCE=ROOT/'source-current-v8'
DEFAULT_BASE=ROOT/'world-candidate/data/world/maps/base'
CROSS=ndi.generate_binary_structure(2,1)
DEEP_PADDING=-3122.256
FIELD_CONTRACT_VERSION=3

def js(path,data):
    Path(path).parent.mkdir(parents=True,exist_ok=True)
    Path(path).write_text(json.dumps(data,indent=2,default=lambda x:x.item() if hasattr(x,'item') else str(x))+'\n',encoding='utf-8')

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):
            h.update(b)
    return h.hexdigest()

def fingerprint(grid):
    c={k:grid.config[k] for k in ['proj_string','region_dimensions','metres_per_projected_pixel','projected_top_left_edge']}
    return hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()

def source_features(name):
    return json.loads((CACHE/'natural-earth'/name).read_text(encoding='utf-8'))['features']

def inverse_rows(grid,start,stop,physical=False):
    # Explicit broadcasting also works with pre-fix Grid.inverse versions.
    xs=(np.arange(2*grid.w+1)-1)/2 if physical else np.arange(grid.w)
    ys=(np.arange(start,stop)-1)/2 if physical else np.arange(start,stop)
    xx,yy=np.broadcast_arrays(xs[None,:],ys[:,None])
    lon,lat=grid.inverse(xx,yy)
    return np.asarray(lon),np.asarray(lat)

def valid_dem_domain(lon,lat):
    # Geographic branches may extend past +/-180 in the one +over projection.
    # Source pixel longitudes wrap only for reading the global XYZ cache.
    receipt=json.loads((CACHE/'source-receipt.json').read_text(encoding='utf-8'))['terrarium']
    ys=receipt['y_tiles_inclusive'];n=2**receipt['zoom']*256
    # Leave enough room for both bilinear source-pixel neighbours at the cache's
    # southern edge. Northern indices clamp safely to the first global row.
    bottom=((ys[1]+1)*256-.5001)/n
    minimum_lat=float(np.rad2deg(np.arctan(np.sinh(np.pi*(1.-2.*bottom)))))
    finite=np.isfinite(lon)&np.isfinite(lat)
    x=np.mod(np.where(finite,lon,0)+180,360)/360*n-.5
    ix=np.floor(x).astype('int64');xa=(ix%n)//256;xb=((ix+1)%n)//256
    available=np.array(receipt['x_tiles'])
    return finite&(lat>=minimum_lat)&(lat<=85.05112878)&np.isin(xa,available)&np.isin(xb,available)

def physical_polygons(grid,features,selector=None,physical=False):
    """Render continuous geographic branches without tearing a ring at a meridian.

    Two <360-degree longitude windows cover all reference-mask branches, including
    Bering/Pacific edge context. Intersecting final coast masks selects the visible
    physical footprint; no country tag is used to classify lakes or glaciers.
    """
    a=draw_geographic_polygons(grid,features,selector,[-240,-90,-90,90],physical)
    a|=draw_geographic_polygons(grid,features,selector,[-90,-90,180,90],physical)
    return a

def natural_masks(grid):
    lakes=source_features('ne_50m_lakes.geojson')
    glaciers=source_features('ne_50m_glaciated_areas.geojson')
    lake_selector=lambda p:p.get('featurecla')!='Reservoir'
    lake=physical_polygons(grid,lakes,lake_selector)
    ice=physical_polygons(grid,glaciers)
    np.save(GRID/'natural-lakes.npy',lake);np.save(GRID/'glaciated.npy',ice)
    reference=np.load(GRID/'reference-land.npy')
    assert reference.shape==(grid.h,grid.w)
    reference_hydro=reference&~lake
    np.save(GRID/'reference-land-with-lakes.npy',reference_hydro)
    for name in ['americas-land','oldworld-land']:
        p=GRID/(name+'.npy')
        if p.exists():
            np.save(GRID/(name+'-with-lakes.npy'),np.load(p)&~lake)
    print(json.dumps({'phase':'natural_hydro_native_ready','lake_polygon_tiles':int(lake.sum()),'lake_cut_from_reference_land':int((lake&reference).sum()),'reference_land_after_lakes':int(reference_hydro.sum()),'modern_reservoirs_excluded':sum(f['properties'].get('featurecla')=='Reservoir' for f in lakes)}),flush=True)
    # Direct high-resolution polygon sampling, then enforce native tile centres.
    lake_nodes=physical_polygons(grid,lakes,lake_selector,physical=True)
    ice_nodes=physical_polygons(grid,glaciers,physical=True)
    np.save(GRID/'natural-lakes.nodes.npy',lake_nodes);np.save(GRID/'glaciated.nodes.npy',ice_nodes)
    shared=reference_masks(grid,physical=True)
    nodes=shared['land'];del shared
    nodes&=~lake_nodes
    mismatch=int(np.count_nonzero(nodes[1::2,1::2]!=reference_hydro))
    nodes[1::2,1::2]=reference_hydro
    np.save(GRID/'reference-land-with-lakes.nodes.npy',nodes)
    return {'natural_lake_features':sum(lake_selector(f['properties']) for f in lakes),'reservoir_features_excluded':sum(not lake_selector(f['properties']) for f in lakes),'natural_lake_polygon_native_tiles':int(lake.sum()),'reference_land_tiles_before':int(reference.sum()),'reference_land_tiles_after':int(reference_hydro.sum()),'glacier_native_tiles':int(ice.sum()),'node_coast_centre_rounding_repairs':mismatch,'reference_node_land':int(nodes.sum())}

def sample_fields(grid,chunk):
    sampler=TerrariumSampler();climate=KoppenSampler()
    records={}
    for physical,suffix,height,width in [(False,'',grid.h,grid.w),(True,'.nodes',2*grid.h+1,2*grid.w+1)]:
        dem=np.lib.format.open_memmap(GRID/f'elevation-metres{suffix}.npy',mode='w+',dtype='float32',shape=(height,width))
        valid=np.lib.format.open_memmap(GRID/f'dem-sampled{suffix}.npy',mode='w+',dtype='bool',shape=(height,width))
        kg=np.lib.format.open_memmap(GRID/f'koppen-class{suffix}.npy',mode='w+',dtype='uint8',shape=(height,width))
        gaps=np.lib.format.open_memmap(GRID/f'koppen-gap-source-pixels{suffix}.npy',mode='w+',dtype='float32',shape=(height,width))
        sampled=0;filled=0;unresolved=0;minimum=float('inf');maximum=float('-inf')
        for y in range(0,height,chunk):
            stop=min(height,y+chunk);lon,lat=inverse_rows(grid,y,stop,physical)
            ok=valid_dem_domain(lon,lat);d=np.full(ok.shape,DEEP_PADDING,dtype='float32')
            d[ok]=sampler.sample(lon[ok],lat[ok]);valid[y:stop]=ok;dem[y:stop]=d
            c=np.zeros(ok.shape,dtype='uint8');dist=np.full(ok.shape,np.inf,dtype='float32')
            if ok.any():
                ids,present,dd=climate.sample(lon[ok],lat[ok],max_fill_pixels=3)
                c[ok]=ids;dist[ok]=dd;filled+=int(((~present)&(ids>0)).sum());unresolved+=int((ids==0).sum())
                minimum=min(minimum,float(d[ok].min()));maximum=max(maximum,float(d[ok].max()))
            kg[y:stop]=c;gaps[y:stop]=dist;sampled+=int(ok.sum())
            if y==0 or stop==height or stop%(chunk*8)==0:
                print(json.dumps({'phase':'sample_float_fields','grid':'physical_nodes' if physical else 'region_centres','rows_done':stop,'rows_total':height}),flush=True)
        for a in [dem,valid,kg,gaps]:
            a.flush()
        records[suffix or 'centres']={'sampled_points':sampled,'explicit_deep_padding_points':height*width-sampled,'padding_metres':DEEP_PADDING,'sampled_minimum_metres':minimum,'sampled_maximum_metres':maximum,'climate_nearshore_filled_points_all_geometry':filled,'climate_unresolved_points_including_ocean':unresolved}
        del dem,valid,kg,gaps;gc.collect()
    # Shared nodes at odd indices and tile-centre samples must be one field.
    centre=np.load(GRID/'elevation-metres.npy',mmap_mode='r');nodes=np.load(GRID/'elevation-metres.nodes.npy',mmap_mode='r')
    records['centre_node_exact']=bool(np.array_equal(centre,nodes[1::2,1::2]))
    assert records['centre_node_exact'],'Native and physical-centre DEM fields disagree'
    return records

def fill_land_climate_gaps(grid):
    """Resolve tiny coastal raster disagreements explicitly, never ocean-wide."""
    climate=KoppenSampler();report={}
    for physical,suffix in [(False,''),(True,'.nodes')]:
        land=np.load(GRID/f'reference-land-with-lakes{suffix}.npy',mmap_mode='r')
        kg=np.load(GRID/f'koppen-class{suffix}.npy',mmap_mode='r+')
        gap=np.load(GRID/f'koppen-gap-source-pixels{suffix}.npy',mmap_mode='r+')
        yy,xx=np.where(land&(kg==0));tx=(xx-1)/2 if physical else xx;ty=(yy-1)/2 if physical else yy
        lon,lat=grid.inverse(tx,ty)
        ids,present,dist=climate.sample(lon,lat,max_fill_pixels=8)
        good=ids>0;kg[yy[good],xx[good]]=ids[good];gap[yy[good],xx[good]]=dist[good];kg.flush();gap.flush()
        report[suffix or 'centres']={'land_points_before':len(xx),'land_points_filled':int(good.sum()),'land_points_still_unresolved':int((~good).sum()),'maximum_filled_source_pixel_distance':float(dist[good].max()) if good.any() else 0.,'filled_classes':{str(climate.labels[int(k)]):int((ids==k).sum()) for k in np.unique(ids[good])},'source_pixel_gap_limit':8,'points':[{'image_xy':[int(x),int(y)],'longitude_latitude':[float(lo),float(la)],'source_pixel_distance':float(d),'class':climate.labels[int(k)]} for x,y,lo,la,d,k in zip(xx,yy,lon,lat,dist,ids)]}
        del land,kg,gap
    assert np.array_equal(np.load(GRID/'koppen-class.npy'),np.load(GRID/'koppen-class.nodes.npy',mmap_mode='r')[1::2,1::2])
    report['policy']='After the standard3-source-pixel nearest-class fill, apply an explicitly recorded maximum8-source-pixel fill ONLY to unresolved shared-coast land; modern figure categories, not medieval climate reconstruction.'
    js(HERE/'land-coast-climate-fallback.json',report)
    return {k:{key:value for key,value in v.items() if key!='points'} if isinstance(v,dict) else v for k,v in report.items()}

def segment_clip(a,b,bounds):
    # Liang-Barsky segment clipping in geographic coordinates.
    x0,y0=a;x1,y1=b;dx=x1-x0;dy=y1-y0;lo,hi=0.,1.
    for p,q in [(-dx,x0-bounds[0]),(dx,bounds[2]-x0),(-dy,y0-bounds[1]),(dy,bounds[3]-y0)]:
        if abs(p)<1e-15:
            if q<0:return None
        else:
            r=q/p
            if p<0:lo=max(lo,r)
            else:hi=min(hi,r)
            if lo>hi:return None
    return (x0+lo*dx,y0+lo*dy),(x0+hi*dx,y0+hi*dy)

def cardinal_line(a,b):
    x0,y0=a;x,y=a;tx,ty=b;dx=tx-x0;dy=ty-y0;sx=int(np.sign(dx));sy=int(np.sign(dy))
    yield x,y
    while (x,y)!=(tx,ty):
        if x==tx:y+=sy
        elif y==ty:x+=sx
        elif abs((x+sx-x0)*dy-(y-y0)*dx)<=abs((x-x0)*dy-(y+sy-y0)*dx):x+=sx
        else:y+=sy
        yield x,y

def river_graph_sources(mask,land,elevation):
    label,n=ndi.label(mask,CROSS);sizes=np.bincount(label.ravel());sizes[0]=0
    neighbour_count=ndi.convolve(mask.astype('uint8'),CROSS.astype('uint8'),mode='constant')-mask.astype('uint8')
    endpoints=mask&(neighbour_count<=1)
    water_adj=ndi.binary_dilation(~land,structure=CROSS)
    sources=[]
    # Give each cartographic component a white source marker at its highest
    # sampled endpoint; it is a game graph anchor, not a surveyed headwater.
    for k,obj in enumerate(ndi.find_objects(label),1):
        if obj is None:continue
        view=label[obj];take=(view==k)&endpoints[obj]
        if not take.any():take=view==k
        yy,xx=np.where(take);values=elevation[obj][take]
        i=int(np.argmax(values));sources.append([int(xx[i]+obj[1].start),int(yy[i]+obj[0].start)])
    features=np.zeros((*mask.shape,3),dtype='uint8');features[mask]=FEATURES['river']
    for x,y in sources:features[y,x]=FEATURES['river_source']
    return features,{'cardinal_components':int(n),'river_and_source_tiles':int(mask.sum()),'white_cartographic_source_anchors':len(sources),'components_touching_water':int(len(set(map(int,label[water_adj&mask])))),'largest_component_tiles':sorted(map(int,sizes[1:]),reverse=True)[:10],'source_policy':'Highest DEM endpoint per raster component; marker is a generic game-network anchor, not a precise historical spring.'}

def prepare_rivers(grid):
    land=np.load(GRID/'reference-land-with-lakes.npy');dem=np.load(GRID/'elevation-metres.npy',mmap_mode='r')
    mask=np.zeros((grid.h,grid.w),bool);features=source_features('ne_50m_rivers_lake_centerlines.geojson')
    used_features=0;segments=0
    for f in features:
        if f['properties'].get('featurecla')!='River':continue
        used_features+=1
        lines=f['geometry']['coordinates'] if f['geometry']['type']=='MultiLineString' else [f['geometry']['coordinates']]
        for line in lines:
            original=np.array(line,dtype='float64');original[:,0]=np.rad2deg(np.unwrap(np.deg2rad(original[:,0])))
            for shift in [-360,0,360]:
                xy=original.copy();xy[:,0]+=shift
                if xy[:,0].max()< -240 or xy[:,0].min()>180:continue
                for aa,bb in zip(xy,xy[1:]):
                    clipped=segment_clip(aa[:2],bb[:2],[-240,-85.05112878,180,85.05112878])
                    if clipped is None:continue
                    aa,bb=map(np.array,clipped);steps=max(1,int(np.ceil(np.max(np.abs(bb-aa))/.12)))
                    ll=aa+(bb-aa)*np.linspace(0,1,steps+1)[:,None]
                    xx,yy=grid.forward(ll[:,0],ll[:,1]);points=np.rint(np.column_stack((xx,yy))).astype(int)
                    for a,b in zip(points,points[1:]):
                        for x,y in cardinal_line(tuple(a),tuple(b)):
                            if 0<=x<grid.w and 0<=y<grid.h:mask[y,x]=True
                    segments+=1
    raw=int(mask.sum());mask&=land
    river,report=river_graph_sources(mask,land,dem)
    np.save(GRID/'river-mask.npy',mask);np.save(GRID/'river-features.reference.npy',river)
    report.update(source_River_features=used_features,source_LakeCenterline_features_excluded=sum(f['properties'].get('featurecla')=='Lake Centerline' for f in features),geographic_segments=segments,raw_raster_tiles_before_land_clip=raw,water_or_outside_footprint_tiles_clipped=raw-int(mask.sum()),ford_policy='No generic fords in preparation. Final build adds explicitly generic spaced opportunities; root may merge projected legacy crossings.')
    return report

def local_relief(dem,land):
    z=np.maximum(np.asarray(dem,dtype='float32'),0)
    low=ndi.minimum_filter(np.where(land,z,np.inf),size=5,mode='nearest')
    high=ndi.maximum_filter(np.where(land,z,-np.inf),size=5,mode='nearest')
    relief=np.where(land,np.maximum(0,high-low),0).astype('float32')
    relief[~np.isfinite(relief)]=0
    return relief

def ground_tiles(land,climate,relief,blocked=None):
    sampler=KoppenSampler();a=np.zeros((*land.shape,3),dtype='uint8');a[:]=GROUND['wilderness']
    class_ground={
        'Af':'sparse_forest','Am':'sparse_forest','Aw':'medium_fertility',
        'BWh':'wilderness','BWk':'wilderness','BSh':'low_fertility','BSk':'low_fertility',
        'Csa':'medium_fertility','Csb':'medium_fertility','Csc':'wilderness',
        'Cwa':'sparse_forest','Cwb':'sparse_forest','Cwc':'sparse_forest',
        'Cfa':'sparse_forest','Cfb':'sparse_forest','Cfc':'sparse_forest',
        'ET':'wilderness','EF':'wilderness'}
    for key,name in sampler.labels.items():
        if name is None:continue
        kind='sparse_forest' if name.startswith('D') else class_ground.get(name,'wilderness')
        a[(climate==key)&land]=GROUND[kind]
    hills=land&(relief>=250.);a[hills]=GROUND['hills']
    if blocked is not None:a[blocked&land]=GROUND['impassable_land']
    return a,{'hill_rule':'5x5-native-tile land-only local elevation range >=250metres; one globally applied rule, passable hills','sparse_forest_rule':'Af/Am, Cw/Cf and D climate groups; broad provisional game vegetation, not medieval land-cover evidence','arid_steppe_rule':'BWh/BWk wilderness, BSh/BSk low fertility; not agricultural productivity measurements','cold_rule':'ET/EF alone do not block movement; Dfc remains passable sparse forest','land_unresolved_climate_tiles':int((land&(climate==0)).sum()),'hills_tiles_before_explicit_blocking':int(hills.sum())}

def reference_previews(grid,land,dem,ground):
    preview=ground.copy();preview[~land]=(25,70,110)
    im=Image.fromarray(preview);im.thumbnail((1800,1200));im.save(HERE/'reference-ground-preview.png')
    z=np.maximum(np.asarray(dem,dtype='float32'),0)
    stops=[0,100,300,700,1500,2500,4000,6500]
    colours=np.array([[156,191,125],[174,201,135],[196,204,143],[207,192,148],[193,164,127],[165,143,124],[186,182,174],[245,245,243]])
    rgb=np.stack([np.interp(z,stops,colours[:,i]) for i in range(3)],axis=-1)
    dy,dx=np.gradient(z/grid.res)
    # Display-only5xvertical exaggeration, equal across every landmass.
    normals=np.stack([-dx*5,-dy*5,np.ones_like(dx)],axis=-1);normals/=np.linalg.norm(normals,axis=-1,keepdims=True)
    light=np.clip(normals@np.array([-.5,-.5,.70710678]),0,1)
    rgb*=.7+.4*light[...,None];rgb=np.clip(rgb,0,255).astype('uint8');rgb[~land]=(58,105,139)
    ice=np.load(GRID/'glaciated.npy')&land;rgb[ice]=(rgb[ice]*.25+np.array([235,240,243])*.75).astype('uint8')
    r=np.any(np.load(GRID/'river-features.reference.npy')!=0,axis=2);rgb[r]=(30,105,210)
    image=Image.fromarray(rgb);image.thumbnail((2200,1300))
    canvas=Image.new('RGB',(image.width,image.height+72),(245,244,238));canvas.paste(image,(0,72));d=ImageDraw.Draw(canvas)
    try:font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',22);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',13)
    except OSError:font=small=ImageFont.load_default()
    d.text((14,10),'World redraw: one projection, one DEM transfer',font=font,fill=(35,40,45))
    d.text((14,41),'PREPROCESSING PREVIEW | Robinson lon0=-60 | natural lakes, modern relief/ice and generalized rivers | no historical frontier claim',font=small,fill=(65,65,65))
    canvas.save(HERE/'global-relief-preprocessing-preview.png')

def prepare(grid,chunk):
    GRID.mkdir(exist_ok=True)
    hydro=natural_masks(grid)
    fields=sample_fields(grid,chunk)
    fields['land_coast_climate_fallback']=fill_land_climate_gaps(grid)
    rivers=prepare_rivers(grid)
    land=np.load(GRID/'reference-land-with-lakes.npy');dem=np.load(GRID/'elevation-metres.npy',mmap_mode='r');kg=np.load(GRID/'koppen-class.npy',mmap_mode='r')
    relief=local_relief(dem,land);np.save(GRID/'local-relief-metres.reference.npy',relief)
    ground,policy=ground_tiles(land,kg,relief);np.save(GRID/'ground-types.reference.npy',ground)
    reference_previews(grid,land,dem,ground)
    report={'status':'PREPARATION_READY','field_contract_version':FIELD_CONTRACT_VERSION,'projection':grid.config,'grid_fingerprint':fingerprint(grid),'hydrography':hydro,'sampled_fields':fields,'rivers':rivers,'provisional_ground_policy':policy,'source_receipt_sha256':sha(CACHE/'source-receipt.json'),'reference_land_sha256':sha(GRID/'reference-land.npy'),'final_mask_inputs_expected':['grid/land.npy','grid/playable.npy','grid/context.npy','grid/wasteland.npy'],'final_physical_maps_written':False,'source_files_modified':False}
    js(HERE/'world-terrain-preparation.json',report)
    print(json.dumps({'status':report['status'],'hydrography':hydro,'fields':fields,'rivers':rivers}),flush=True)

def refresh_masks(grid):
    """Rebuild hydro/ground derivatives after a coast fix, retaining valid DEM."""
    report=json.loads((HERE/'world-terrain-preparation.json').read_text(encoding='utf-8'))
    assert report['grid_fingerprint']==fingerprint(grid),'Projection changed; repeat full --prepare'
    assert report.get('field_contract_version')==FIELD_CONTRACT_VERSION,'Sampling contract changed; repeat full --prepare'
    hydro=natural_masks(grid);report['sampled_fields']['land_coast_climate_fallback']=fill_land_climate_gaps(grid);rivers=prepare_rivers(grid)
    land=np.load(GRID/'reference-land-with-lakes.npy');dem=np.load(GRID/'elevation-metres.npy',mmap_mode='r');kg=np.load(GRID/'koppen-class.npy',mmap_mode='r')
    relief=local_relief(dem,land);np.save(GRID/'local-relief-metres.reference.npy',relief)
    ground,policy=ground_tiles(land,kg,relief);np.save(GRID/'ground-types.reference.npy',ground)
    reference_previews(grid,land,dem,ground)
    report.update(hydrography=hydro,rivers=rivers,provisional_ground_policy=policy,reference_land_sha256=sha(GRID/'reference-land.npy'),mask_refresh_without_DEM_resampling=True)
    js(HERE/'world-terrain-preparation.json',report)
    print(json.dumps({'status':'MASKS_REFRESHED','hydrography':hydro,'rivers':rivers}),flush=True)

def load_climate_palette():
    text=(SOURCE/'data/descr_climates.txt').read_text(encoding='utf-8-sig')
    return {name:tuple(map(int,rgb.split())) for name,rgb in re.findall(r'(?m)^climate\s+(\w+)\s*\{\s*colour\s+(\d+\s+\d+\s+\d+)',text)}

def add_generic_fords(features,land):
    river=np.all(features==FEATURES['river'],axis=2)
    rivery=np.any(features!=0,axis=2)
    ys,xs=np.where(river);order=np.lexsort((xs,ys));selected=[]
    occupied=np.zeros(land.shape,bool)
    # A global16-step neighbourhood along each river graph spaces opportunities.
    # A two-tile span is allowed at staircase corners so a cyan mark really joins
    # opposite banks instead of touching two cells on the same bank.
    from collections import deque
    for i in order:
        x,y=int(xs[i]),int(ys[i])
        if occupied[y,x]:continue
        if not(0<x<land.shape[1]-1 and 0<y<land.shape[0]-1):continue
        y0,y1=max(0,y-3),min(land.shape[0],y+4);x0,x1=max(0,x-3),min(land.shape[1],x+4)
        banks,n=ndi.label(land[y0:y1,x0:x1]&~rivery[y0:y1,x0:x1],CROSS)
        if n<2:continue
        spans=[[(x,y)]]
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            xx,yy=x+dx,y+dy
            if river[yy,xx]:spans.append([(x,y),(xx,yy)])
        chosen=None
        for span in spans:
            labels=set()
            for xx,yy in span:
                for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                    bx,by=xx+dx,yy+dy
                    if x0<=bx<x1 and y0<=by<y1 and banks[by-y0,bx-x0]:labels.add(int(banks[by-y0,bx-x0]))
            if len(labels)>=2:chosen=span;break
        if chosen is None:continue
        for xx,yy in chosen:features[yy,xx]=FEATURES['ford']
        selected.append([x,y])
        q=deque([(x,y,0)]);seen={(x,y)}
        while q:
            xx,yy,d=q.popleft();occupied[yy,xx]=True
            if d>=15:continue
            for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
                p=(xx+dx,yy+dy)
                if 0<=p[0]<land.shape[1] and 0<=p[1]<land.shape[0] and rivery[p[1],p[0]] and p not in seen:
                    seen.add(p);q.append((*p,d+1))
    return selected

def load_placements(grid,land,blocked):
    path=GRID/'city-placement.json'
    if not path.exists():raise FileNotFoundError('Root city-placement.json not ready; no physical output is written')
    content=path.read_bytes();data=json.loads(content.decode('utf-8'))
    data['_source_sha256']=hashlib.sha256(content).hexdigest()
    assert data['region_dimensions']==[grid.w,grid.h]
    assert data['projection_sha256']==sha(ROOT/'projection.json'),'City placements use a different projection receipt'
    assert data['land_sha256']==sha(GRID/'land.npy'),'Town/port placements predate the final land/hydrography mask'
    seen=set()
    for item in data['cities']:
        x,y=map(int,item['target_image_xy'])
        assert 0<=x<grid.w and 0<=y<grid.h and land[y,x] and not blocked[y,x],item
        assert (x,y) not in seen,'Two cities share one target tile'
        seen.add((x,y))
        assert item['target_game_xy']==[x,grid.h-1-y]
        assert item['platform_physical_node_box']==[2*x,2*y,2*x+3,2*y+3]
    return data

def city_platforms(nodes,raw,placements,maxland,chunk,report_dir=None):
    """Flatten only existing land nodes; overlapping boxes share one median."""
    cities=placements['cities'];parent=list(range(len(cities)));claimed={};sets=[]
    def find(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    for i,item in enumerate(cities):
        x0,y0,x1,y1=map(int,item['platform_physical_node_box']);pts=set()
        assert nodes[2*item['target_image_xy'][1]+1,2*item['target_image_xy'][0]+1]
        for y in range(y0,y1):
            for x in range(x0,x1):
                if nodes[y,x]:
                    pts.add((x,y))
                    if (x,y) in claimed:union(i,claimed[(x,y)])
                    else:claimed[(x,y)]=i
        assert pts;sets.append(pts)
    groups={}
    for i in range(len(cities)):groups.setdefault(find(i),[]).append(i)
    target=GRID/'elevation-metres.platforms.nodes.npy'
    result=np.lib.format.open_memmap(target,mode='w+',dtype='float32',shape=raw.shape)
    for y in range(0,raw.shape[0],chunk):result[y:y+chunk]=raw[y:y+chunk]
    quantum=maxland/255.;reports=[];platform_mask=np.zeros(nodes.shape,bool);max_change=0.
    for indexes in groups.values():
        pts=set().union(*(sets[i] for i in indexes));xx=np.array([p[0] for p in pts]);yy=np.array([p[1] for p in pts]);values=np.asarray(raw[yy,xx]);positive=values[values>0]
        median=float(np.median(positive)) if len(positive) else quantum
        value=float(np.float32(np.clip(np.rint(median/quantum),1,255)*quantum))
        result[yy,xx]=value;platform_mask[yy,xx]=True
        max_change=max(max_change,float(np.max(np.abs(values-value))))
        reports.append({'regions':[cities[i]['region'] for i in indexes],'node_count':len(pts),'median_positive_input_metres':median,'platform_metres':value,'quantum_multiple':int(np.rint(value/quantum))})
    result.flush();np.save(GRID/'city-platform-nodes.npy',platform_mask)
    report={'cities':len(cities),'platform_groups':len(groups),'overlapping_city_groups':sum(len(v)>1 for v in groups.values()),'land_nodes_flattened':int(platform_mask.sum()),'water_nodes_modified':0,'maximum_absolute_height_change_metres':max_change,'height_quantum_metres':quantum,'groups':reports,'policy':'Existing land nodes only; median positive raw DEM snapped to one global height quantum; overlapping city footprints share the same level. Ports are not forced to city terrain.'}
    js(Path(report_dir or HERE)/'city-platform-report.json',report)
    return result,platform_mask,report

def repair_river_sources_preserving_features(features,dem):
    rivery=np.all(features==FEATURES['river'],axis=2)|np.all(features==FEATURES['ford'],axis=2)|np.all(features==FEATURES['river_source'],axis=2)
    labels,n=ndi.label(rivery,CROSS);white=np.all(features==FEATURES['river_source'],axis=2)
    sourced=set(map(int,labels[white]));sourced.discard(0);added=[]
    for k,obj in enumerate(ndi.find_objects(labels),1):
        if obj is None or k in sourced:continue
        mask=labels[obj]==k;yy,xx=np.where(mask);values=dem[obj][mask];i=int(np.argmax(values));x=int(xx[i]+obj[1].start);y=int(yy[i]+obj[0].start)
        features[y,x]=FEATURES['river_source'];added.append([x,y])
    return added

def build(grid,base,chunk):
    base=base.resolve()
    candidate=base.parents[3];reports=HERE if candidate.name=='world-candidate' else HERE/candidate.name
    reports.mkdir(parents=True,exist_ok=True)
    if ROOT not in base.parents or SOURCE==base or SOURCE in base.parents:
        raise ValueError('Physical output must stay in this artifact workspace and outside the frozen source')
    prep_path=reports/'world-terrain-preparation.json'
    if not prep_path.exists():prep_path=HERE/'world-terrain-preparation.json'
    prep=json.loads(prep_path.read_text(encoding='utf-8'))
    assert prep['grid_fingerprint']==fingerprint(grid),'Projection changed; repeat --prepare'
    assert prep.get('field_contract_version')==FIELD_CONTRACT_VERSION,'Sampling contract changed; repeat --prepare'
    assert prep['reference_land_sha256']==sha(GRID/'reference-land.npy'),'Reference coast changed; refresh preprocessing masks before build'
    assert prep['status']=='PREPARATION_READY','Final grid decision/preparation not ready'
    required=['land','playable','context','wasteland']
    absent=[str(GRID/(x+'.npy')) for x in required if not (GRID/(x+'.npy')).exists()]
    if absent:raise FileNotFoundError('Root final masks not ready: '+', '.join(absent))
    land,playable,context,wasteland=[np.load(GRID/(x+'.npy')) for x in required]
    assert all(a.dtype==bool and a.shape==(grid.h,grid.w) for a in [land,playable,context,wasteland])
    assert not np.any(playable&context) and np.all((playable|context)<=land)
    assert np.all(wasteland<=land)
    base_blocked=context|wasteland
    forest_path=GRID/'difficult-forest.npy';forest=np.load(forest_path) if forest_path.exists() else np.zeros(land.shape,bool)
    assert forest.dtype==bool and forest.shape==land.shape and not np.any(forest&(~land|context)),'Reviewed difficult forest must be a land-only subset outside edge context'
    blocked=base_blocked|forest
    whole_visible_policy=candidate.name=='world-candidate-v3'
    if whole_visible_policy:
        physical_barrier=np.load(GRID/'physical-barrier-mask.npy')
        assert physical_barrier.dtype==bool and physical_barrier.shape==land.shape
        assert not forest.any(),'V3 retires every forest-only restriction'
        assert np.array_equal(blocked,physical_barrier),'V3 blocked land must equal the accepted physical barrier mask exactly'
        assert not np.any(context&~physical_barrier),'Unsupported unplayable context remains in V3'
        assert np.array_equal(playable|context,land),'V3 whole-visible land coverage is incomplete'
        assert not np.any(physical_barrier&~land),'Physical land barrier includes water'
    placements=load_placements(grid,land,blocked)
    input_hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in [ROOT/'projection.json',*[GRID/(name+'.npy') for name in required]]}
    input_hashes['grid/city-placement.json']=placements['_source_sha256']
    if forest_path.exists():input_hashes['grid/difficult-forest.npy']=sha(forest_path)
    if whole_visible_policy:input_hashes['grid/physical-barrier-mask.npy']=sha(GRID/'physical-barrier-mask.npy')
    dem=np.load(GRID/'elevation-metres.npy',mmap_mode='r');kg=np.load(GRID/'koppen-class.npy',mmap_mode='r')
    relief=local_relief(dem,land);ground,policy=ground_tiles(land,kg,relief,base_blocked)
    ground[forest]=GROUND['impassable_land']
    policy['difficult_forest_policy']='The explicit reviewed difficult-forest.npy mask uses documented impassable-land RGB64,64,64. The separate forest mask supplies display/provenance; dense-forest RGB0,64,0 is not relied on for movement blocking. Climate or modern sparse population alone never creates inaccessible forest.'
    if whole_visible_policy:
        policy['difficult_forest_policy']='V3 retires every forest-only access restriction: difficult-forest.npy is empty. Tropical forest, taiga and tundra remain accessible unless the independent accepted physical barrier mask identifies an extreme physical core.'
        policy['whole_visible_physical_access']='Native blocked ground is exactly physical-barrier-mask.npy. Only screened permanent-ice, extreme arid-dune cores and extreme rugged high ridges are blocked; historical/modern positive access corridors and every city/port are protected. No residual geographic edge context independently blocks land.'
    distance=ndi.distance_transform_edt(~land)
    ground[~land]=GROUND['deep_sea'];ground[(~land)&(dem> -1000)]=GROUND['ocean'];ground[(~land)&((distance<=3)|(dem> -200))]=GROUND['shallow_sea']
    # Deliberate navigation design barrier, not a claim about permanent historic ice.
    barrier=np.zeros(land.shape,bool)
    for y in range(0,grid.h,chunk):
        stop=min(grid.h,y+chunk);lon,lat=inverse_rows(grid,y,stop)
        m=(((lon>=-100.15)&(lon<=-99.85)&(lat>=65)&(lat<=85))|((lat>=78)&(lon>=-190)&(lon<=-45)))&~land[y:stop]
        barrier[y:stop]=m
    ground[barrier]=GROUND['impassable_sea']
    for item in placements['cities']:
        x,y=item['target_image_xy'];ground[y,x]=GROUND['high_fertility']
    if whole_visible_policy:assert np.array_equal(np.all(ground==GROUND['impassable_land'],axis=2),physical_barrier)
    np.save(GRID/'navigation-barrier.npy',barrier);np.save(GRID/'ground-types.npy',ground)
    features=np.load(GRID/'river-features.reference.npy').copy();features[~land]=FEATURES['none']
    # Re-anchor any graph split by the final playable/context coastline.
    mask=np.any(features!=0,axis=2);features,river_report=river_graph_sources(mask,land,dem)
    fords=add_generic_fords(features,land);river_report['generic_ford_opportunities']=len(fords)
    crossing_path=GRID/'strategic-crossing-features.npy'
    if crossing_path.exists():
        crossings=np.load(crossing_path)
        assert crossings.shape==features.shape and crossings.dtype==np.uint8
        marked=np.any(crossings!=0,axis=2)
        assert np.all(crossings[marked]==FEATURES['land_bridge']),'Unexpected strategic crossing feature colour'
        features[marked]=crossings[marked]
        river_report['deliberate_green_bridge_tiles']=int(marked.sum())
        river_report['green_bridge_wet_tiles']=int((marked&~land).sum())
        river_report['green_bridge_dry_endpoints']=int((marked&land).sum())
        river_report['bridge_hydro_policy']='Green features never change the shared land/water mask; wet bridge cells retain sea ground and negative HGT.'
    cleared=[]
    for item in placements['cities']:
        x,y=item['target_image_xy'];previous=tuple(map(int,features[y,x]))
        if previous==FEATURES['land_bridge']:
            raise ValueError('City target conflicts with a protected strategic green crossing: '+item['region'])
        if previous!=FEATURES['none']:cleared.append({'region':item['region'],'xy':[x,y],'previous_feature':previous})
        features[y,x]=FEATURES['none']
    added_sources=repair_river_sources_preserving_features(features,dem)
    from sparse_physical_features import apply_sparse
    sparse_report=apply_sparse(grid,features,land,dem,relief,placements,report_dir=reports)
    river_report['city_target_features_cleared']=cleared
    river_report['new_source_anchors_after_city_or_bridge_reconciliation']=added_sources
    np.save(GRID/'river-features.npy',features);np.save(GRID/'generic-ford-coordinates.npy',np.array(fords,dtype='int32'))
    base.mkdir(parents=True,exist_ok=True)
    Image.fromarray(features).save(base/'map_features.tga',compression=None)
    Image.new('RGB',(grid.w,grid.h),(0,0,0)).save(base/'map_trade_routes.tga',compression=None)
    # Direct geographic reference node coast, reconciled with final native land.
    nodes=np.load(GRID/'reference-land-with-lakes.nodes.npy').copy()
    native_reference=np.load(GRID/'reference-land-with-lakes.npy')
    changed_cell=land!=native_reference
    if changed_cell.any():
        expanded=categorical_tile_to_nodes(np.repeat(changed_cell[...,None],3,axis=2).astype('uint8'))[...,0].astype(bool)
        changed_land=categorical_tile_to_nodes(np.repeat(land[...,None],3,axis=2).astype('uint8'))[...,0].astype(bool)
        nodes[expanded]=changed_land[expanded]
    nodes[1::2,1::2]=land
    np.save(GRID/'land.nodes.npy',nodes)
    dem_nodes=np.load(GRID/'elevation-metres.nodes.npy',mmap_mode='r')
    txt=(SOURCE/'data/world/maps/base/descr_terrain.txt').read_text(encoding='utf-8-sig')
    minsea=float(re.search(r'min_sea_height\s+(-?[\d.]+)',txt).group(1));maxland=float(re.search(r'max_land_height\s+(-?[\d.]+)',txt).group(1))
    assert not np.any(nodes&~np.load(GRID/'dem-sampled.nodes.npy')),'Land node outside cached DEM coverage requires an explicit source exception'
    platform_dem,platform_mask,platform_report=city_platforms(nodes,dem_nodes,placements,maxland,chunk,report_dir=reports)
    print(json.dumps({'phase':'write_new_height_pair','dimensions':[2*grid.w+1,2*grid.h+1]}),flush=True)
    height_report=write_height_pair(base,platform_dem,nodes,minsea,maxland,hgt_precision='quantized_pair')
    del dem_nodes,platform_dem;gc.collect()
    # Ground at tile centres is exact. Shared boundary nodes are reconciled with
    # the same node coast used by HGT/TGA, avoiding independently scaled shores.
    ng=categorical_tile_to_nodes(ground)
    water=np.zeros(ng.shape[:2],bool)
    for key in ['ocean','deep_sea','shallow_sea','impassable_sea']:water|=np.all(ng==GROUND[key],axis=2)
    ng[nodes&water]=GROUND['wilderness'];ng[(~nodes)&~water]=GROUND['shallow_sea']
    ng[platform_mask]=GROUND['high_fertility']
    assert np.array_equal(ng[1::2,1::2],ground)
    Image.fromarray(ng).save(base/'map_ground_types.tga',compression=None)
    del ng,water;gc.collect()
    palette=load_climate_palette();assert len(palette)==12
    sampler=KoppenSampler();class_to_name={}
    for key,name in sampler.labels.items():
        if name is None:continue
        if name.startswith('A'):m2='tropical'
        elif name=='BWh':m2='sandy_desert'
        elif name=='BWk':m2='rocky_desert'
        elif name=='BSh':m2='semi_arid'
        elif name=='BSk':m2='steppe'
        elif name.startswith('Cs'):m2='mediterranean'
        elif name.startswith('D') or name=='Cfc':m2='temperate_coniferous_forest'
        elif name=='ET':m2='highland'
        elif name=='EF':m2='alpine'
        else:m2='temperate_deciduous_forest'
        class_to_name[key]=m2
    kgn=np.load(GRID/'koppen-class.nodes.npy',mmap_mode='r');cl=np.zeros((*nodes.shape,3),dtype='uint8');cl[:]=palette['temperate_deciduous_forest']
    for key,name in class_to_name.items():cl[kgn==key]=palette[name]
    # One uniform sea default; no legacy geography or mirrored climate pasted.
    cl[~nodes]=palette['temperate_deciduous_forest']
    Image.fromarray(cl).save(base/'map_climates.tga',compression=None)
    del cl,kgn;gc.collect()
    # Uniform global roughness rule in metres, independent of region colours.
    raw=np.clip(relief/40.,0,47).astype('float32');raw[~land]=0
    rr=np.asarray(Image.fromarray(raw).resize((2*grid.w,2*grid.h),Image.Resampling.BILINEAR))
    rr=np.clip(np.rint(rr),0,47).astype('uint8')
    rr[~np.repeat(np.repeat(land,2,axis=0),2,axis=1)]=0
    Image.fromarray(np.repeat(rr[...,None],3,axis=2)).save(base/'map_roughness.tga',compression=None)
    del rr,raw;gc.collect()
    Image.new('RGBA',(2*grid.w+1,2*grid.h+1),(255,255,255,255)).save(base/'map_fog.tga',compression=None)
    # Retain vertical/fractal settings; explicitly update dimensions and global
    # latitude bounds. M2's latitude field is only a linear approximation to y.
    txt=re.sub(r'(\bwidth\s+)\d+',lambda m:m[1]+str(grid.w),txt,count=1)
    txt=re.sub(r'(\bheight\s+)\d+',lambda m:m[1]+str(grid.h),txt,count=1)
    south,north=grid.config['outer_geographic_reference_bounds'][1::2]
    latblock=f'lattitude\n{{\n\tmin  {south:.3f}\n\tmax  {north:.3f}\n}}'
    txt=re.sub(r'lattitude\s*\{[^}]*\}',latblock,txt)
    (base/'descr_terrain.txt').write_text(txt,encoding='utf-8')
    from engine_map_auxiliaries import generate_auxiliaries
    auxiliary_report=generate_auxiliaries(base,grid,land,context,dem,features,report_dir=reports)
    assert all(sha(ROOT/path)==expected for path,expected in input_hashes.items()),'Final masks or placements changed during physical generation; rerun from one accepted snapshot'
    files={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in base.iterdir() if p.is_file() and p.name in ['map_heights.tga','map_heights.hgt','map_ground_types.tga','map_features.tga','map_climates.tga','map_roughness.tga','map_fog.tga','map_trade_routes.tga','descr_terrain.txt']}
    report={'status':'PHYSICAL_CANDIDATE_READY','projection':grid.config,'grid_fingerprint':fingerprint(grid),'land_tiles':int(land.sum()),'playable_tiles':int(playable.sum()),'context_tiles':int(context.sum()),'explicit_wasteland_tiles':int(wasteland.sum()),'blocked_land_tiles':int(blocked.sum()),'navigation_barrier_water_tiles':int(barrier.sum()),'ground_policy':policy,'height_pair':height_report,'city_platforms':{k:v for k,v in platform_report.items() if k!='groups'},'city_placement_sha256':sha(GRID/'city-placement.json'),'river_network':river_report,'roughness_policy':'RawR=clip(local5x5 land relief metres/40,0,47), bilinear continuous interpolation to2W by2H; no region-conditioned noise; all water subcells remain0','fog_policy':'UniformRGBA255,255,255,255, the modal source category; no claim about campaign fog-of-war mechanics','latitude_policy':f'Engine metadata min{south}/max{north} approximates global bounds; Robinson y is nonlinear, so per-row geographic latitude is not exactly representable by this legacy setting','lake_height_limit':'All classified water is encoded below the engine sea plane; positive DEM over inland lake polygons is a declared encoding clamp, not a surveyed bathymetric reconstruction','generic_ford_policy':'Explicitly generic opportunities with16-step spacing along river graphs; one or two cyan tiles connect locally distinct banks, not historical ford claims. Root may merge projected legacy crossings and protect final town/port tiles.','files':files,'root_region_atlas_and_final_marker_reconciliation_pending':True,'runtime_tested':False,'source_files_modified':False}
    report['sparse_features']=sparse_report
    report['difficult_forest_tiles']=int(forest.sum())
    if whole_visible_policy:
        report['physical_access_contract']={'policy':'WHOLE_VISIBLE_PHYSICAL_ONLY','physical_barrier_sha256':sha(GRID/'physical-barrier-mask.npy'),'blocked_native_ground_exact':True,'forest_only_restrictions':0,'unsupported_context':0}
    report['input_sha256']=input_hashes
    report['final_land_sha256']=sha(GRID/'land.npy')
    report['final_context_sha256']=sha(GRID/'context.npy')
    report['display_auxiliaries']=auxiliary_report
    report['ground_palette_runtime_reference']='https://github.com/Pannoniae/rex/discussions/5; blocked seaRGB0,0,64 supersedes the preserved older editor128-gray label'
    js(reports/'world-terrain-build.json',report)
    print(json.dumps({'status':report['status'],'files':files,'land_tiles':report['land_tiles'],'barrier_water_tiles':report['navigation_barrier_water_tiles'],'rivers':river_report}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--build',action='store_true')
    parser.add_argument('--refresh-masks',action='store_true')
    parser.add_argument('--chunk-rows',type=int,default=64)
    parser.add_argument('--base',type=Path,default=DEFAULT_BASE)
    args=parser.parse_args();grid=Grid()
    if not(args.prepare or args.build or args.refresh_masks):parser.error('Choose --prepare, --refresh-masks and/or --build')
    if args.prepare:prepare(grid,args.chunk_rows)
    if args.refresh_masks:refresh_masks(grid)
    if args.build:build(grid,args.base.resolve(),args.chunk_rows)
