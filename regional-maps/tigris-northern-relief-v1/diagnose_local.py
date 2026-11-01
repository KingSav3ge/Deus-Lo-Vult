"""Bounded source/support diagnosis only; no native candidate or plotting imports."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile
import numpy as np
from PIL import Image

HERE=Path(__file__).resolve().parent
STUDY=HERE.parent/'tigris-benchmark-v1'
sys.path.insert(0,str(STUDY))
from geo import ll_for_nodes,tga,hgt,Copernicus,identity,stats

PROTOCOL='671f19f362f01b2689acd8cf56b69432c6cec40e1c04d2499d268dd309a9935d'
TILE='f74a8b311353d7485bbcdd52767752ad79361914645e46b9b103708beea3b863'


def quality_at_corners(lon,lat):
    """Categorical classes stay separate for all four contributing DEM pixels."""
    cache={};metadata={}
    receipt=json.loads((HERE/'inputs/QUALITY-ASSET-RECEIPTS.json').read_text(encoding='utf-8'))
    declared={r['file']:r for r in receipt}
    col=np.floor(lon*1200).astype(int);row=np.floor((90-lat)*1200).astype(int)
    out={}
    for layer in ['EDM','FLM','WBM','HEM']:
        corners=[]
        for dx,dy in [(0,0),(1,0),(0,1),(1,1)]:
            c,r=col+dx,row+dy;west=c//1200;south=89-r//1200
            v=np.empty(lon.shape,float);covered=np.zeros(lon.shape,bool)
            for s,w in np.unique(np.column_stack((south.ravel(),west.ravel())),axis=0):
                key=(layer,int(s),int(w))
                if key not in cache:
                    name=f'Copernicus_DSM_COG_30_N{s:02d}_00_E{w:03d}_00_{layer}.tif';file=HERE/'inputs'/name
                    if identity(file)['sha256']!=declared[name]['sha256']:raise ValueError('Quality asset hash mismatch')
                    with Image.open(file) as im:
                        tags=im.tag_v2;k=tags[34735];items=[k[i:i+4] for i in range(4,len(k),4)]
                        if (im.size!=(1200,1200) or (1025,0,1,2) not in items or (2048,0,1,4326) not in items or
                            not np.allclose(tags[33550],(1/1200,1/1200,0),rtol=0,atol=1e-14) or
                            not np.allclose(tags[33922],(0,0,0,w,s+1,0),rtol=0,atol=1e-12)):
                            raise ValueError('Quality grid does not match DEM point grid')
                        cache[key]=np.asarray(im).copy()
                        nodata=tags.get(42113)
                        metadata[name]={'mode':im.mode,'size':list(im.size),'nodata':nodata,'sha256':declared[name]['sha256']}
                        if layer=='HEM' and float(nodata)!=-32767:raise ValueError('Unexpected HEM NoData contract')
                m=(west==w)&(south==s);v[m]=cache[key][r[m]%1200,c[m]%1200];covered|=m
            if not covered.all():raise ValueError('Uncovered quality corner')
            corners.append(v)
        out[layer]=np.stack(corners,axis=-1)
    return out,metadata


def source_coordinates(lon,lat):
    x=(np.asarray(lon)+180)/360*8192-.5
    y=(1-np.arcsinh(np.tan(np.deg2rad(lat)))/np.pi)/2*8192-.5
    return x,y


def source_bilinear(values,x,y):
    ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
    dx,dy=x-ix,y-iy
    v=(values[iy,ix]*(1-dx)*(1-dy)+values[iy,ix+1]*dx*(1-dy)+
       values[iy+1,ix]*(1-dx)*dy+values[iy+1,ix+1]*dx*dy)
    return v.astype('float32')


def diagnose(root):
    if identity(HERE/'inputs/LOCAL-PROTOCOL.json')['sha256']!=PROTOCOL:raise ValueError('Local premeasurement scope changed')
    if identity(HERE/'inputs/original-terrarium-z5-19-12.png')['sha256']!=TILE:raise ValueError('Original z5 reference differs')
    with Image.open(HERE/'inputs/original-terrarium-z5-19-12.png') as im:
        rgb=np.asarray(im.convert('RGB'),dtype='float32')
    old=rgb[...,0]*256+rgb[...,1]+rgb[...,2]/256-32768
    yy,xx=np.mgrid[1734:1755,7308:7329]
    lon,lat=ll_for_nodes(xx,yy)
    sx,sy=source_coordinates(lon,lat)
    if not ((np.floor(sx).astype(int)//256==19).all() and (np.floor(sy).astype(int)//256==12).all()):
        raise ValueError('Scope needs different original source tile')
    original=source_bilinear(old,sx-19*256,sy-12*256)
    base=root/'data/world/maps/base'
    native=np.array(hgt(base/'map_heights.hgt')[1734:1755,7308:7329])
    height_rgb=np.array(tga(base/'map_heights.tga')[1734:1755,7308:7329])
    expected=(np.clip(np.rint(original.astype(float)*255/9511.272),1,255)*(9511.272/255)).astype('float32')
    land=np.all(height_rgb==height_rgb[...,:1],axis=2)&(height_rgb[...,0]>0)
    cop=Copernicus(STUDY/'inputs/cog');point=cop.sample(lon,lat)
    ix,iy=np.floor(sx).astype(int),np.floor(sy).astype(int)
    source_cells=sorted(set((int(x+dx),int(y+dy)) for x,y in zip(ix.ravel(),iy.ravel()) for dx,dy in [(0,0),(1,0),(0,1),(1,1)]))
    # Explicit area-support approximation; original provider's reduction kernel
    # is NOT inferred from this comparison or fitted to the target.
    t=(np.arange(33)+.5)/33
    fy,fx=np.meshgrid(t,t,indexing='ij')
    mean=np.full_like(old,np.nan,dtype='float64');weighted=np.full_like(old,np.nan,dtype='float64')
    support_rows=[]
    for x,y in source_cells:
        qlon=(x+fx)/8192*360-180
        qlat=np.rad2deg(np.arctan(np.sinh(np.pi*(1-2*(y+fy)/8192))))
        z=cop.sample(qlon,qlat)
        weights=np.cos(np.deg2rad(qlat))**2
        a=float(z.mean());b=float(np.sum(z*weights)/weights.sum())
        mean[y-12*256,x-19*256]=a;weighted[y-12*256,x-19*256]=b
        support_rows.append([x,y,float(old[y-12*256,x-19*256]),a,b,float(z.min()),float(z.max())])
    matched=source_bilinear(mean,sx-19*256,sy-12*256)
    matched_ground=source_bilinear(weighted,sx-19*256,sy-12*256)
    k=(10,10);kx,ky=int(ix[k]),int(iy[k]);dx,dy=float(sx[k]-kx),float(sy[k]-ky)
    weights=[(1-dx)*(1-dy),dx*(1-dy),(1-dx)*dy,dx*dy]
    centres=[]
    for (ox,oy),weight in zip([(0,0),(1,0),(0,1),(1,1)],weights):
        x,y=kx+ox,ky+oy
        centres.append({'global_source_pixel':[x,y],'weight':weight,'original_pixel_metres':float(old[y-3072,x-4864]),
                        'DSM_area_support_mean_metres':float(mean[y-3072,x-4864]),
                        'DSM_ground_area_weighted_mean_metres':float(weighted[y-3072,x-4864]),
                        'pixel_centre_lonlat':[(x+.5)/8192*360-180,float(np.rad2deg(np.arctan(np.sinh(np.pi*(1-2*(y+.5)/8192)))))]})
    # Independent coarse regional array verifies projection/source sampling at
    # actual odd nodes; it is provenance, not independent terrain validation.
    archive=root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    with zipfile.ZipFile(archive) as z:
        coarse=np.load(io.BytesIO(z.read('grid/elevation-metres.npy')),allow_pickle=False)
    odd=(xx%2==1)&(yy%2==1)
    coarse_values=coarse[((yy-1)//2)[odd],((xx-1)//2)[odd]]
    checks={'target_is_even_physical_node_not_regional_centre':int(xx[k])==7318 and int(yy[k])==1744 and not odd[k],
            'all441_nodes_native_land':bool(land.all()),
            'original_z5_exact_hash':True,'original_z5_native_registration_from_100_odd_node_controls':bool(np.array_equal(coarse_values.view('u4'),original[odd].view('u4'))),
            'native_pair_still_exact':bool(np.array_equal((height_rgb[...,0].astype(float)*(9511.272/255)).astype('float32').view('u4'),native.view('u4'))),
            'target_native_is_quantized_original_z5':bool(native[k]==expected[k]),
            'all441_native_nodes_are_quantized_original_z5':bool(np.array_equal(native.view('u4'),expected.view('u4'))),
            'point_DSM_matches_Windows':bool(abs(point[k]-3670.77392274058)<1e-5)}
    quality,qmeta=quality_at_corners(lon,lat)
    control=json.loads((HERE/'inputs/WINDOWS-25NODE-CONTROL.json').read_text(encoding='utf-8'))
    block=(native-point)[10:15,8:13]
    checks['independent_Windows_25node_grid_reproduced']=bool(np.allclose(block,control['native_minus_DSM_metres_rows_y_then_x'],rtol=0,atol=1e-6))
    checks['quality_target_external_ASTER_fill_no_error_bound']=bool(np.all(quality['EDM'][k]==2) and np.all(quality['FLM'][k]==3) and np.all(quality['HEM'][k]==-32767) and np.all(quality['WBM'][k]==0))
    quality_report={'target_four_corners':{name:values[k].tolist() for name,values in quality.items()},
                    'all441_nodes_four_corner_counts':{name:{str(float(value)):int(n) for value,n in zip(*np.unique(quality[name],return_counts=True))} for name in ['EDM','FLM','WBM']},
                    'HEM_corner_NoData_count':int((quality['HEM']==-32767).sum()),
                    'HEM_usable_corner_statistics':stats(quality['HEM'][quality['HEM']!=-32767]),
                    'nodes_all_four_ASTER_infill':int(np.all(quality['FLM']==3,axis=-1).sum()),
                    'nodes_any_ASTER_infill':int(np.any(quality['FLM']==3,axis=-1).sum()),
                    'nodes_all_four_HEM_NoData':int(np.all(quality['HEM']==-32767,axis=-1).sum()),
                    'nodes_any_HEM_NoData':int(np.any(quality['HEM']==-32767,axis=-1).sum()),
                    'metadata':qmeta,'legend':'inputs/QUALITY-LEGEND.json',
                    'interpretation':'Target reference is ASTER-filled, not direct TanDEM-X; HEMsentinel is unavailable error, not zero. Product-wide accuracy/independence cannot be assigned to the target.'}
    result={'status':'PASS' if all(checks.values()) else 'DIAGNOSIS_REQUIRES_EXPLANATION','baseline':'cd25dcbf4a99e652f0adf759a3afed986041047a',
            'scope_half_open':[7308,1734,7329,1755],'nodes':441,'checks':checks,
            'target':{'physical_xy':[7318,1744],'continuous_regional_xy':[3658.5,871.5],'longitude':float(lon[k]),'latitude':float(lat[k]),
                      'native_metres':float(native[k]),'original_z5_bilinear_metres':float(original[k]),'original_z5_quantized_metres':float(expected[k]),
                      'modern_DSM_point_metres':float(point[k]),'DSM_source_support_33x33_uniform_mean_metres':float(matched[k]),
                      'DSM_source_support_ground_area_mean_metres':float(matched_ground[k]),
                      'native_minus_point_metres':float(native[k]-point[k]),'native_minus_source_support_mean_metres':float(native[k]-matched[k]),
                      'four_original_source_pixels_and_weights':centres},
            'local_statistics':{'native_signed_metres':stats(native.ravel()),'original_z5_metres':stats(original.ravel()),
                                'DSM_point_metres':stats(point.ravel()),'DSM_source_support_mean_metres':stats(matched.ravel()),
                                'native_minus_DSM_point':stats((native-point).ravel()),'native_minus_DSM_source_support_mean':stats((native-matched).ravel()),
                                'native_minus_original_quantized_mismatches':int(np.count_nonzero(native!=expected))},
            'independent_Windows_25node_control':{'native_minus_DSM_mean':float(block.mean()),'negative':int((block<0).sum()),'positive':int((block>0).sum()),'raw_grid_max_absolute_replay_difference':float(np.max(abs(block-np.array(control['native_minus_DSM_metres_rows_y_then_x']))))},
            'quality_evidence':quality_report,
            'original_source_pixels_with_full_fixed_support':len(source_rows:=support_rows),
            'support_policy':'33x33 equal midpoints per original EPSG3857 source pixel; same four bilinear weights. Uniform source-pixel mean andcos²lat ground-area mean both reported. Not the unknown original reduction kernel.',
            'datum':'CopernicusEGM2008. OriginalTerrarium combines providers/verticalreferences; local original-source identity/datum not established. No fitted offset.',
            'causal_disposition':'Native pair faithfully quantizes original independently sampled coarsez5surface. Fixed support reduces point discrepancy but does not establish original resampling kernel. Target comparison surface is ASTERinfill with no HEMerror estimate, not independently qualified TanDEM-Xgroundtruth. A coherent native correction is NOT justified from these references.',
            'precise_remaining_evidence':'Independent registered local survey/contours or demonstrably independent elevation with local error/quality, original-source datum and supported common spatial footprint. Official Cilo4135m context does not validate this node or convert it to the summit.',
            'native_candidate':False,'native_files_modified':0,'geographic_correction_certified':False,'engine_or_location_readiness':False}
    arrays={'nodes':np.column_stack([a.ravel() for a in [xx,yy,lon,lat,native,original,expected,point,matched,matched_ground]]),
            'source_support_pixels':np.array(source_rows),
            'quality_corners':np.column_stack([xx.ravel(),yy.ravel()]+[quality[layer][...,j].ravel() for layer in ['EDM','FLM','WBM','HEM'] for j in range(4)])}
    return result,arrays


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve()
    if out.exists():raise ValueError('Preserve prior evidence; choose a new output directory')
    report,arrays=diagnose(a.baseline.resolve());out.mkdir(parents=True)
    (out/'LOCAL-DIAGNOSIS.json').write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    for n,v in arrays.items():np.save(out/(n+'.npy'),v,allow_pickle=False)
    (out/'OUTPUTS.json').write_text(json.dumps({f.name:identity(f) for f in sorted(out.iterdir()) if f.is_file()},indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'status':report['status'],'checks':report['checks'],'target':report['target'],
                      'native_candidate':False,'native_files_modified':0},indent=2))
