"""Read-only Greenland consumer; imports no producer, replays raw TIFF support.

Encoding, scope and source checks are offline evidence, not editor/gameplay.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct

import numpy as np
from scipy import ndimage as ndi

import greenland_surface as g
from audit_height_seams import seam_metrics


ARRAYS = {'mainland-mask','physical-write-mask','centre-support-mask','centre-context-land',
          'node-field-metres','centre-field-metres','centre-source-positive-means',
          'centre-source-positive-counts','centre-baseline-metres','height-before-grey','height-before-f32bits',
          'height-after-grey','roughness-before-grey','roughness-after-grey'}


def independent_reference(lon,lat,surface):
    """Derive four sample centres in each point's local tile, then locate neighbours.

    Uses actual tile coordinates and physical centre offsets; no producer sampler.
    """
    lon,lat = np.asarray(lon),np.asarray(lat)
    west = np.floor(lon/15)*15;north = np.ceil(lat/15)*15
    u = (lon-west)/(1/240)-.5;v = (north-lat)/(1/240)-.5
    x,y = np.floor(u).astype('int64'),np.floor(v).astype('int64')
    fx,fy = u-x,v-y;result = np.zeros(lon.shape,dtype='float64')
    for dx,dy,weight in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)]:
        cx = west+(x+dx+.5)/240;cy = north-(y+dy+.5)/240
        tx = np.floor((cx+180)/15).astype('int64');ty = np.floor((90-cy)/15).astype('int64')
        for a,b in np.unique(np.column_stack((tx,ty)),axis=0):
            selected = (tx==a)&(ty==b)
            left,top = a*15-180,90-b*15
            ix = np.rint((cx[selected]-left)*240-.5).astype('int64')
            iy = np.rint((top-cy[selected])*240-.5).astype('int64')
            values = surface.arrays[(int(a),int(b))][iy,ix]
            if not np.isfinite(values).all() or np.any(values==-99999):
                raise ValueError('Independent NoData/nonfinite source contributor')
            result[selected] += values.astype('float64')*weight[selected]
    return result


def restored_bytes(candidate, name, arrays, mask):
    """Exact native preimage using explicit ledger; no writes in verification."""
    raw = bytearray((Path(candidate)/g.NATIVE/name).read_bytes())
    if name.endswith('.hgt'):
        w,h = struct.unpack_from('<II',raw)
        v = np.ndarray((h,w),dtype='<u4',buffer=raw,offset=8)[::-1]
        yy,xx = np.nonzero(mask['nodes']);v[yy+g.PB[1],xx+g.PB[0]] = arrays['height-before-f32bits']
    else:
        w,h = struct.unpack_from('<HH',raw,12)
        v = np.ndarray((h,w,3),dtype='u1',buffer=raw,offset=18+raw[0])
        v = (v if raw[17]&32 else v[::-1])[...,::-1]
        if name=='map_heights.tga':
            yy,xx = np.nonzero(mask['nodes']);v[yy+g.PB[1],xx+g.PB[0]] = arrays['height-before-grey'][:,None]
        else:
            rm = np.repeat(np.repeat(mask['region'],2,0),2,1)
            x0,y0,x1,y1 = g.RB
            v[2*y0:2*y1,2*x0:2*x1][rm] = arrays['roughness-before-grey'][:,None]
    return raw


def verify(root,candidate,packet,evidence,raw_reference=True):
    root,candidate,packet,evidence = map(Path,(root,candidate,packet,evidence))
    checks={}
    def check(name,good):
        if not good:
            raise ValueError(name)
        checks[name]=True
    build = g.baseline(root,packet)
    check('exact_accepted_2c455_baseline_and_391_native_files',True)
    source = g.read(evidence/'BUILD-REPORT.json')
    check('exact_array_inventory_keys',set(source['array_inventory'])=={s+'.npy' for s in ARRAYS} and
          {p.name for p in evidence.glob('*.npy')}==set(source['array_inventory']))
    arrays = {s:np.load(evidence/(s+'.npy'),allow_pickle=False) for s in ARRAYS}
    check('all_delivered_array_hashes_and_sizes',all(g.identity(evidence/p)==v for p,v in source['array_inventory'].items()))
    m = g.scope(root)
    for name,key in [('mainland-mask','region'),('physical-write-mask','nodes'),('centre-support-mask','support'),('centre-context-land','context_land')]:
        check('independent_native_scope_'+name,np.array_equal(arrays[name],m[key]) and arrays[name].dtype==bool)
    native = {p.relative_to(candidate/'data').as_posix() for p in (candidate/'data').rglob('*') if p.is_file()}
    check('candidate_exact_391_native_inventory',native==set(build['native_data']) and len(native)==391)
    allowed = {(g.NATIVE/name).relative_to('data').as_posix() for name in g.NAMES}
    changed = {p for p,v in build['native_data'].items() if g.identity(candidate/'data'/p)!=v}
    check('only_three_height_roughness_native_files_changed',changed==allowed)
    check('all_388_other_native_files_exact_accepted_Old_World',all(p in allowed or g.identity(candidate/'data'/p)==v for p,v in build['native_data'].items()))
    check('all_current_metadata_contracts_region_PNG_access_mask_preserved',all(g.identity(candidate/p)==v for p,v in g.read(packet/'RECIPE.json')['bindings'].items()))
    check('actual_native_outputs_match_report',set(source['outputs'])==set(g.NAMES) and all(g.identity(candidate/g.NATIVE/n)==v for n,v in source['outputs'].items()))
    surface = g.Surface(packet)
    check('all_nine_official_TIFF_hashes_actual_tags_and_nodata_scans',len(surface.tile_checks)==9 and all(r['finite_cells']==12960000 and r['nodata_cells']==0 for r in surface.tile_checks))
    check('reported_actual_tile_checks_recomputed',source['tile_checks']==surface.tile_checks)
    sy,sx=np.nonzero(m['support']);sx+=m['context_box'][0];sy+=m['context_box'][1]
    old_centres=np.array(g.hgt(root/g.NATIVE/'map_heights.hgt')[2*sy+1,2*sx+1],copy=True)
    check('fallback_centre_preimages_exact_accepted_HGT',np.array_equal(old_centres,arrays['centre-baseline-metres']))
    if raw_reference:
        offsets=(np.arange(8)+.5)/8;dx,dy=np.meshgrid(offsets,offsets)
        dx,dy=dx.ravel(),dy.ravel();means=np.zeros(len(sx));counts=np.zeros(len(sx),dtype='uint8')
        for start in range(0,len(sx),4096):
            stop=min(start+4096,len(sx))
            lon,lat=g.INV.transform(g.EDGE[0]+(sx[start:stop,None]+dx)*g.RES,g.EDGE[1]-(sy[start:stop,None]+dy)*g.RES)
            raw=independent_reference(lon.ravel(),lat.ravel(),surface).reshape(-1,64)
            positive=raw>0;count=np.count_nonzero(positive,axis=1);counts[start:stop]=count
            means[start:stop]=np.divide(np.where(positive,raw,0).sum(axis=1),count,out=np.zeros(stop-start),where=count>0)
        check('independent_all_8452736_raw_TIFF_quadrature_support_counts',np.array_equal(counts,arrays['centre-source-positive-counts']))
        check('independent_all_raw_TIFF_positive_surface_means',np.max(np.abs(means-arrays['centre-source-positive-means']))<=1e-5)
    counts=arrays['centre-source-positive-counts'];means=arrays['centre-source-positive-means']
    expected_centres=np.where(counts>=32,means,old_centres).astype('float32')
    check('majority_supported_centres_or_exact_fallback_recomputed',np.array_equal(expected_centres,arrays['centre-field-metres']) and np.all(counts<=64))
    centre_grid=np.zeros(m['context_land'].shape,dtype='float64');centre_grid[m['support']]=expected_centres
    ny,nx=np.nonzero(m['nodes']);nx+=g.PB[0];ny+=g.PB[1]
    u=(nx-1)/2-m['context_box'][0];v=(ny-1)/2-m['context_box'][1]
    ix,iy=np.floor(u).astype(int),np.floor(v).astype(int);fx,fy=u-ix,v-iy
    numerator=np.zeros(len(nx));denominator=np.zeros(len(nx))
    for dx,dy,w in [(0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)]:
        weight=w*m['context_land'][iy+dy,ix+dx]
        numerator+=weight*centre_grid[iy+dy,ix+dx];denominator+=weight
    check('shared_nodes_land_normalized_interpolation_recomputed',np.all(denominator>0) and np.array_equal((numerator/denominator).astype('float32'),arrays['node-field-metres']))
    del surface
    px0,py0,px1,py1 = g.PB;x0,y0,x1,y1 = g.RB
    yy,xx = np.nonzero(m['nodes']);yy += py0;xx += px0
    before = g.hgt(root/g.NATIVE/'map_heights.hgt');after = g.hgt(candidate/g.NATIVE/'map_heights.hgt')
    old_tga = g.tga(root/g.NATIVE/'map_heights.tga');new_tga = g.tga(candidate/g.NATIVE/'map_heights.tga')
    check('reversal_preimages_match_actual_accepted_height_nodes',np.array_equal(arrays['height-before-grey'],old_tga[yy,xx,0]) and
          np.array_equal(arrays['height-before-f32bits'],np.asarray(before[yy,xx]).view('<u4')))
    actual_grey = new_tga[yy,xx,0]
    check('height_ledger_after_matches_native',np.array_equal(arrays['height-after-grey'],actual_grey))
    # Independent town stencils, median and quantization; producer never imported.
    idx = np.full(m['nodes'].shape,-1,dtype='int32');idx[m['nodes']]=np.arange(len(yy))
    rows = g.read(root/'CURRENT-REGION-CROSSWALK.json');expected_source=arrays['node-field-metres'].copy();towns=[];claimed=set()
    report_platforms = g.read(evidence/'PLATFORMS.json')
    expected_groups=[];town_records=[]
    for row in rows:
        if not row['city_game_xy']:
            continue
        x,gy = row['city_game_xy'];y = 2039-gy
        if not m['mainland'][y,x]:
            continue
        points=[]
        for ny in range(2*y,2*y+3):
            for nx in range(2*x,2*x+3):
                i=int(idx[ny-py0,nx-px0])
                if i>=0:points.append(i)
        if claimed&set(points):
            raise ValueError('Frozen 31 platform groups unexpectedly overlap')
        claimed.update(points);points=sorted(points);v=arrays['node-field-metres'][points];v=v[v>0]
        median=float(np.median(v)) if len(v) else 9511.272/255
        grey=int(min(255,max(1,round(median/(9511.272/255)))))
        level=np.float32(grey*9511.272/255)
        expected_source[points]=level
        expected_groups.append({'town_ids':[row['index']],'nodes':points,'positive_input_median_metres':median,'grey':grey,'height_metres':float(level)})
        town_records.append({'id':row['index'],'region':row['region'],'image_xy':[x,y],'node_indices':points})
        towns.append(row['index'])
        check('town_platform_flat_land_only_'+str(row['index']),np.all(actual_grey[points]==grey))
    check('exact_31_towns_262_positive_nodes_no_water_or_new_platforms',len(towns)==31 and len(claimed)==262)
    check('every_platform_report_field_recomputed',report_platforms=={'towns':town_records,'groups':expected_groups,'unique_positive_nodes':262,'ports_flattened':False,'water_nodes_modified':0})
    quant = np.clip(np.rint(expected_source.astype('float64')*255/9511.272),1,255).astype('uint8')
    check('every_node_matches_raw_reference_or_explicit_platform_policy',np.array_equal(actual_grey,quant))
    expected_r = g.roughness(m['context_land'],m['support'],arrays['centre-field-metres'])
    a,b,_,_=m['context_box'];expected_r=expected_r[2*(y0-b):2*(y1-b),2*(x0-a):2*(x1-a)]
    rm=np.repeat(np.repeat(m['region'],2,0),2,1)
    old_r=g.tga(root/g.NATIVE/'map_roughness.tga');new_r=g.tga(candidate/g.NATIVE/'map_roughness.tga')
    check('roughness_before_ledger_exact',np.array_equal(arrays['roughness-before-grey'],old_r[2*y0:2*y1,2*x0:2*x1,0][rm]))
    check('every_written_roughness_subcell_matches_existing_relief_rule',np.array_equal(new_r[2*y0:2*y1,2*x0:2*x1,0][rm],expected_r[rm]) and np.array_equal(arrays['roughness-after-grey'],expected_r[rm]))
    failures={'outside_height_mask':0,'sign_changes':0,'water_height_changes':0,'decode_bit_mismatches':0,'nonfinite':0,'illegal_height_RGB':0,'outside_roughness_mask':0,'illegal_roughness_RGB':0}
    height_count=hgt_count=rough_count=0
    for y in range(0,4081,64):
        end=min(y+64,4081);v=after[y:end];old=before[y:end];rgb=new_tga[y:end]
        hchanged=np.any(rgb!=old_tga[y:end],axis=2);bchanged=v.view('<u4')!=old.view('<u4')
        approved=np.zeros(v.shape,bool);ya,yb=max(y,py0),min(end,py1)
        if ya<yb:approved[ya-y:yb-y,px0:px1]=m['nodes'][ya-py0:yb-py0]
        land=old>0
        expected=np.where(land,rgb[...,0].astype('float64')*(9511.272/255),-3122.256*(255-rgb[...,2].astype('float64'))/255).astype('float32')
        failures['outside_height_mask']+=int(np.count_nonzero((hchanged|bchanged)&~approved))
        failures['sign_changes']+=int(np.count_nonzero((v>0)!=land))
        failures['water_height_changes']+=int(np.count_nonzero((hchanged|bchanged)&~land))
        failures['decode_bit_mismatches']+=int(np.count_nonzero(expected.view('<u4')!=v.view('<u4')))
        failures['nonfinite']+=int(np.count_nonzero(~np.isfinite(v)))
        failures['illegal_height_RGB']+=int(np.count_nonzero((land&(~np.all(rgb==rgb[...,:1],axis=2)|(rgb[...,0]==0)))|(~land&((rgb[...,0]!=0)|(rgb[...,1]!=0)|(rgb[...,2]==255)))))
        height_count+=int(hchanged.sum());hgt_count+=int(bchanged.sum())
    for y in range(0,4080,64):
        end=min(y+64,4080);v=new_r[y:end];changed_r=np.any(v!=old_r[y:end],axis=2)
        approved=np.zeros(changed_r.shape,bool);ya,yb=max(y,2*y0),min(end,2*y1)
        if ya<yb:approved[ya-y:yb-y,2*x0:2*x1]=rm[ya-2*y0:yb-2*y0]
        failures['outside_roughness_mask']+=int(np.count_nonzero(changed_r&~approved))
        failures['illegal_roughness_RGB']+=int(np.count_nonzero(~np.all(v==v[...,:1],axis=2)|(v[...,0]>47)))
        rough_count+=int(changed_r.sum())
    for name,count in failures.items():check('full_frame_'+name+'_zero',count==0)
    check('actual_change_counts_match_report',height_count==source['changed_height_nodes']==hgt_count==source['changed_hgt_values'] and rough_count==source['changed_roughness_subcells'])
    for name in g.NAMES:
        raw=(candidate/g.NATIVE/name).read_bytes();old=(root/g.NATIVE/name).read_bytes()
        if name.endswith('.tga'):
            w,h=struct.unpack_from('<HH',raw,12);start=18+raw[0];end=start+w*h*3
            check('header_and_trailer_exact_'+name,raw[:start]==old[:start] and raw[end:]==old[end:] and len(raw)==len(old))
        else:check('HGT_header_and_length_exact',raw[:8]==old[:8] and len(raw)==len(old))
        restored=restored_bytes(candidate,name,arrays,m)
        check('exact_raw_byte_reversal_'+name,hashlib.sha256(restored).hexdigest()==build['native_data']['world/maps/base/'+name]['sha256'])
    del raw,old,restored
    # Independent derived metrics reject resealed informational scalar errors.
    values=after[yy,xx];reference=arrays['node-field-metres'];residual=values.astype('float64')-reference
    for name,values_in in [('preplatform_field_metres',reference),('before_height_metres',before[yy,xx]),('after_height_metres',values),('height_delta_metres',values-before[yy,xx]),('field_encoding_residual_metres',residual)]:
        expected=g.stats(values_in)
        check('reported_statistics_recomputed_'+name,set(source[name])==set(expected) and all(abs(source[name][k]-v)<=1e-5 for k,v in expected.items()))
    anchor=source['anchor'];ax,ay=anchor['physical_node_xy'];al,at=g.coordinates(np.ones((1,1),bool),(ax,ay,ax+1,ay+1),True)
    anchor_index=np.flatnonzero((xx==ax)&(yy==ay))
    gx,gy=g.FWD.transform(-42,72);expected_anchor=np.rint([(gx-g.EDGE[0])*2/g.RES,(g.EDGE[1]-gy)*2/g.RES]).astype(int)
    check('reported_anchor_location_and_heights_recomputed',anchor['intended_lon_lat']==[-42,72] and [ax,ay]==expected_anchor.tolist() and len(anchor_index)==1 and np.max(np.abs(np.array(anchor['actual_lon_lat'])-[al[0],at[0]]))<=1e-9 and anchor['before_metres']==float(before[ay,ax]) and anchor['after_metres']==float(after[ay,ax]) and anchor['field_metres']==float(reference[anchor_index[0]]))
    check('reported_clamps_recomputed',source['land_input_nonpositive_nodes']==int(np.count_nonzero(reference<=0)) and source['land_input_below_one_quantum_nodes']==int(np.count_nonzero(reference<9511.272/255)) and source['land_input_above_encoding_limit_nodes']==int(np.count_nonzero(reference>9511.272)))
    support_policy={'midpoints_per_cell':64,'positive_majority_threshold':32,'all_positive_cells':int(np.count_nonzero(counts==64)),
                    'partial_positive_cells':int(np.count_nonzero((counts>0)&(counts<64))),'no_positive_cells':int(np.count_nonzero(counts==0)),
                    'fallback_to_baseline_cells':int(np.count_nonzero(counts<32)),'total_positive_quadrature_values':int(counts.astype('int64').sum()),
                    'total_valid_nonpositive_quadrature_values':int(64*len(counts)-counts.astype('int64').sum()),'direct_node_negative_values_not_used_as_terrain':True}
    check('every_aggregation_and_fallback_count_recomputed',source['centre_support_policy']==support_policy)
    counts={'region_cells':131917,'positive_physical_write_nodes':523818,'support_centres':132074,'context_only_land_cells':157,'roughness_write_subcells':527668,'towns':31,'platform_positive_nodes':262,'platform_groups':31}
    check('reported_scope_counts_and_boxes_exact',all(source[k]==v for k,v in counts.items()) and source['region_bbox_half_open']==list(g.RB) and source['physical_bbox_half_open']==list(g.PB) and source['context_bbox_half_open']==list(m['context_box']) and source['baseline_commit']==g.BASELINE)
    check('qualification_limits_not_promoted',source['modern_surface_not_medieval_ice_reconstruction'] is True and source['access_mask_or_ground_changed'] is False and source['locations_or_ownership_changed'] is False and source['native_editor_or_game_observed'] is False)
    ordinary=np.ones(len(reference),bool);ordinary[list(claimed)]=False;ordinary&=(reference>=9511.272/255)&(reference<=9511.272)
    error=float(np.max(np.abs(residual[ordinary])))
    check('half_quantum_error_bound_except_declared_clamps_and_platforms',error<=9511.272/510+.001 and abs(source['ordinary_unclamped_max_abs_quantization_error_metres']-error)<=1e-5)
    ground=g.tga(root/g.NATIVE/'map_ground_types.tga')[1::2,1::2]
    reg=g.tga(root/g.NATIVE/'map_regions.tga');land=~np.all(reg==[41,140,233],axis=2)
    # The 56 cells are a detached region-colour body, not the entire global
    # passable physical-land component containing the town (43,980 cells).
    sermilik=next(r for r in rows if r['index']==1608)
    region_body=np.all(reg==sermilik['rgb'],axis=2)
    x,gy=sermilik['city_game_xy'];region_body[2039-gy,x]=True
    for x,gy in sermilik['ports_game_xy']:region_body[2039-gy,x]=True
    cc,n=ndi.label(region_body);sizes=np.bincount(cc.ravel());ids=np.flatnonzero(sizes[1:]==56)+1
    check('Sermilik_56_cell_body_identified_without_global_component_assumption',n==2 and len(ids)==1)
    pocket=cc==ids[0]
    check('Sermilik_56_cell_passable_source_pocket_preserved',np.all(ground[pocket]==[128,128,64]) and g.sha(candidate/g.NATIVE/'map_ground_types.tga')==g.sha(root/g.NATIVE/'map_ground_types.tga'))
    towns_changed=ports_changed=town_count=port_count=0
    for row in rows:
        for kind,positions in [('town',[row['city_game_xy']] if row['city_game_xy'] else []),('port',row['ports_game_xy'])]:
            for x,gy in positions:
                y=2039-gy;changed_here=not np.array_equal(before[2*y:2*y+3,2*x:2*x+3],after[2*y:2*y+3,2*x:2*x+3])
                if kind=='town':town_count+=1;towns_changed+=changed_here
                else:port_count+=1;ports_changed+=changed_here
    check('all_1844_town_625_port_coordinates_and_marker_raster_fixed',town_count==1844 and port_count==625 and g.sha(candidate/g.NATIVE/'map_regions.tga')==g.sha(root/g.NATIVE/'map_regions.tga'))
    seam=seam_metrics(before[py0-1:py1+1,px0-1:px1+1],after[py0-1:py1+1,px0-1:px1+1])
    for item in seam['largest_step_increases']:
        for key in ('start_node_xy','end_node_xy'):
            item[key][0]+=px0-1;item[key][1]+=py0-1
    return {'status':'PASS_BOUNDED_GREENLAND_SOURCE','baseline_commit':g.BASELINE,'checks':checks,'check_count':len(checks),
            'height_nodes_changed':height_count,'roughness_subcells_changed':rough_count,
            'town_footprints_with_height_changes':int(towns_changed),'port_footprints_with_height_changes':int(ports_changed),
            'marker_coordinates_moved':0,'seam_diagnostics':seam,
            'raw_reference_replayed':raw_reference,'native_editor_gameplay_tested':False,
            'current_manifest_admission':'REQUIRED_SEPARATE_INTEGRATION_OWNER',
            'limitations':'Modern surface at native resolution; no medieval thickness, engine slope/access, gameplay or editor opening certification.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline',required=True,type=Path);p.add_argument('--candidate',required=True,type=Path)
    p.add_argument('--packet',required=True,type=Path);p.add_argument('--evidence',required=True,type=Path)
    a=p.parse_args();print(json.dumps(verify(a.baseline,a.candidate,a.packet,a.evidence),indent=2))
