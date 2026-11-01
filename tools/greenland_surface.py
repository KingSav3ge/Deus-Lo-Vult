"""Bounded Greenland numerical/format helpers; no network or implicit writes."""
import hashlib
import json
from pathlib import Path
import re
import struct

import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy import ndimage as ndi

BASELINE = '2c455baa0cf690614ab8d91005bbd7e52983fe13'
BUILD_SHA = '360160bbdc9c48aa73097cfe93f8bc1fd3bacc6e1c433046ceba58de1dfd96a8'
FOLDER = Path('validation/greenland-surface-v1')
NATIVE = Path('data/world/maps/base')
NAMES = ('map_heights.tga', 'map_heights.hgt', 'map_roughness.tga')
RB = (1727, 30, 2419, 424)
PB = (3455, 61, 4839, 848)
RES = 5146.083829366276
EDGE = (-9669491.515379231, 8491941.965677958)
CRS = '+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over'
INV = Transformer.from_crs(CRS, 'EPSG:4326', always_xy=True, force_over=True)
FWD = Transformer.from_crs('EPSG:4326', CRS, always_xy=True, force_over=True)
SOURCES = {
    'N60W045': ('994b1aef4f245e275bbf4707bdf7e160054fb55bdc95164a4b62763a73a3e4a3',14121001),
    'N75W030': ('67073530d6b27e136e89e5d66ba885cd90a839e1d9c63144ae35699ed3d2e87d',16892750),
    'N75W045': ('7f05de68bf9643e9ff9e9569ee3f499f03381f9f4058cdab8fd1bc92a02badf8',19724914),
    'N75W060': ('5c56936a11acab000b546329b031f5daded2c60e9fbb70cf1f01bc21a903c8bb',19449842),
    'N90W015': ('e20299f98b60f90e063c2b4ed66059de4e24679a4112c46f1cb137abbafba041',4741255),
    'N90W030': ('6246733a4b16393745be795073ddb1c41c9e9d7433801e0f757b75f0996055d3',13641739),
    'N90W045': ('d0999cc6b029eae2eb266c607778ac109052d9beb9588d53117e33d637bf92fe',14851825),
    'N90W060': ('f97505f65c021258bc502ac7d76ee4bcaf7632d01baac5f5ef792bde2142e469',13690151),
    'N90W075': ('ca99abca0b0bc3e36c67e1009d8438141e1e39d01e7697b613f466688a3887fc',12575465),
}


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, data):
    Path(path).write_text(json.dumps(data, indent=2, allow_nan=False)+'\n', encoding='utf-8')


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def identity(path):
    return {'bytes': Path(path).stat().st_size, 'sha256': sha(path)}


def tga(path, mode='r'):
    path = Path(path)
    with path.open('rb') as f:
        header = f.read(18)
    if len(header) != 18 or header[1] or header[2] != 2 or header[16] != 24 or header[17] & 16:
        raise ValueError('Need genuine uncoded left-origin 24-bit TGA: '+str(path))
    w,h = struct.unpack_from('<HH', header, 12)
    if path.stat().st_size < 18+header[0]+3*w*h:
        raise ValueError('Truncated TGA')
    a = np.memmap(path, dtype='u1', mode=mode, offset=18+header[0], shape=(h,w,3))
    return (a if header[17] & 32 else a[::-1])[...,::-1]


def hgt(path, mode='r'):
    path = Path(path)
    with path.open('rb') as f:
        w,h = struct.unpack('<II', f.read(8))
    if (w,h) != (8161,4081) or path.stat().st_size != 8+4*w*h:
        raise ValueError('Unexpected signed HGT header/length')
    return np.memmap(path, dtype='<f4', mode=mode, offset=8, shape=(h,w))[::-1]


def limits(root):
    s = (Path(root)/NATIVE/'descr_terrain.txt').read_text(encoding='utf-8-sig')
    lo,hi = [float(re.search(k+r'\s+(-?[\d.]+)',s)[1]) for k in ('min_sea_height','max_land_height')]
    if (lo,hi) != (-3122.256,9511.272):
        raise ValueError('Do not change the accepted global transfer function')
    return lo,hi


