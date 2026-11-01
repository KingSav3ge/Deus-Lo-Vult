"""Explicit M2 height-pair and categorical-map encoders; no installed writes.

HGT container: little-endian uint32 width, uint32 height, then width*height
little-endian float32 values, rows ordered South-to-North. Public-maintainer
height formula reference is recorded in engine-format-reference.json. This is
an independent format implementation, with no foreign editor code imported.
"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import json
import struct
import hashlib
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
GROUND={
    'low_fertility':(101,124,0),'medium_fertility':(96,160,64),'high_fertility':(0,128,0),
    'wilderness':(0,0,0),'dense_forest':(0,64,0),'sparse_forest':(0,128,128),
    'hills':(128,128,64),'mountains':(98,65,65),'high_mountains':(196,128,128),
    'swamp':(0,255,128),'beach_impassable':(255,255,255),'ocean':(64,0,0),
    'deep_sea':(128,0,0),'shallow_sea':(196,0,0),'impassable_land':(64,64,64),
    # Direct M2EX maintainer runtime documentation supersedes the preserved
    # older editor's128-gray label: M2's blocked sea is RGB0,0,64.
    'impassable_sea':(0,0,64),'impassable_shrouded':(32,32,32),
}
FEATURES={'none':(0,0,0),'river':(0,0,255),'ford':(0,255,255),'river_source':(255,255,255),'cliff':(255,255,0),'volcano':(255,0,0),'land_bridge':(0,255,0)}

def hgt_header(path):
    path=Path(path)
    with path.open('rb') as f:
        data=f.read(8)
    if len(data)!=8:
        raise ValueError('HGT header shorter than 8 bytes')
    width,height=struct.unpack('<II',data)
    if width<1 or height<1 or path.stat().st_size!=8+4*width*height:
        raise ValueError('HGT dimension/length mismatch')
    return width,height

def read_hgt(path,expected_region_dimensions=None,mmap=False):
    width,height=hgt_header(path)
    if expected_region_dimensions is not None:
        w,h=expected_region_dimensions
        if (width,height)!=(2*w+1,2*h+1):
            raise ValueError(f'HGT grid {width}x{height} does not match region grid {w}x{h}')
    raw=np.memmap(path,dtype='<f4',mode='r',offset=8,shape=(height,width))
    # Canonical numerical API always returns row0 North/top.
    out=raw[::-1]
    if not mmap:
        out=np.array(out,dtype='float32',copy=True)
    if not np.isfinite(out).all():
        raise ValueError('HGT contains NaN or infinity')
    return out

def write_hgt(path,top_down_metres):
    a=np.asarray(top_down_metres,dtype='<f4')
    if a.ndim!=2 or not np.isfinite(a).all():
        raise ValueError('HGT needs a finite 2D float grid')
    height,width=a.shape
    if not(0<width<2**32 and 0<height<2**32):
        raise ValueError('HGT dimensions outside uint32')
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256()
    with path.open('wb') as f:
        header=struct.pack('<II',width,height);f.write(header);digest.update(header)
        # Row streaming bounds temporary memory for a large physical map.
        for row in a[::-1]:
            data=row.tobytes();f.write(data);digest.update(data)
    return {'width':width,'height':height,'bytes':path.stat().st_size,'sha256':digest.hexdigest()}

def decode_height_tga(rgb,land_nodes,min_sea_height=-3122.256,max_land_height=9511.272):
    a=np.asarray(rgb);land=np.asarray(land_nodes,dtype=bool)
    if a.ndim!=3 or a.shape[2]!=3 or a.shape[:2]!=land.shape:
        raise ValueError('HeightRGB and land-node mask dimensions disagree')
    if np.any(land&~np.all(a==a[...,:1],axis=2)) or np.any((~land)&((a[...,0]!=0)|(a[...,1]!=0))):
        raise ValueError('Height RGB classes disagree with the explicit land/water mask')
    if not(min_sea_height<0<max_land_height):
        raise ValueError('Need negative min_sea_height and positive max_land_height')
    land_m=a[...,0].astype('float64')*(max_land_height/255.)
    sea_m=min_sea_height*(255.-a[...,2].astype('float64'))/255.
    return np.where(land,land_m,sea_m).astype('float32')

def encode_height_tga(metres,land_nodes,min_sea_height=-3122.256,max_land_height=9511.272):
    """Return RGB plus diagnostics, using one transfer function for the whole map.

    Land grey is clamped to 1..255 and water blue to 0..254 so neither class writes the
    ambiguous RGB0,0,0 land zero or blue255 zero-depth water at its surface.
    Positive land is at least one land-height quantum; water is at least one
    sea-depth quantum. These game-encoding clamps must remain visible in QA.
    """
    a=np.asarray(metres,dtype='float64');land=np.asarray(land_nodes,dtype=bool)
    if a.shape!=land.shape or a.ndim!=2 or not np.isfinite(a).all():
        raise ValueError('Need equal finite 2D metres and land-node mask')
    if not(min_sea_height<0<max_land_height):
        raise ValueError('Invalid height transfer limits')
    grey=np.clip(np.rint(a*255./max_land_height),1,255).astype('uint8')
    blue=np.clip(np.rint(255.*(1.-a/min_sea_height)),0,254).astype('uint8')
    out=np.zeros(a.shape+(3,),dtype='uint8')
    out[land]=grey[land,None]
    out[...,2][~land]=blue[~land]
    decoded=decode_height_tga(out,land,min_sea_height,max_land_height)
    error=np.abs(decoded.astype('float64')-a)
    report={
        'land_nodes':int(land.sum()),'water_nodes':int((~land).sum()),
        'min_sea_height':min_sea_height,'max_land_height':max_land_height,
        'land_height_quantum_metres':max_land_height/255.,'sea_depth_quantum_metres':abs(min_sea_height)/255.,
        'land_input_nonpositive_nodes':int((land&(a<=0)).sum()),
        'water_input_nonnegative_nodes':int((~land&(a>=0)).sum()),
        'land_input_below_one_quantum_nodes':int((land&(a<max_land_height/255.)).sum()),
        'water_input_shallower_than_one_quantum_nodes':int((~land&(a>min_sea_height/255.)).sum()),
        'land_above_encoding_limit_nodes':int((land&(a>max_land_height)).sum()),
        'water_below_encoding_limit_nodes':int((~land&(a<min_sea_height)).sum()),
        'maximum_absolute_encoding_error_metres':float(error.max()),
        'RMS_encoding_error_metres':float(np.sqrt(np.mean(error**2))),
        'formulas':{'land':'grey*max_land_height/255','sea':'min_sea_height*(255-blue)/255'},
    }
    return out,decoded,report

def write_height_pair(folder,metres,land_nodes,min_sea_height=-3122.256,max_land_height=9511.272,hgt_precision='quantized_pair'):
    """Write a consistent candidate HGT/TGA pair, never a fallback-size HGT.

    quantized_pair(default): HGT is exactly the float32 decode of the newTGA.
    dem_float: HGT retains globally clamped DEMprecision; TGA is its quantized
    visual/editing fallback, and the reported discrepancy is explicit.
    """
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    a=np.asarray(metres,dtype='float32');land=np.asarray(land_nodes,dtype=bool)
    if a.ndim!=2 or any(s<3 or (s-1)%2 for s in a.shape):
        raise ValueError('Physical height grid must be (2H+1)x(2W+1), with odd dimensions')
    rgb,decoded,report=encode_height_tga(a,land,min_sea_height,max_land_height)
    if hgt_precision=='quantized_pair':
        hgt=decoded
    elif hgt_precision=='dem_float':
        hgt=np.where(land,np.clip(a,max_land_height/255.,max_land_height),np.clip(a,min_sea_height,min_sea_height/255.)).astype('float32')
    else:
        raise ValueError('Unknown HGT precision policy')
    Image.fromarray(rgb).save(folder/'map_heights.tga',compression=None)
    hgt_receipt=write_hgt(folder/'map_heights.hgt',hgt)
    reread=read_hgt(folder/'map_heights.hgt',((a.shape[1]-1)//2,(a.shape[0]-1)//2))
    image_reread=np.asarray(Image.open(folder/'map_heights.tga'))
    assert np.array_equal(hgt,reread) and np.array_equal(rgb,image_reread)
    report.update(hgt_precision_policy=hgt_precision,HGT=hgt_receipt,TGA_sha256=hashlib.sha256((folder/'map_heights.tga').read_bytes()).hexdigest(),HGT_decoded_TGA_exact=bool(np.array_equal(hgt,decoded)),HGT_TGA_maximum_difference_metres=float(np.max(np.abs(hgt.astype('float64')-decoded.astype('float64')))),native_region_dimensions=[(a.shape[1]-1)//2,(a.shape[0]-1)//2])
    (folder/'height-pair-report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report

def categorical_tile_to_nodes(tile_RGB):
    """Nearest category expansion; exact tile centres at[1::2,1::2].

    Shared boundary nodes choose the tile to their South/East, with outer edges
    clamped. For a real coast use the shared geographic mask at node coordinates
    instead; no interpolated categorical RGB colours are permitted.
    """
    a=np.asarray(tile_RGB,dtype='uint8');h,w=a.shape[:2]
    if a.shape!=(h,w,3):
        raise ValueError('Categorical RGB tile grid expected')
    y=np.minimum(np.arange(2*h+1)//2,h-1);x=np.minimum(np.arange(2*w+1)//2,w-1)
    out=a[y[:,None],x[None,:]]
    assert np.array_equal(out[1::2,1::2],a)
    return out

def smoke_tests():
    folder=HERE/'toy-height-format-test';folder.mkdir(exist_ok=True)
    tiny=np.array([[-100.,0.,10.],[300.5,5000.125,-2.]],dtype='float32')
    write_hgt(folder/'container-only.hgt',tiny)
    raw=(folder/'container-only.hgt').read_bytes()
    assert struct.unpack('<II',raw[:8])==(3,2)
    assert struct.unpack('<3f',raw[8:20])==tuple(float(x) for x in tiny[-1])
    assert np.array_equal(read_hgt(folder/'container-only.hgt'),tiny)
    dem=np.array([[-4000.,-100.,-1.,0.,2.],[-500.,-30.,20.,1000.,6000.],[-3122.,-10.,40.,2000.,10000.]],dtype='float32')
    land=np.array([[0,0,0,1,1],[0,0,1,1,1],[0,0,1,1,1]],dtype=bool)
    pair=write_height_pair(folder/'pair',dem,land)
    assert pair['HGT_decoded_TGA_exact']
    wrong_size_refused=False
    try:
        read_hgt(folder/'pair/map_heights.hgt',(4800,1920))
    except ValueError:
        wrong_size_refused=True
    assert wrong_size_refused
    rgb=np.array([[[0,128,0],[64,0,0]],[[128,128,64],[128,0,0]]],dtype='uint8')
    nodes=categorical_tile_to_nodes(rgb)
    assert nodes.shape==(5,5,3) and np.array_equal(nodes[1::2,1::2],rgb)
    return {'status':'PASS','container_header_width_height':[3,2],'container_file_bytes':len(raw),'body_first_row_is_south_row':True,'float32_roundtrip_exact':True,'toy_pair_HGT_TGA_exact':True,'wrong_target_grid_refused':wrong_size_refused,'category_centres_exact':True,'toy_pair_encoding_report':pair,'no_installed_or_frozen_source_modified':True}

if __name__=='__main__':
    result=smoke_tests()
    (HERE/'height-format-verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
