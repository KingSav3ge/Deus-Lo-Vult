"""Independent raw-byte/geometry replay; imports no benchmark/geo implementation.

This is a second local implementation, not external QA or Windows/native evidence.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import zipfile
import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy.spatial import cKDTree


def review(root,evidence):
    here=Path(__file__).resolve().parent
    report=json.loads((evidence/'BENCHMARK.json').read_text(encoding='utf-8'))
    n=np.load(evidence/'nodes.npy',allow_pickle=False)
    checks={}
    def check(name,ok):
        checks[name]=bool(ok)
        if not ok:raise ValueError('Independent check failed: '+name)
    check('explicit_new_source_identity',report['baseline_commit']=='cd25dcbf4a99e652f0adf759a3afed986041047a' and not report['full_source_qualification_transferred'])
    check('actual_sample_count_and_unique_nodes',n.shape==(25043,12) and len(set(map(tuple,n[:,:2])))==25043)
    projection=json.loads((root/'regional-maps/old-world-physical-v1/inputs/projection.json').read_text(encoding='utf-8'))
    inv=Transformer.from_crs(projection['proj_string'],'EPSG:4326',always_xy=True,force_over=True)
    forward=Transformer.from_crs('EPSG:4326',projection['proj_string'],always_xy=True,force_over=True)
    res=projection['metres_per_projected_pixel'];ex,ey=projection['projected_top_left_edge']
    y,x=np.mgrid[1740:1955,7244:7445]
    lon,lat=inv.transform(ex+x*res/2,ey-y*res/2)
    m=(lon>=42)&(lon<=45.5)&(lat>=32.5)&(lat<=37.5)
    check('entire_geographic_bbox_not_rectangular_halo',np.array_equal(n[:,:2],np.column_stack((x[m],y[m]))))
    check('projection_and_node_registration',np.allclose(n[:,2:4],np.column_stack((lon[m],lat[m])),rtol=0,atol=1e-10))
    base=root/'data/world/maps/base'
    with (base/'map_heights.hgt').open('rb') as f:wh=struct.unpack('<II',f.read(8))
    check('HGT_little_endian_dimensions',wh==(8161,4081))
    raw=np.memmap(base/'map_heights.hgt',dtype='<f4',mode='r',offset=8,shape=(4081,8161))
    ix,iy=n[:,0].astype(int),n[:,1].astype(int)
    values=raw[4080-iy,ix]
    check('all_reported_native_samples_raw_bit_exact',np.array_equal(values.view('u4'),n[:,4].astype('float32').view('u4')))
    with (base/'map_heights.tga').open('rb') as f:header=f.read(18)
    check('TGA_truecolor24_bottom_left',header[2]==2 and header[16]==24 and header[17]==0)
    bgr=np.memmap(base/'map_heights.tga',dtype='u1',mode='r',offset=18,shape=(4081,8161,3))
    rgb=bgr[4080-iy,ix][:,::-1]
    is_land=(rgb[:,0]>0)&(rgb[:,0]==rgb[:,1])&(rgb[:,1]==rgb[:,2])
    wanted=np.empty(len(n),'float32')
    wanted[is_land]=(rgb[is_land,0].astype('float64')*9511.272/255).astype('float32')
    wanted[~is_land]=(-3122.256*(255-rgb[~is_land,2].astype('float64'))/255).astype('float32')
    check('independent_signed_quantization_bits',np.array_equal(values.view('u4'),wanted.view('u4')))
    check('sample_masks_and_sign_counts',np.array_equal(n[:,6],is_land) and is_land.sum()==24255 and (~is_land).sum()==788 and n[:,7].sum()==183)
    # Metadata and full-resolution values are decoded directly, without producer imports.
    tiles={}
    for south in range(32,38):
        for west in range(42,46):
            p=here/f'inputs/cog/N{south:02d}-E{west:03d}.tif'
            receipt=json.loads(p.with_suffix('.receipt.json').read_text(encoding='utf-8'))
            check(f'COG_{south}_{west}_hash',hashlib.sha256(p.read_bytes()).hexdigest()==receipt['sha256'])
            with Image.open(p) as im:
                keys=im.tag_v2[34735];items=[keys[i:i+4] for i in range(4,len(keys),4)]
                check(f'COG_{south}_{west}_registration',im.size==(1200,1200) and im.mode=='F' and (1025,0,1,2) in items and (2048,0,1,4326) in items and np.allclose(im.tag_v2[33922],(0,0,0,west,south+1,0),rtol=0,atol=1e-12) and np.allclose(im.tag_v2[33550],(1/1200,1/1200,0),rtol=0,atol=1e-14))
                tiles[south,west]=np.asarray(im).copy()
    def sample(lons,lats):
        gx=lons*1200;gy=(90-lats)*1200
        cols=np.floor(gx).astype('int64');rows=np.floor(gy).astype('int64')
        result=np.zeros(len(lons))
        for dx,dy in [(0,0),(1,0),(0,1),(1,1)]:
            cc=cols+dx;rr=rows+dy;vv=np.empty(len(lons))
            tile_west=cc//1200;tile_south=89-rr//1200
            covered=np.zeros(len(lons),bool)
            for s,w in tiles:
                selected=(tile_south==s)&(tile_west==w)
                vv[selected]=tiles[s,w][rr[selected]%1200,cc[selected]%1200]
                covered|=selected
            if not covered.all():raise ValueError('Uncovered independent COG corner')
            wx=(gx-cols) if dx else 1-(gx-cols)
            wy=(gy-rows) if dy else 1-(gy-rows)
            result+=vv*wx*wy
        return result
    actual_cop=sample(n[:,2],n[:,3])
    check('all_25043_DSM_samples_replayed',np.isfinite(actual_cop).all() and np.allclose(actual_cop,n[:,5],rtol=0,atol=1e-7))
    dry=n[:,11]==1
    check('dry_mask_exact_declared_exclusions',np.array_equal(dry,(n[:,6]==1)&(n[:,7]==0)&(n[:,9]==0)) and dry.sum()==23197)
    diff=n[:,4]-actual_cop
    for name,m in [('all_in_bbox',np.ones(len(n),bool)),('dry_unprotected',dry),('native_water',~is_land)]:
        s=report['terrain_comparison'][name]['native_minus_Copernicus_metres']
        check(name+'_difference_stats',s['count']==m.sum() and abs(s['mean']-diff[m].mean())<1e-7 and abs(s['rms']-np.sqrt(np.mean(diff[m]**2)))<1e-7)
    for lo,hi in [(32.5,34),(34,35.5),(35.5,37.5)]:
        a=dry&(n[:,3]>=lo)&((n[:,3]<hi) if hi<37.5 else (n[:,3]<=hi))
        s=report['terrain_comparison'][f'dry_lat_{lo}_{hi}']['absolute_difference_metres']
        check(f'latitude_{lo}_{hi}_all_samples',s['count']==a.sum() and abs(s['mean']-np.mean(abs(diff[a])))<1e-7)
    with Image.open(base/'map_regions.tga') as im:regions=np.asarray(im)
    protected=set()
    for yy,xx in np.argwhere(np.all(regions==0,axis=2)|np.all(regions==255,axis=2)):
        if 2*xx+2<7244 or 2*xx>=7445 or 2*yy+2<1740 or 2*yy>=1955:continue
        for dy in range(3):
            for dx in range(3):protected.add((2*xx+dx,2*yy+dy))
    check('marker_platforms_independent_actual_raster',np.array_equal(n[:,7].astype(bool),[tuple(p) in protected for p in n[:,:2].astype(int)]))
    ry,rx=np.mgrid[870:977,3622:3722]
    rlon,rlat=inv.transform(ex+(rx+.5)*res,ey-(ry+.5)*res)
    rvalid=(rlon>=42)&(rlon<=45.5)&(rlat>=32.5)&(rlat<=37.5)
    r=regions[870:977,3622:3722];water=np.all(r==[41,140,233],axis=2)
    marker=np.all(r==0,axis=2)|np.all(r==255,axis=2)
    check('6234_region_centres_and_water_count',rvalid.sum()==6234 and (water&rvalid).sum()==215)
    check('20_contract_markers_actual_bijection',len(report['protected_markers'])==20 and {(m['image_xy'][0],m['image_xy'][1]) for m in report['protected_markers']}==set(zip(rx[marker&rvalid],ry[marker&rvalid])))
    nav_cells=set()
    archive=root/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    with zipfile.ZipFile(archive) as z:
        proposals=json.loads(z.read('engine-audit/topology/navriver-port-proposals.json'))
    for proposal in proposals:
        if proposal.get('accepted') and proposal.get('river_name')=='Tigris':
            for ox,oy in proposal['path_to_existing_terminal_water_image_xy']:
                xx=ox-521
                if 3622<=xx<3722 and 870<=oy<977 and rvalid[oy-870,xx-3622]:nav_cells.add((xx,oy))
    saved=np.load(evidence/'documented_water_cells.npy',allow_pickle=False)
    check('40_water_cells_from_original_precrop_ledger',len(nav_cells)==40 and nav_cells==set(map(tuple,saved.astype(int))) and all(water[y-870,x-3622] for x,y in nav_cells))
    h=np.load(evidence/'hydronodes.npy',allow_pickle=False)
    check('147_original_band_cells_retained',h.shape==(147,10))
    points=np.column_stack((ex+(np.r_[h[:,0],saved[:,0]]+.5)*res,ey-(np.r_[h[:,1],saved[:,1]]+.5)*res))
    tree=cKDTree(points)
    joint=report['hydrography']['separate_joint_representation_diagnostic']
    for label,expected_count in [('NE50',836),('NE10',1604)]:
        curve=np.load(evidence/(label+'_curve.npy'),allow_pickle=False)
        d=tree.query(curve)[0]
        s=joint['reference_coverage'][label]['reference_to_native_blue_or_documented_water_projected_metres']
        check(label+'_joint_reverse_coverage',len(d)==expected_count and abs(s['maximum']-d.max())<1e-7 and s['count']==len(d))
        blue=cKDTree(points[:147]).query(curve)[0]
        original=report['hydrography']['all_same_family_reference_coverage'][label]['reference_to_native_band_projected_metres']
        check(label+'_original_blue_only_score_preserved',abs(original['maximum']-blue.max())<1e-7)
    check('no_candidate_or_downstream_acceptance',not report['candidate'] and report['native_files_changed']==0 and not report['geography_ready_for_locations'] and not report['native_compilation_editor_navigation_gameplay_tested'])
    return {'status':'PASS','checks':checks,'count':len(checks),'external_or_Windows_review':False,
            'scope':'Independent local implementation from actual raw bytes; not native rendering/navigation or historic shoreline proof.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--evidence',type=Path,required=True);a=p.parse_args()
    print(json.dumps(review(a.baseline.resolve(),a.evidence.resolve()),indent=2))
