"""Read-only Tigris regional measurement. Source checks are not native qualification."""
import argparse
import io
import json
from pathlib import Path
import re
import zipfile
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from pyproj import Geod
from geo import (SOURCE, PROTOCOL_SHA, RES, EDGE, BBOX, FWD, INV, identity, tga, hgt,
                 ll_for_nodes, in_bbox, Copernicus, polygon_mask, clipped_segments,
                 projected_segments, distances, dense_points, stats)

HERE = Path(__file__).resolve().parent
ARCHIVE = 'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
SEA = (41,140,233)


def write_json(path, obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def check_inputs(root):
    inputs = HERE/'inputs'
    frozen = json.loads((HERE/'INPUTS.json').read_text(encoding='utf-8'))
    actual = {p.relative_to(inputs).as_posix():identity(p) for p in inputs.rglob('*') if p.is_file()}
    if frozen['files'] != actual: raise ValueError('Frozen reference inventory differs')
    if identity(inputs/'PROTOCOL.json')['sha256'] != PROTOCOL_SHA:
        raise ValueError('Premeasurement protocol changed')
    baseline = json.loads((inputs/'BASELINE.json').read_text(encoding='utf-8'))
    if baseline['baseline_commit'] != SOURCE or not baseline['native_391_entries_equal_control']:
        raise ValueError('Wrong explicit source identity')
    for name, expected in baseline['files'].items():
        if identity(root/name) != expected: raise ValueError('Bound source differs: '+name)
    declared = json.loads((root/'CURRENT-BUILD.json').read_text(encoding='utf-8'))['native_data']
    actual = {p.relative_to(root/'data').as_posix():identity(p) for p in (root/'data').rglob('*') if p.is_file()}
    if len(actual) != 391 or actual != declared or actual != baseline['fresh_native_inventory']:
        raise ValueError('Hydrated 391-file native baseline mismatch')
    return baseline, frozen


def quantized_land(a, hi):
    return (np.clip(np.rint(np.asarray(a)*255/hi),1,255)*hi/255).astype('float32')


def terrain_strata(native, reference, valid, water, platform, shore, barrier, lat):
    dry = valid & ~water & ~platform & ~shore
    masks = {'all_in_bbox':valid, 'native_water':valid&water,
             'native_positive_land':valid&~water, 'marker_platform':valid&platform,
             'product_water_or_shore_neighbourhood':valid&shore,
             'source_access_barrier':valid&barrier, 'dry_unprotected':dry}
    for lo,hi in [(32.5,34),(34,35.5),(35.5,37.5)]:
        masks[f'dry_lat_{lo}_{hi}'] = dry&(lat>=lo)&((lat<hi) if hi<37.5 else (lat<=hi))
    out = {}
    for name,m in masks.items():
        diff = native[m]-reference[m]
        out[name] = {'native_metres':stats(native[m]),'Copernicus_DSM_metres':stats(reference[m]),
                     'native_minus_Copernicus_metres':stats(diff),'absolute_difference_metres':stats(abs(diff))}
    return out,dry


def lake_data(path, points):
    out = []
    for i,f in enumerate(json.loads(path.read_text(encoding='utf-8'))['features']):
        g=f['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
        a=np.array([xy for p in polys for ring in p for xy in ring])
        if a[:,0].max()<BBOX[0] or a[:,0].min()>BBOX[2] or a[:,1].max()<BBOX[1] or a[:,1].min()>BBOX[3]:continue
        out.append(({'index':i,'name':f['properties'].get('name'),
                     'class':f['properties'].get('featurecla'),
                     'reference_bbox':[float(a[:,0].min()),float(a[:,1].min()),float(a[:,0].max()),float(a[:,1].max())],
                     'medieval_shoreline_qualified':False},polygon_mask(g,points)))
    return out


def measure(root):
    baseline,frozen = check_inputs(root)
    base = root/'data/world/maps/base'
    x0,y0,x1,y1 = [3622,870,3722,977]
    nx0,ny0,nx1,ny1 = [7244,1740,7445,1955]
    ny,nx = np.mgrid[ny0:ny1,nx0:nx1]
    lon,lat = ll_for_nodes(nx,ny);valid=in_bbox(lon,lat)
    rgb = np.array(tga(base/'map_heights.tga')[ny0:ny1,nx0:nx1])
    native = np.array(hgt(base/'map_heights.hgt')[ny0:ny1,nx0:nx1])
    terrain=(base/'descr_terrain.txt').read_text(encoding='utf-8-sig')
    low=float(re.search(r'min_sea_height\s+(-?[\d.]+)',terrain)[1])
    high=float(re.search(r'max_land_height\s+(-?[\d.]+)',terrain)[1])
    land = np.all(rgb==rgb[...,:1],axis=2)&(rgb[...,0]>0)
    decoded = np.where(land,rgb[...,0].astype('float64')*(high/255),
                       low*(255-rgb[...,2].astype('float64'))/255).astype('float32')
    ground=np.array(tga(base/'map_ground_types.tga')[ny0:ny1,nx0:nx1])
    rfull=tga(base/'map_regions.tga')
    regions=np.array(rfull[y0:y1,x0:x1]);features=np.array(tga(base/'map_features.tga')[y0:y1,x0:x1])
    rough=np.array(tga(base/'map_roughness.tga')[ny0:ny1-1,nx0:nx1-1])
    ry,rx=np.mgrid[y0:y1,x0:x1];rlon,rlat=ll_for_nodes(2*rx+1,2*ry+1);rvalid=in_bbox(rlon,rlat)
    rwater=np.all(regions==SEA,axis=2)
    rmarker=np.all(regions==0,axis=2)|np.all(regions==255,axis=2)
    # Include halo markers whose 3x3 physical footprints overlap our node envelope.
    platform=np.zeros(valid.shape,bool)
    halo=np.array(rfull[y0-1:y1+1,x0-1:x1+1])
    for hy,hx in np.argwhere(np.all(halo==0,axis=2)|np.all(halo==255,axis=2)):
        mx,my=x0-1+hx,y0-1+hy
        a,b,c,d=max(2*mx,nx0)-nx0,max(2*my,ny0)-ny0,min(2*mx+3,nx1)-nx0,min(2*my+3,ny1)-ny0
        if a<c and b<d:platform[b:d,a:c]=True
    barrier_full=np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png'))==255
    rbarrier=barrier_full[y0:y1,x0:x1]
    nbarrier=barrier_full[np.clip(ny//2,0,2039),np.clip(nx//2,0,4079)]
    copier=Copernicus(HERE/'inputs/cog')
    cop=np.zeros(valid.shape,float);cop[valid]=copier.sample(lon[valid],lat[valid])
    rcop=np.zeros(rvalid.shape,float);rcop[rvalid]=copier.sample(rlon[rvalid],rlat[rvalid])
    lakes=lake_data(HERE/'inputs/ne50-lakes.geojson',np.column_stack((lon.ravel(),lat.ravel())))
    productwater=np.zeros(valid.shape,bool)
    lake_report=[]
    for row,m in lakes:
        full_polygon=m.reshape(valid.shape)
        productwater|=full_polygon  # retain outside-bbox halo before shoreline dilation
        m=full_polygon&valid
        row.update(physical_nodes=int(m.sum()),native_water_nodes=int((m&~land).sum()),
                   native_positive_nodes=int((m&land).sum()),DSM_surface_metres=stats(cop[m]),
                   native_signed_metres=stats(native[m]))
        lake_report.append(row)
    # Two physical-node steps = one native regional cell; no post-result tuning.
    shore=ndi.binary_dilation(productwater|~land,structure=np.ones((5,5),bool))
    strata,dry=terrain_strata(native,cop,valid,~land,platform,shore,nbarrier,lat)
    qref=quantized_land(cop,high)
    strata['dry_unprotected']['native_minus_quantized_DSM_metres']=stats(native[dry]-qref[dry])
    strata['dry_unprotected']['same_quantized_grey_nodes']=int(np.count_nonzero(native[dry]==qref[dry]))
    strata['dry_unprotected']['within_one_quantum_nodes']=int(np.count_nonzero(abs(native[dry]-qref[dry])<=high/255+.001))
    with zipfile.ZipFile(root/ARCHIVE) as z:
        source=np.load(io.BytesIO(z.read('grid/elevation-metres.npy')),allow_pickle=False)[y0:y1,x0:x1]
        ne10=json.loads(z.read('sources/ne_10m_rivers_lake_centerlines.geojson'))
        nav_proposals=json.loads(z.read('engine-audit/topology/navriver-port-proposals.json'))
        nav_receipt=json.loads(z.read('engine-audit/topology/navriver-validation.json'))
    rnative=native[1::2,1::2]
    rground=ground[1::2,1::2]
    rland=land[1::2,1::2]
    assert rnative.shape==rvalid.shape
    rprotected=platform[1::2,1::2]
    rshore=shore[1::2,1::2]
    rinterpret=rvalid&~rwater&~rprotected&~rshore
    original={'all_centres_native_minus_original_coarse_source_metres':stats(rnative[rvalid]-source[rvalid]),
              'dry_unprotected_native_minus_original_coarse_source_metres':stats(rnative[rinterpret]-source[rinterpret]),
              'dry_unprotected_quantized_original_exact_centres':int(np.count_nonzero(rnative[rinterpret]==quantized_land(source[rinterpret],high))),
              'dry_unprotected_centres':int(rinterpret.sum()),
              'meaning':'Original Terrarium-derived coarse array is native provenance, NOT independent terrain evidence.'}
    hydro=np.all(features==[0,0,255],axis=2)|np.all(features==[0,255,255],axis=2)|np.all(features==255,axis=2)
    xy=np.column_stack((EDGE[0]+(rx.ravel()+.5)*RES,EDGE[1]-(ry.ravel()+.5)*RES))
    ne50=json.loads((HERE/'inputs/ne50-rivers.geojson').read_text(encoding='utf-8'))
    f50=ne50['features'][398];f10=ne10['features'][209]
    if (f50['properties'].get('name'),f50['properties'].get('featurecla'))!=('Tigris','River') or (f10['properties'].get('name'),f10['properties'].get('rivernum'))!=('Tigris',135):
        raise ValueError('Tigris identity changed')
    seg50=projected_segments(clipped_segments(f50));seg10=projected_segments(clipped_segments(f10))
    d50=distances(xy,seg50).reshape(rvalid.shape)
    selected=hydro&rvalid&(d50<=2*RES)
    source_band=rvalid&(d50<=2*RES)
    selected_xy=xy[selected.ravel()]
    if not len(selected_xy):raise ValueError('No native Tigris-band features')
    tree=cKDTree(selected_xy)
    coverage={}
    curves={}
    for label,seg in [('NE50',seg50),('NE10',seg10)]:
        dense=dense_points(seg)
        reverse=tree.query(dense)[0]
        forward=distances(selected_xy,seg)
        coverage[label]={'clipped_segments':len(seg),'dense_reference_points':len(dense),
                         'reference_to_native_band_projected_metres':stats(reverse),
                         'native_band_to_reference_projected_metres':stats(forward),
                         'reverse_over_one_regional_tile':int((reverse>RES).sum()),
                         'reverse_over_two_regional_tiles':int((reverse>2*RES).sum())}
        curves[label]=dense
    # Post-measurement explanation of the retained blue-only gap. Keep its original
    # scores above. Navigation-water cells are a different source representation,
    # not additional blue features or a new reference selector.
    nav_cells=set()
    nav_regions=[]
    for row in nav_proposals:
        if row.get('accepted') and row.get('river_name')=='Tigris':
            nav_regions.append(row['region'])
            for oldx,oldy in row['path_to_existing_terminal_water_image_xy']:
                x=oldx-521;y=oldy  # archived ledger is explicitly the pre-crop 4800 frame
                if x0<=x<x1 and y0<=y<y1 and rvalid[y-y0,x-x0]:nav_cells.add((x,y))
    navmask=np.zeros(rvalid.shape,bool)
    for x,y in nav_cells:navmask[y-y0,x-x0]=True
    navwater=source_band&rwater&navmask
    joint=selected|navwater
    joint_xy=xy[joint.ravel()]
    jointtree=cKDTree(joint_xy)
    jointcoverage={}
    for label,seg in [('NE50',seg50),('NE10',seg10)]:
        reverse=jointtree.query(curves[label])[0]
        jointcoverage[label]={'reference_to_native_blue_or_documented_water_projected_metres':stats(reverse),
                              'joint_native_to_reference_projected_metres':stats(distances(joint_xy,seg)),
                              'reverse_over_one_regional_tile':int((reverse>RES).sum()),
                              'reverse_over_two_regional_tiles':int((reverse>2*RES).sum())}
    rr,cc=np.nonzero(selected)
    # Static valley support screen, on full five-by-five REGIONAL-centre neighbourhoods only.
    fullwindow=ndi.minimum_filter(rvalid.astype('u1'),size=5,mode='constant',cval=0).astype(bool)
    copmin=ndi.minimum_filter(np.where(rvalid,rcop,np.inf),size=5,mode='constant',cval=np.inf)
    natmin=ndi.minimum_filter(np.where(rvalid&~rwater,rnative,np.inf),size=5,mode='constant',cval=np.inf)
    eligible=selected&fullwindow&~rwater
    hydro_report={'all_in_bbox_hydrographic_cells':int((hydro&rvalid).sum()),
                  'Tigris_fixed_two_tile_band_cells':int(selected.sum()),
                  'other_hydrographic_cells':int((hydro&rvalid&~selected).sum()),
                  'band_native_water_cells':int((selected&rwater).sum()),
                  'band_source_barrier_cells':int((selected&rbarrier).sum()),
                  'band_marker_platform_centres':int((selected&rprotected).sum()),
                  'all_same_family_reference_coverage':coverage,
                  'separate_joint_representation_diagnostic':{
                      'reason':'Blue-only reverse gap is tested against the archived navigable-river path, retaining original metrics unchanged.',
                      'archived_receipt_status':nav_receipt['status'],
                      'archived_accepted_Tigris_port_regions':sorted(nav_regions),
                      'archived_path_cells_in_bbox':len(nav_cells),
                      'archived_path_cells_still_water':int((navmask&rwater).sum()),
                      'band_documented_water_cells':int(navwater.sum()),
                      'joint_blue_plus_documented_water_cells':int(joint.sum()),
                      'reference_coverage':jointcoverage,
                      'premodern_exact_channel_or_actual_navigation_certified':False},
                  'band_native_signed_metres':stats(rnative[selected]),
                  'band_DSM_metres':stats(rcop[selected]),
                  'full_window_native_above_neighbourhood_dry_min_metres':stats((rnative-natmin)[eligible]),
                  'full_window_DSM_above_neighbourhood_min_metres':stats((rcop-copmin)[eligible]),
                  'interpretation':'Fixed band can contain tributary/confluence cells; coarse centre and neighbourhood heights are not river-bed, longitudinal flow, or navigation samples.'}
    structure=ndi.generate_binary_structure(2,1)
    labels,ncomp=ndi.label(hydro&rvalid,structure)
    hydro_report['all_hydro_components_inside_bbox_cardinal']=int(ncomp)
    hydro_report['band_component_labels']=list(map(int,np.unique(labels[selected])))
    profiles=[]
    for latitude in [35.5,34.5,33.5]:
        plon=np.linspace(42,45.5,141);plat=np.full(plon.shape,latitude)
        px,py=FWD.transform(plon,plat)
        fx=(np.asarray(px)-EDGE[0])/(RES/2);fy=(EDGE[1]-np.asarray(py))/(RES/2)
        # Bilinear signed HGT profile; crossing water/land is explicitly retained.
        hs=hgt(base/'map_heights.hgt')
        ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int);dx=fx-ix;dy=fy-iy
        hz=(hs[iy,ix]*(1-dx)*(1-dy)+hs[iy,ix+1]*dx*(1-dy)+hs[iy+1,ix]*(1-dx)*dy+hs[iy+1,ix+1]*dx*dy)
        cz=copier.sample(plon,plat)
        profiles.append(np.column_stack((plon,plat,hz,cz)))
    geod=Geod(ellps='WGS84');area,_=geod.polygon_area_perimeter([42,45.5,45.5,42],[32.5,32.5,37.5,37.5])
    region_markers=[]
    cross=json.loads((root/'CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
    expected=set()
    for row in cross:
        for kind,points in [('town',[row['city_game_xy']] if row['city_game_xy'] else []),('port',row['ports_game_xy'])]:
            for x,gy in points:
                y=2039-gy
                if x0<=x<x1 and y0<=y<y1 and rvalid[y-y0,x-x0]:
                    expected.add((x,y))
                    region_markers.append({'region':row['region'],'kind':kind,'settlement':row['settlement'],
                                           'image_xy':[x,y],'game_xy':[x,gy],
                                           'native_centre_metres':float(rnative[y-y0,x-x0]),
                                           'DSM_surface_metres':float(rcop[y-y0,x-x0]),
                                           'actual_marker_matches_contract':bool(np.all(regions[y-y0,x-x0]==(0 if kind=='town' else 255)))})
    actualmarkers={(int(x),int(y)) for y,x in zip(ry[rvalid&rmarker],rx[rvalid&rmarker])}
    checks={'391_native_files_fresh_exact':True,'bound_source_files_exact':True,'protocol_and_raw_inputs_exact':True,
            'finite_regional_HGT':bool(np.isfinite(native).all()),
            'local_signed_HGT_TGA_bit_agreement':bool(np.array_equal(native.view('u4'),decoded.view('u4'))),
            'region_and_height_land_agree':bool(np.array_equal((~rwater)[rvalid],rland[rvalid])),
            'water_sign_and_ground_nodes_agree':bool(np.array_equal((np.all(ground==[196,0,0],axis=2))[valid],(~land)[valid])),
            'access_barrier_matches_native_ground':bool(np.array_equal((np.all(rground==[64,64,64],axis=2)&~rwater)[rvalid],rbarrier[rvalid])),
            'local_access_barrier_avoids_markers_and_water':not bool(np.any(rbarrier&rvalid&(rmarker|rwater))),
            'marker_contract_bijection':expected==actualmarkers and all(r['actual_marker_matches_contract'] for r in region_markers),
            'roughness_grayscale_0_47':bool(np.all(rough==rough[...,:1]) and rough.max()<=47),
            'COG_complete_finite_bbox':bool(np.isfinite(cop[valid]).all()),
            'no_native_candidate_or_source_writes':True}
    report={'status':'PASS' if all(checks.values()) else 'FAIL','scope':'Read-only regional source benchmark; not geographic/native acceptance',
            'baseline_commit':SOURCE,'source_control_native_byte_identity':baseline['native_control_commit'],
            'full_source_qualification_transferred':False,'checks':checks,
            'bounds':{'geographic_bbox':list(BBOX),'WGS84_bbox_area_square_km':abs(area)/1e6,
                      'image_envelope_half_open':[x0,y0,x1,y1],'physical_envelope_half_open':[nx0,ny0,nx1,ny1],
                      'physical_envelope_nodes':int(valid.size),'in_bbox_physical_nodes':int(valid.sum()),
                      'in_bbox_region_centres':int(rvalid.sum()),'marine_coast_in_scope':False},
            'encoding':{'land_quantum_metres':high/255,'sea_quantum_metres':-low/255,
                        'full_resolution_COG_tiles_decoded':len(copier.cache),
                        'signed_HGT_TGA_mismatches':int(np.count_nonzero(native.view('u4')!=decoded.view('u4'))),
                        'positive_land_nodes':int((valid&land).sum()),'negative_water_nodes':int((valid&~land).sum()),
                        'one_quantum_positive_nodes':int((valid&land&(rgb[...,0]==1)).sum()),
                        'marker_platform_nodes':int((valid&platform).sum()),
                        'physical_ground_palette_counts':{','.join(map(str,c)):int(n) for c,n in zip(*np.unique(ground[valid],axis=0,return_counts=True))},
                        'native_metres_not_engine_mesh_units_certified':True},
            'terrain_comparison':strata,'original_source_comparison':original,
            'inland_waters':lake_report,'hydrography':hydro_report,
            'access':{'barrier_region_cells':int((rbarrier&rvalid).sum()),'water_region_cells':int((rwater&rvalid).sum()),
                      'land_region_cells':int((~rwater&rvalid).sum()),'static_mask_only':True},
            'protected_markers':region_markers,
            'candidate':False,'native_files_changed':0,'locations_or_territory_moved':False,
            'native_compilation_editor_navigation_gameplay_tested':False,
            'geography_ready_for_locations':False,
            'uncertainty':['Copernicus DSM surface, EGM2008, edited modern water; native vertical datum/engine mesh unverified.',
                           'Different acquisition product but potential shared voidfill; not certified per-pixel independence.',
                           'Both river products are Natural Earth family and not dated medieval surveys.',
                           'Modern managed shores/banks, coarse-grid quantization and marker platforms require interpretation; no metric-only terrain edit.']}
    # Fixed columns; all in-bbox samples including exclusions remain available for independent review.
    node_columns=['physical_x','physical_y','longitude','latitude','native_signed_metres','Copernicus_DSM_metres',
                  'native_land','marker_platform','product_lake','water_or_shore_neighbourhood','source_barrier','dry_interpretation']
    nodes=np.column_stack([a[valid] for a in [nx,ny,lon,lat,native,cop,land,platform,productwater,shore,nbarrier,dry]])
    hydro_columns=['image_x','image_y','longitude','latitude','native_metres','DSM_metres','NE50_distance_projected_metres',
                   'source_barrier','marker_platform','full_5x5_window']
    hydronodes=np.column_stack([a[selected] for a in [rx,ry,rlon,rlat,rnative,rcop,d50,rbarrier,rprotected,fullwindow]])
    arrays=dict(nodes=nodes,hydronodes=hydronodes,profile_35_5=profiles[0],profile_34_5=profiles[1],profile_33_5=profiles[2],
                NE50_curve=curves['NE50'],NE10_curve=curves['NE10'],
                documented_water_cells=np.column_stack((rx[navwater],ry[navwater])))
    columns={'nodes':node_columns,'hydronodes':hydro_columns,'profile':['longitude','latitude','native_bilinear_signed_metres','Copernicus_DSM_metres'],
             'curves':['projected_x_metres','projected_y_metres']}
    return report,arrays,columns


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();out=a.output.resolve()
    if out.exists() and any(out.iterdir()):raise ValueError('Use a new empty output directory; preserve earlier evidence')
    report,arrays,columns=measure(a.baseline.resolve())
    out.mkdir(parents=True,exist_ok=True)
    write_json(out/'BENCHMARK.json',report);write_json(out/'COLUMNS.json',columns)
    for name,data in arrays.items():np.save(out/(name+'.npy'),data,allow_pickle=False)
    write_json(out/'OUTPUTS.json',{p.name:identity(p) for p in sorted(out.iterdir()) if p.is_file()})
    print(json.dumps({'status':report['status'],'checks':report['checks'],'bounds':report['bounds']}))
    if report['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()
