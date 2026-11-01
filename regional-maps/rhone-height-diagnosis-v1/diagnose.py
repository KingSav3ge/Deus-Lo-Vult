"""Read-only encoding, registration, terrain and bank sampling diagnosis."""
import argparse
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import re
import struct
import zipfile

import numpy as np
from PIL import Image
from pyproj import Geod,Proj

HERE=Path(__file__).resolve().parent
BASE='data/world/maps/base/'


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def identity(path):
    with path.open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
    return dict(bytes=path.stat().st_size,sha256=digest)


def require(value,message):
    if not value:raise ValueError(message)


def bilinear(array,x,y):
    x,y=np.asarray(x,dtype=float),np.asarray(y,dtype=float)
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    require(bool(np.all((ix>=0)&(iy>=0)&(ix+1<array.shape[1])&(iy+1<array.shape[0]))),'Outside interpolation support')
    fx,fy=x-ix,y-iy
    return ((1-fy)*((1-fx)*array[iy,ix]+fx*array[iy,ix+1])
            +fy*((1-fx)*array[iy+1,ix]+fx*array[iy+1,ix+1]))


def decode_terrarium(rgb):
    a=np.asarray(rgb,dtype=np.float64)
    return a[...,0]*256+a[...,1]+a[...,2]/256-32768


class TerrainTiles:
    def __init__(self,root,spec):
        expected={r['path']:r for r in spec['tiles']};self.tiles={};self.receipts=[]
        archive=root/'regional-maps/old-world-feature-v1/evidence/DLVA-Rhone-Independent-Review-20261031.zip'
        with zipfile.ZipFile(archive) as z:
            for name in z.namelist():
                if not name.startswith('terrain-cache/terrarium/') or not name.endswith('.png'):continue
                path=name.removeprefix('terrain-cache/');raw=z.read(name);item=expected[path]
                require(len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256'],'Pinned raw DEM tile changed')
                a=np.asarray(Image.open(io.BytesIO(raw)).convert('RGB'),dtype=np.float64)
                require(a.shape==(256,256,3),'Raw terrain tile frame')
                fields=path.split('/');key=tuple(map(int,[fields[1],fields[2],fields[3].removesuffix('.png')]))
                self.tiles[key]=decode_terrarium(a)
                self.receipts.append({'archive_member':name,**item})

    def sample(self,lon,lat,zoom):
        lon,lat=np.asarray(lon,dtype=float),np.asarray(lat,dtype=float)
        size=256*(2**zoom)
        x=(lon+180)/360*size-.5
        y=(1-np.arcsinh(np.tan(np.deg2rad(lat)))/np.pi)/2*size-.5
        ix,iy=np.floor(x).astype(int),np.floor(y).astype(int);fx,fy=x-ix,y-iy
        result=np.zeros_like(x,dtype=float)
        for dx,dy,weight in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)]:
            xx,yy=ix+dx,iy+dy;tx,ty=xx//256,yy//256
            for a,b in set(zip(tx.ravel().tolist(),ty.ravel().tolist())):
                key=(zoom,a,b)
                require(key in self.tiles,'Missing exact frozen terrain tile: '+str(key))
                selection=(tx==a)&(ty==b)
                result[selection]+=weight[selection]*self.tiles[key][yy[selection]%256,xx[selection]%256]
        return result


def geometry_path(features,anchor=(2990,687),expected_nodes=35):
    code=features.astype(np.uint32)@np.array([65536,256,1],dtype=np.uint32)
    group={anchor};pending=[anchor]
    def near(p):
        x,y=p
        return [(u,v) for u,v in [(x-1,y),(x+1,y),(x,y-1),(x,y+1)] if 0<=u<4080 and 0<=v<2040]
    while pending:
        for q in near(pending.pop()):
            if code[q[1],q[0]] in [255,65535,16777215] and q not in group:group.add(q);pending.append(q)
    graph={p:[q for q in near(p) if q in group] for p in group}
    require(len(group)==expected_nodes and max(map(len,graph.values()))==2 and len(graph[anchor])==1,'Selected component changed')
    path=[];point=anchor;previous=None
    while point is not None:
        path.append(point);following=[q for q in graph[point] if q!=previous]
        previous,point=point,following[0] if following else None
    require(len(path)==expected_nodes,'Whole component not traced')
    return path


def reference_samples(segments):
    points=set()
    for a,b in segments:
        ax,ay=map(int,a);bx,by=map(int,b);n=max(1,math.ceil(max(abs(bx-ax),abs(by-ay))/50000))
        for j in range(n+1):
            t=Fraction(j,n);points.add((round(ax+t*(bx-ax)),round(ay+t*(by-ay))))
    return sorted(points)