def baseline(root, packet):
    root,packet = Path(root),Path(packet)
    if sha(root/'CURRENT-BUILD.json') != BUILD_SHA or sha(packet/'BASELINE-CURRENT-BUILD.json') != BUILD_SHA:
        raise ValueError('Exact accepted 2c455 source metadata required')
    recipe = read(packet/'RECIPE.json')
    if recipe['baseline_commit'] != BASELINE:
        raise ValueError('Wrong accepted source pin')
    for p,v in recipe['bindings'].items():
        if identity(root/p) != v:
            raise ValueError('Protected baseline binding: '+p)
    build = read(root/'CURRENT-BUILD.json')
    actual = {p.relative_to(root/'data').as_posix() for p in (root/'data').rglob('*') if p.is_file()}
    if len(actual) != 391 or actual != set(build['native_data']):
        raise ValueError('Exact 391-file baseline inventory required')
    for p,v in build['native_data'].items():
        if identity(root/'data'/p) != v:
            raise ValueError('Unqualified or already changed baseline: '+p)
    for p,v in recipe['source_archive']['members'].items():
        if sha(packet/'policy-source'/p) != v['sha256']:
            raise ValueError('Frozen source policy bytes changed: '+p)
    return build


def scope(root):
    root = Path(root)
    regions = tga(root/NATIVE/'map_regions.tga')
    land = ~np.all(regions==[41,140,233],axis=2)
    labels,_ = ndi.label(land)
    gx,gy = FWD.transform(-42,72)
    x,y = np.rint([(gx-EDGE[0])/RES-.5,(EDGE[1]-gy)/RES-.5]).astype(int)
    mainland = labels==labels[y,x]
    yy,xx = np.nonzero(mainland)
    box = (int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1))
    if box != RB or int(mainland.sum()) != 131917:
        raise ValueError('Mainland scope changed')
    x0,y0,x1,y1 = RB
    m = mainland[y0:y1,x0:x1]
    touch = np.zeros((2*m.shape[0]+1,2*m.shape[1]+1),bool)
    for dy in range(3):
        for dx in range(3):
            touch[dy:dy+2*m.shape[0]:2,dx:dx+2*m.shape[1]:2] |= m
    positive = hgt(root/NATIVE/'map_heights.hgt')[2*y0:2*y1+1,2*x0:2*x1+1]>0
    active = touch&positive
    yy,xx = np.nonzero(active)
    physical_box = (int(xx.min()+2*x0),int(yy.min()+2*y0),int(xx.max()+2*x0+1),int(yy.max()+2*y0+1))
    if physical_box != PB or int(active.sum()) != 523818:
        raise ValueError('Positive shared-node scope changed')
    px0,py0,px1,py1 = PB
    nodes = active[py0-2*y0:py1-2*y0,px0-2*x0:px1-2*x0]
    support = ndi.binary_dilation(mainland,structure=np.ones((3,3),bool),iterations=3)&land
    if int(support.sum()-mainland.sum()) != 157:
        raise ValueError('Land-only three-cell context changed')
    cb = (x0-4,y0-4,x1+4,y1+4)
    a,b,c,d = cb
    return {'mainland':mainland, 'region':m, 'nodes':nodes, 'support':support[b:d,a:c],
            'context_land':land[b:d,a:c], 'context_box':cb}


def coordinates(mask, box, physical=False):
    y,x = np.nonzero(mask)
    x,y = x+box[0],y+box[1]
    step = RES/2 if physical else RES
    offset = 0 if physical else .5
    lon,lat = INV.transform(EDGE[0]+(x+offset)*step, EDGE[1]-(y+offset)*step)
    return np.asarray(lon),np.asarray(lat)


def bilinear(lon, lat, pixel, float64=False):
    """15s global PixelIsArea lattice; tile boundaries do not clamp samples."""
    u = (np.asarray(lon)+180)*240-.5
    v = (90-np.asarray(lat))*240-.5
    ix,iy = np.floor(u).astype('int64'),np.floor(v).astype('int64')
    fx,fy = u-ix,v-iy
    result = np.zeros(u.shape,dtype='float64')
    for dx,dy,w in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)]:
        value = np.asarray(pixel(ix+dx,iy+dy),dtype='float64')
        if not np.isfinite(value).all() or np.any(value==-99999):
            raise ValueError('NoData/nonfinite source contributor; no silent fill')
        result += value*w
    return result if float64 else result.astype('float32')


class Surface:
    def __init__(self, packet):
        self.arrays,self.tile_checks = {},[]
        rows = read(Path(packet)/'SOURCE-INPUTS.json')['files']
        if {r['stem'] for r in rows} != set(SOURCES) or len(rows) != 9:
            raise ValueError('Exact nine source files required')
        for row in rows:
            stem = row['stem'];p = Path(packet)/row['path'];digest,size = SOURCES[stem]
            if row['sha256'] != digest or row['bytes'] != size or identity(p) != {'bytes':size,'sha256':digest}:
                raise ValueError('Exact official TIFF bytes required: '+stem)
            north,west = int(stem[1:3]),-int(stem[4:7])
            with Image.open(p) as im:
                t = im.tag_v2
                keys = t[34735];geokeys = {keys[i]:tuple(keys[i+1:i+4]) for i in range(4,len(keys),4)}
                good = (im.size==(3600,3600) and im.mode=='F' and tuple(t[258])==(32,) and
                        tuple(t[339])==(3,) and tuple(t[33550])==(1/240,1/240,1.) and
                        tuple(t[33922])==(0.,0.,0.,float(west),float(north),0.) and
                        geokeys[1025]==(0,1,1) and geokeys[2048]==(0,1,4326) and
                        geokeys[4096]==(0,1,3855) and str(t[42113]).strip()=='-99999')
                if not good:
                    raise ValueError('Actual tile tags/registration/datum differ: '+stem)
                a = np.asarray(im,dtype='float32').copy()
            self.arrays[((west+180)//15,(90-north)//15)] = a
            self.tile_checks.append({'stem':stem,'finite_cells':int(np.isfinite(a).sum()),
                                     'nodata_cells':int(np.count_nonzero(a==-99999)),
                                     'tag_contract_pass':True})

    def pixel(self,x,y):
        out = np.empty(x.shape,dtype='float32')
        tx,ty = x//3600,y//3600;found = np.zeros(x.shape,bool)
        for key,a in self.arrays.items():
            selected = (tx==key[0])&(ty==key[1])
            if selected.any():
                out[selected] = a[y[selected]%3600,x[selected]%3600]
                found |= selected
        if not found.all():
            raise ValueError('Required bilinear neighbour absent from bounded inputs')
        return out

    def sample(self,lon,lat,float64=False):
        return bilinear(lon,lat,self.pixel,float64=float64)


def positive_support(values):
    values=np.asarray(values,dtype='float64')
    if values.ndim!=2 or values.shape[1]!=64 or not np.isfinite(values).all() or np.any(values==-99999):
        raise ValueError('Need 64 finite valid reference values per regional cell')
    positive=values>0;count=np.count_nonzero(positive,axis=1)
    mean=np.divide(np.where(positive,values,0).sum(axis=1),count,
                   out=np.zeros(len(values),dtype='float64'),where=count>0)
    return mean,count.astype('uint8')


def cell_support(root,masks,surface):
    """Fixed 8x8 midpoint quadrature over native projected regional footprints.

    >=32 positive values support a positive-land mean. Otherwise preserve the
    accepted coarse centre. Valid negative values are counted, never NoData.
    This is a representation policy for the unchanged native coast.
    """
    yy,xx=np.nonzero(masks['support']);xx+=masks['context_box'][0];yy+=masks['context_box'][1]
    offsets=(np.arange(8)+.5)/8
    dx,dy=np.meshgrid(offsets,offsets);dx,dy=dx.ravel(),dy.ravel()
    means=np.zeros(len(xx),dtype='float64');counts=np.zeros(len(xx),dtype='uint8')
    for start in range(0,len(xx),4096):
        stop=min(len(xx),start+4096)
        lon,lat=INV.transform(EDGE[0]+(xx[start:stop,None]+dx)*RES,
                              EDGE[1]-(yy[start:stop,None]+dy)*RES)
        values=surface.sample(lon,lat,float64=True)
        means[start:stop],counts[start:stop]=positive_support(values)
    old=np.array(hgt(Path(root)/NATIVE/'map_heights.hgt')[2*yy+1,2*xx+1],copy=True)
    field=np.where(counts>=32,means,old).astype('float32')
    return field,means,counts,old


def node_field(masks,centres):
    """Land-normalized bilinear centre field at the original physical nodes."""
    box=masks['context_box'];grid=np.zeros(masks['support'].shape,dtype='float64')
    grid[masks['support']]=centres
    yy,xx=np.nonzero(masks['nodes']);xx+=PB[0];yy+=PB[1]
    u=(xx-1)/2-box[0];v=(yy-1)/2-box[1]
    ix,iy=np.floor(u).astype(int),np.floor(v).astype(int);fx,fy=u-ix,v-iy
    total=np.zeros(len(xx),dtype='float64');weight=np.zeros(len(xx),dtype='float64')
    for dx,dy,w in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)]:
        land=masks['context_land'][iy+dy,ix+dx]
        if np.any(land&~masks['support'][iy+dy,ix+dx]&(w>0)):
            raise ValueError('Shared-node interpolation needs an uncaptured centre')
        weighted=w*land
        total+=grid[iy+dy,ix+dx]*weighted;weight+=weighted
    if np.any(weight<=0):
        raise ValueError('Positive mainland node has no land-centre support')
    return (total/weight).astype('float32')