def distances(points,path):
    result=[]
    for px,py in points:
        best=None
        for (ax,ay),(bx,by) in zip(path,path[1:]):
            left,right=sorted([ax*1000000,bx*1000000]);top,bottom=sorted([ay*1000000,by*1000000])
            dx=max(left-px,0,px-right);dy=max(top-py,0,py-bottom);v=dx*dx+dy*dy
            best=v if best is None else min(best,v)
        result.append(best)
    return result


def validate_official(receipt):
    rows=receipt['measurements']
    require(len(rows)==3 and {r['name'] for r in rows}=={
            'lower_native_centre','higher_native_centre','nearest_frozen_Swiss_curve_to_higher_centre'},'Official point inventory')
    for row in rows:
        require(row.get('status')==200 and hashlib.sha256(row['raw_body_utf8'].encode()).hexdigest()==row['body_sha256']
                and float(json.loads(row['raw_body_utf8'])['height'])==row['height_m'],'Official response receipt mismatch')


def main(root,output):
    require(not output.exists(),'Refuse existing output directory')
    baseline=read(HERE/'inputs/baseline.json')
    require(baseline['baseline_commit']=='c8881a316448547b57436c8ca2e889a7af652ec4','Wrong selected source pin')
    for p,expected in list(baseline['metadata'].items())+[('data/'+p,v) for p,v in baseline['native_data'].items()]:
        require(identity(root/p)==expected,'Baseline/reference fingerprint changed: '+p)
    captures=read(HERE/'inputs/captures.json')
    require(set(captures['files'])=={'inputs/F03-context-manifest.json','inputs/F03-context-changes.json','inputs/official-height-samples.json'},
            'Captured input inventory incomplete')
    for p,expected in captures['files'].items():require(identity(HERE/p)==expected,'Captured input fingerprint changed: '+p)
    config=read(root/'regional-maps/old-world-physical-v1/inputs/projection.json');resolution=config['metres_per_projected_pixel']
    project=Proj(config['proj_string']);left,top=config['projected_top_left_edge']
    def lonlat(x,y):return project(left+(np.asarray(x)+.5)*resolution,top-(np.asarray(y)+.5)*resolution,inverse=True)
    terrain=(root/BASE/'descr_terrain.txt').read_text(encoding='utf-8-sig')
    low=float(re.search(r'min_sea_height\s+(-?[\d.]+)',terrain)[1]);high=float(re.search(r'max_land_height\s+(-?[\d.]+)',terrain)[1])
    tga=root/BASE/'map_heights.tga'
    with tga.open('rb') as f:header=f.read(18)
    width,height=struct.unpack_from('<HH',header,12)
    require(header[:3]==bytes([0,0,2]) and header[16]==24 and (width,height)==(8161,4081),'Height TGA encoding/frame')
    rgb=np.memmap(tga,mode='r',dtype=np.uint8,offset=18,shape=(height,width,3))[:,:,::-1]
    if not header[17]&32:rgb=rgb[::-1]
    if header[17]&16:rgb=rgb[:,::-1]
    hgt=root/BASE/'map_heights.hgt'
    with hgt.open('rb') as f:hgt_header=struct.unpack('<II',f.read(8))
    require(hgt_header==(width,height) and hgt.stat().st_size==8+4*width*height,'HGT little-endian frame/length')
    values=np.memmap(hgt,mode='r',dtype='<f4',offset=8,shape=(height,width))[::-1]
    mismatches=nonfinite=wrong_sign=0
    for y in range(0,height,64):
        a=rgb[y:y+64];v=values[y:y+64]
        land=np.all(a==a[:,:,:1],axis=2)&(a[:,:,0]>0)
        expected=np.where(land,a[:,:,0].astype(float)*(high/255),low*(255-a[:,:,2].astype(float))/255).astype('<f4')
        mismatches+=int((v!=expected).sum());nonfinite+=int((~np.isfinite(v)).sum())
        wrong_sign+=int(((v[land]<=0)).sum()+(v[~land]>=0).sum())
    require(mismatches==nonfinite==wrong_sign==0,'Whole TGA/HGT signed agreement failed')
    spec=read(root/'regional-maps/old-world-physical-v1/inputs/sources.json');tiles=TerrainTiles(root,spec)
    with np.load(root/'regional-maps/old-world-physical-v1/inputs/alps-dem.npz',allow_pickle=False) as arrays:
        dem={k:arrays[k].copy() for k in arrays.files}
    x0,y0,x1,y1=map(int,dem['box'])
    with np.load(root/'regional-maps/old-world-feature-v1/increments/F03-two-reference-rhone/inputs/projected-reference.npz',allow_pickle=False) as z:
        swiss=z['region_centre_microtiles'].copy()
    with np.load(root/'regional-maps/old-world-feature-v1/inputs/projected-reference.npz',allow_pickle=False) as z:
        a=z['region_centre_microtiles'];ne=np.stack([a[:-1],a[1:]],axis=1)
    s=swiss.astype(float)/1e6;vec=s[:,1]-s[:,0];point=np.array([2974.,693.])
    alpha=np.clip(np.sum((point-s[:,0])*vec,axis=1)/np.sum(vec*vec,axis=1),0,1);near=s[:,0]+alpha[:,None]*vec
    closest=near[np.argmin(np.sum((point-near)**2,axis=1))];normal=point-closest;normal/=np.linalg.norm(normal)
    examples=[]
    for name,xy in [('lower_centre',[2975.,693.]),('higher_centre',[2974.,693.]),('nearest_Swiss_curve',closest.tolist())]:
        x,y=xy;i,j=2*x+1,2*y+1;lon,lat=lonlat(np.array([x]),np.array([y]))
        raw={str(z):float(tiles.sample(lon,lat,z)[0]) for z in [5,7,8]}
        cached={str(z):float(bilinear(dem['z'+str(z)],np.array([i-x0]),np.array([j-y0]))[0]) for z in [5,7,8]}
        native=float(bilinear(values,np.array([i]),np.array([j]))[0])
        examples.append({'name':name,'native_image_xy':xy,'physical_node_xy':[i,j],'wgs84_lon_lat':[float(lon[0]),float(lat[0])],
                         'native_HGT_bilinear_on_declared_node_grid_m':native,
                         'raw_provider_direct_m':raw,'cached_physical_grid_bilinear_m':cached,
                         'gray_RGB_at_exact_integer_node':rgb[int(j),int(i)].tolist() if i.is_integer() and j.is_integer() else None})
    for row in examples[:2]:
        require(all(abs(row['raw_provider_direct_m'][z]-row['cached_physical_grid_bilinear_m'][z])<.001 for z in ['5','7','8']),
                'Exact-node frozen DEM cache fails independent raw tile reproduction')
        q=round(row['raw_provider_direct_m']['5']*255/high)
        require(np.float32(q*(high/255))==np.float32(row['native_HGT_bilinear_on_declared_node_grid_m']),'Coarse DEM quantization does not explain node')
    transects={}
    for name,points in [('bank_normal_to_Swiss_curve',closest[None,:]+np.linspace(-1.25,1.25,41)[:,None]*normal[None,:]),
                        ('between_the_two_native_centres',np.column_stack([np.linspace(2975,2974,17),np.full(17,693.)]))]:
        lon,lat=lonlat(points[:,0],points[:,1]);u,v=2*points[:,0]+1,2*points[:,1]+1
        transects[name]={'native_image_xy':points.tolist(),'native_HGT_grid_bilinear_m':bilinear(values,u,v).tolist(),
                         'raw_provider_m':{str(z):tiles.sample(lon,lat,z).tolist() for z in [5,7,8]},
                         'cached_grid_bilinear_m':{str(z):bilinear(dem['z'+str(z)],u-x0,v-y0).tolist() for z in [5,7,8]}}
    offsets=[]
    for dy in [-1,0,1]:
        for dx in [-1,0,1]:
            a=float(values[1387+dy,5951+dx]);b=float(values[1387+dy,5949+dx])
            offsets.append({'physical_node_offset_from_region_centre':[dx,dy],'lower_sample_m':a,'higher_sample_m':b,'signed_step_m':b-a,
                            'engine_uses_this_rule':False})
    features=np.asarray(Image.open(root/BASE/'map_features.tga').convert('RGB'))
    path=geometry_path(features);trial=features.copy()
    require(trial[693,2974].tolist()==[0,0,255] and trial[694,2975].tolist()==[0,0,0],'Corner trial source differs')
    trial[693,2974]=0;trial[694,2975]=[0,0,255];trial_path=geometry_path(trial)
    alternatives={}
    for name,segments in [('Swiss',swiss),('NaturalEarth',ne)]:
        points=reference_samples(segments);before=distances(points,path);after=distances(points,trial_path)
        regressions=[{'sample_microtiles':list(p),'before_squared_microtiles':a,'after_squared_microtiles':b}
                     for p,a,b in zip(points,before,after) if b>a]
        alternatives[name]={'complete_source_samples':len(points),'regressed_samples':len(regressions),'first_regressions':regressions[:12]}
    def profile(p):
        a=[float(values[2*y+1,2*x+1]) for x,y in p];d=np.diff(a)
        return {'accumulated_positive_rise_m':float(np.maximum(d,0).sum()),'maximum_positive_step_m':float(max(0,d.max()))}
    context_manifest=read(HERE/'inputs/F03-context-manifest.json');context_delta=read(HERE/'inputs/F03-context-changes.json')
    require(context_manifest['baseline_commit']==baseline['baseline_commit'] and len(context_delta['pixels'])==4,
            'Wrong frozen F03 context source')
    context=features.copy()
    for row in context_delta['pixels']:
        x,y=row['image_xy'];require(context[y,x].tolist()==row['before_RGB'],'F03 context source pixel differs')
        context[y,x]=row['after_RGB']
    buf=io.BytesIO();Image.fromarray(context).save(buf,format='TGA',compression=None)
    require(hashlib.sha256(buf.getvalue()).hexdigest()==context_manifest['files']['candidate/map_features.tga']['sha256'],
            'Frozen F03 virtual feature hash differs')
    context_path=geometry_path(context)
    require(any(a==(2975,693) and b==(2974,693) for a,b in zip(context_path,context_path[1:])),
            'Inherited edge not retained by frozen F03 context')
    official=read(HERE/'inputs/official-height-samples.json')
    validate_official(official)
    report={'baseline_commit':baseline['baseline_commit'],'status':'DIAGNOSED_SOURCE_ENCODING_AND_BANK_ALIAS_NATIVE_RULE_UNRESOLVED',
            'encoding':{'TGA_type':2,'TGA_bpp':24,'TGA_dimensions':[width,height],'TGA_descriptor':int(header[17]),
                        'HGT_header_endian':'little','HGT_scalar_type':'IEEE754 float32 little-endian','HGT_stored_rows':'south-to-north; reversed for image coordinates',
                        'nodes_checked':width*height,'signed_TGA_HGT_decode_mismatches':mismatches,'nonfinite_HGT_values':nonfinite,'invalid_signs':wrong_sign,
                        'declared_max_land_height':high,'declared_min_sea_height':low,'land_gray_quantum_source_metres':high/255,
                        'declared_fractal_multiplier':float(re.search(r'multiplier\s+([\d.]+)',terrain)[1]),
                        'native_engine_height_scale_verified':False,'fractal_application_to_river_mesh_verified':False},
            'registration':{'region_centre_to_node':'(2*x+1,2*y+1)','node_world':'edge+(i,-j)*resolution/2',
                            'projection_origin_includes521crop':True,'regional_projected_step_m':resolution,'node_projected_step_m':resolution/2,
                            'projected_metres_not_equal_ground_distance':True,'engine_river_mesh_sample_convention_verified':False},
            'pinned_raw_tile_receipts':tiles.receipts,'representative_samples':examples,'transects':transects,'hypothetical_sampling_offsets':offsets,
            'immutable_F03_readonly_context':{'source_commit':baseline['read_only_route_context_commit'],
                  'virtual_native_sha256':context_manifest['files']['candidate/map_features.tga']['sha256'],
                  'profile':profile(context_path),'edge_retained':True,'context_written_or_applied':False},
            'official_height_snapshot':official,
            'geometry_corner_experiment':{'native_edits_written':False,'remove_blue':[2974,693],'add_blue':[2975,694],
                  'source_component_nodes':35,'trial_component_nodes':35,'source_centre_profile':profile(path),'trial_centre_profile':profile(trial_path),
                  'full_source_reverse_coverage':alternatives,'geometry_coverage_gate_passed':all(r['regressed_samples']==0 for r in alternatives.values())},
            'conclusion':['Encoding and declared grid registration explain all33,305,041 values exactly; the783.28125m centre rise is not sign/endian/crop/units corruption.',
                          'Both problematic node heights equal rounded frozen zoom5 DEM samples. Finer cached/raw DEM and independently retrieved official point heights place the high centre on a real hillside, not the river.',
                          'The river symbol grid samples locations kilometres from the modern valley. Native interpolation/carving/vertical transforms are not established by source-only centre or minimum-node metrics.',
                          'No terrain flattening/correction is staged. Lowering the high bank to force monotonic centres would contradict the elevation evidence.',
                          'Continue a separate evidence-supported Old World alignment gap; towns/ports/faction holdings stay downstream.'],
            'limits':['DEM zoom7 and8 share a provider hierarchy; the official service is a separate retrieval but underlying survey independence and cross-datum sub-metre accuracy are not certified.',
                      'Bilinear traces and nine offset samples are source-space diagnostics, not assertions about engine river rendering or pathfinding.',
                      'Modern river geometry is not a surveyed medieval channel. Native rendering/gameplay and map/location readiness remain unqualified.'],
            'native_files_modified':False,'new_terrain_candidate':False,'held_packets_applied':False,'geography_ready_for_locations':False}
    output.mkdir(parents=True)
    (output/'DIAGNOSIS.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return {'status':report['status'],'whole_grid_nodes_checked':width*height,'decode_mismatches':mismatches,'representative_samples':examples,
            'corner_coverage':alternatives,'terrain_patch_written':False}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();print(json.dumps(main(a.source.resolve(),a.output.resolve()),indent=2))