def quantize(values, maximum=9511.272):
    a = np.asarray(values,dtype='float32').astype('float64')
    return np.clip(np.rint(a*255/maximum),1,255).astype('uint8')


def platforms(root, packet, masks, samples):
    """Existing positive 3x3 nodes only; union overlaps before selecting median."""
    rows = read(Path(root)/'CURRENT-REGION-CROSSWALK.json')
    placement = {r['region']:r for r in read(Path(packet)/'policy-source/city-placement.json')['cities']}
    flat = np.full(masks['nodes'].shape,-1,dtype='int32')
    flat[masks['nodes']] = np.arange(int(masks['nodes'].sum()))
    towns,claimed,groups = [],{},[]
    for row in rows:
        if not row['city_game_xy']:
            continue
        x,game_y = row['city_game_xy'];y = 2039-game_y
        if not masks['mainland'][y,x]:
            continue
        if placement[row['region']]['target_image_xy'] != [x,y]:
            raise ValueError('Town does not match established platform policy source')
        indices = set()
        for ny in range(2*y,2*y+3):
            for nx in range(2*x,2*x+3):
                j = int(flat[ny-PB[1],nx-PB[0]])
                if j >= 0:
                    indices.add(j)
        if not indices:
            raise ValueError('Town lacks positive mainland platform')
        overlap = [i for i,g in enumerate(groups) if g['indices']&indices]
        group = {'indices':set(indices),'towns':[row['index']]}
        for i in reversed(overlap):
            g = groups.pop(i);group['indices'] |= g['indices'];group['towns'] += g['towns']
        groups.append(group)
        towns.append({'id':row['index'],'region':row['region'],'image_xy':[x,y],
                      'node_indices':sorted(indices)})
    if len(towns) != 31 or len(set().union(*(g['indices'] for g in groups))) != 262:
        raise ValueError('Town platform scope changed')
    final = np.array(samples,dtype='float32',copy=True);records=[]
    for group in groups:
        idx = np.array(sorted(group['indices']),dtype='int32');positive = final[idx][final[idx]>0]
        median = float(np.median(positive)) if len(positive) else 9511.272/255
        grey = int(np.clip(np.rint(median/(9511.272/255)),1,255))
        level = np.float32(grey*(9511.272/255))
        final[idx] = level
        records.append({'town_ids':sorted(group['towns']),'nodes':idx.tolist(),
                        'positive_input_median_metres':median,'grey':grey,'height_metres':float(level)})
    return final,{'towns':towns,'groups':records,'unique_positive_nodes':262,
                  'ports_flattened':False,'water_nodes_modified':0}


def roughness(land, supported, samples):
    z = np.zeros(land.shape,dtype='float32');z[supported] = samples
    z = np.maximum(z,0)
    low = ndi.minimum_filter(np.where(land,z,np.inf),size=5,mode='nearest')
    high = ndi.maximum_filter(np.where(land,z,-np.inf),size=5,mode='nearest')
    relief = np.where(land,np.maximum(0,high-low),0).astype('float32')
    relief[~np.isfinite(relief)] = 0
    raw = np.clip(relief/40,0,47).astype('float32');raw[~land] = 0
    resized = np.asarray(Image.fromarray(raw).resize((2*land.shape[1],2*land.shape[0]),Image.Resampling.BILINEAR))
    result = np.clip(np.rint(resized),0,47).astype('uint8')
    result[~np.repeat(np.repeat(land,2,0),2,1)] = 0
    return result


def stats(values):
    a = np.asarray(values,dtype='float64')
    return {'count':a.size,'minimum':float(a.min()),'median':float(np.median(a)),
            'maximum':float(a.max()),'mean':float(a.mean()),'rms':float(np.sqrt(np.mean(a*a)))}
