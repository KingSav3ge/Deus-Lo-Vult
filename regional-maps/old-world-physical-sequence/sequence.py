"""Build ordered Old World native candidates from an exact baseline and parent.

Each incremental delta reverses to its named parent. Each cumulative packet
starts from the original baseline and already includes every earlier increment.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V1 = ROOT/'regional-maps/old-world-physical-v1'
_spec = importlib.util.spec_from_file_location('alpine_frozen',V1/'candidate.py')
c = importlib.util.module_from_spec(_spec);_spec.loader.exec_module(c)
BASE = c.BASE
CHANGED = c.CHANGED


def load(source,parent,specpath):
    _,build=c.metadata(source)
    spec=json.loads(specpath.read_text())
    if 'coverage_recipe' in spec:
        raise ValueError('Coastal guard exception is held; preserve the two fixed shore-land bands')
    if spec['baseline_build_sha256']!=c.sha(source/'CURRENT-BUILD.json'):
        raise ValueError('Wrong published source baseline')
    if spec['parent_candidate_manifest_sha256']!=c.sha(parent/'CANDIDATE.json'):
        raise ValueError('Wrong parent candidate; cumulative packets cannot be stacked blindly')
    manifest=json.loads((parent/'CANDIDATE.json').read_text())
    if manifest.get('kind')=='FEATURE_OVERLAY_SOURCE_CANDIDATE':
        raise ValueError('Feature overlays are not terrain-sequence parents; use their exact terrain control')
    if manifest.get('source_quality_exclusions') or manifest.get('kind') in ('SOURCE_QUALITY_WITHHOLD_CANDIDATE','COMBINED_SOURCE_QUALITY_FEATURE_CANDIDATE'):
        raise ValueError('Source-quality controls require exclusion-aware recipes; do not reintroduce held fine-source pixels')
    if any('coverage_recipe' in row for row in manifest.get('refinement_chain',[])):
        raise ValueError('Held coastal exception cannot be inherited; use the six-area terrain control')
    expected=dict(build['native_data'])
    for name,item in manifest['maps'].items():
        expected['world/maps/base/'+name]={'bytes':item['bytes'],'sha256':item['after_sha256']}
    actual={p.relative_to(parent/'data').as_posix():{'bytes':p.stat().st_size,'sha256':c.sha(p)}
            for p in (parent/'data').rglob('*') if p.is_file()}
    if actual!=expected:
        raise ValueError('Parent native bytes do not match its exact receipt')
    sample=specpath.parent/'dem.npz'
    if c.sha(sample)!=spec['sample_array_sha256']:
        raise ValueError('Source sample arrays changed')
    if 'refinement_chain' in manifest:
        chain=manifest['refinement_chain']
    else:
        frozen=json.loads((V1/'inputs/sources.json').read_text())
        chain=[{'id':'01-alps','title':'Alps','scope':frozen['geographic_scope_degrees'],
            'apron':frozen['geographic_apron_degrees'],'box':manifest['physical_node_box_half_open'],
            'delta_path':'regional-maps/old-world-physical-v1/evidence/native-delta.npz',
            'delta_sha256':manifest['native_delta_sha256'],'maps':manifest['maps']}]
    if chain[-1]['id']!=spec['parent_candidate_id'] or len(chain)+1!=spec['index']:
        raise ValueError('Sequence ID or index differs from named parent')
    return spec,build,manifest,chain


def union_weights(lon,lat,land,protected,scopes):
    result=np.zeros(land.shape,dtype='float32')
    for scope,apron in scopes:
        result=np.maximum(result,c.weights(lon,lat,land,protected,scope,apron))
    return result


def protected_recipe(source,parent,specpath):
    spec,build,parent_receipt,chain=load(source,parent,specpath)
    with np.load(specpath.parent/'dem.npz',allow_pickle=False) as arrays:
        box=arrays['box'].tolist();coarse,fine,check=(arrays[k] for k in ('z5','z7','z8'))
    x1,y1,x2,y2=box
    if (box!=spec['physical_node_box_half_open'] or any(v%2 for v in box)
            or any(a.shape!=(y2-y1,x2-x1) or not np.isfinite(a).all() for a in (coarse,fine,check))):
        raise ValueError('Wrong source grid')
    config=json.loads((V1/'inputs/projection.json').read_text())
    lon,lat=c.coordinates(config,box)
    full=c.rgb(parent/BASE/'map_heights.tga');before=full[y1:y2,x1:x2].copy()
    heights,land=c.decode(before,-3122.256,9511.272)
    regions=c.rgb(parent/BASE/'map_regions.tga');protected=c.protection(regions,land,box)
    previous=union_weights(lon,lat,land,protected,[(row['scope'],row['apron']) for row in chain])
    new=c.weights(lon,lat,land,protected,spec['geographic_scope_degrees'],spec['geographic_apron_degrees'])
    selected=new>previous
    if any(edge.any() for edge in (selected[:8],selected[-8:],selected[:,:8],selected[:,-8:])):
        raise ValueError('New source window needs a larger guard')
    combined=np.maximum(previous,new)
    raw_before=coarse+previous*(fine-coarse)
    raw_after=coarse+combined*(fine-coarse)
    grey=np.clip(np.rint(raw_after.astype('float64')*255/9511.272),1,255).astype('uint8')
    after=before.copy();after[selected]=grey[selected,None]
    encoded,new_land=c.decode(after,-3122.256,9511.272)
    assert np.array_equal(land,new_land)
    assert np.array_equal(before[protected|~land],after[protected|~land])
    full[y1:y2,x1:x2]=after
    rough_full=c.rgb(parent/BASE/'map_roughness.tga');rough_before=rough_full[y1:y2,x1:x2].copy()
    baseline_rough=c.rgb(source/BASE/'map_roughness.tga')[y1:y2,x1:x2]
    expected_parent=baseline_rough.copy()
    prior_model=c.roughness(raw_before[1::2,1::2],land[1::2,1::2])
    expected_parent[previous>0]=prior_model[previous>0,None]
    affected=ndi.binary_dilation(selected,iterations=6)&(combined>0)
    affected[:8]=False;affected[-8:]=False;affected[:,:8]=False;affected[:,-8:]=False
    if not np.array_equal(expected_parent[affected],rough_before[affected]):
        raise ValueError('Parent roughness cannot be reproduced in the affected area')
    after_model=c.roughness(raw_after[1::2,1::2],land[1::2,1::2])
    rough_after=rough_before.copy();rough_after[affected]=after_model[affected,None]
    rough_full[y1:y2,x1:x2]=rough_after
    interior=(new==1)&(new>previous)&land
    quality=c.metrics(heights,encoded,check,interior)
    if quality['samples']==0 or quality['after']['mean_absolute_metres']>=quality['before']['mean_absolute_metres']*.5:
        raise ValueError('New interior fails the held-out improvement gate')
    return dict(spec=spec,build=build,chain=chain,parent_receipt=parent_receipt,box=box,
        heights=full,roughness=rough_full,before=before,after=after,rough_before=rough_before,
        rough_after=rough_after,land=land,protected=protected,weight=new,previous_weight=previous,
        selected=selected,check=check,quality=quality,minimum=-3122.256,maximum=9511.272)


def geography_review(parent,specpath):
    """Check geography before generating the new height/roughness layer."""
    sys.path.insert(0,str(ROOT/'tools'))
    from audit_physical_refinement import audit
    physical=audit(parent)
    spec=json.loads(specpath.read_text());x1,y1,x2,y2=spec['physical_node_box_half_open']
    regions=c.rgb(parent/BASE/'map_regions.tga');land=~np.all(regions==[41,140,233],axis=2)
    features=c.rgb(parent/BASE/'map_features.tga');bridges=np.all(features==[0,255,0],axis=2)
    config=json.loads((V1/'inputs/projection.json').read_text())
    from pyproj import Proj
    projection=Proj(config['proj_string']);x0,y0=config['projected_top_left_edge'];resolution=config['metres_per_projected_pixel']
    points=[]
    sentinels=spec.get('geography_sentinels',[
        ['Bay of Biscay',-3.,45.,False],['Gulf of Lions',4.,42.,False],
        ['Madrid mainland',-3.7,40.4,True],['Paris mainland',2.35,48.85,True],['Andorra massif',1.52,42.5,True]])
    for name,lon,lat,expected in sentinels:
        x,y=projection(lon,lat);ix=int(np.floor((x-x0)/resolution));iy=int(np.floor((y0-y)/resolution))
        points.append({'name':name,'lon_lat':[lon,lat],'image_xy':[ix,iy],
                       'expected_land':expected,'actual_land':bool(land[iy,ix]),'pass':bool(land[iy,ix])==expected})
    bodies,_=ndi.label(land|bridges)
    mainland=[p for p in points if p['expected_land'] and p['name'] in spec.get('mainland_sentinels',[q['name'] for q in points])]
    labels=[int(bodies[p['image_xy'][1],p['image_xy'][0]]) for p in mainland]
    reference=np.asarray(c.Image.open(parent/'validation/map-refinement-v1/reference-land-with-lakes.png'))==255
    sl=(slice(y1//2,y2//2),slice(x1//2,x2//2))
    checks={'existing_16_physical_checks_pass_before_elevation':physical['status']=='PASS',
        'reference_land_water_sentinels_match':all(p['pass'] for p in points),
        spec.get('connectivity_check_name','Iberia_Andorra_and_France_connected_on_land_or_existing_crossings'):len(set(labels))==1 and labels[0]!=0}
    result={'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'points':points,
        'reference_land_to_authored_water_cells_in_window':int((reference[sl]&~land[sl]).sum()),
        'reference_water_to_retained_land_cells_in_window':int((~reference[sl]&land[sl]).sum()),
        'coastline_disposition':'Unchanged: no verified coastline defect found in this bounded pass. Current geography is the pinned generalized Natural Earth land/lake source with declared gameplay water cuts and retained marker carriers. Land-water sentinels, shared-node signs and mainland/crossing connectivity pass. This does not certify every local or medieval shoreline.',
        'native_runtime_tested':False}
    if result['status']!='PASS':raise ValueError('Geography gate failed: '+json.dumps(result))
    return result


def build(source,parent,specpath,output,evidence):
    source,parent,output=source.resolve(),parent.resolve(),output.resolve()
    if output.exists() or source in output.parents or parent in output.parents:
        raise ValueError('Use a new external candidate output; existing source is never overwritten')
    geo=geography_review(parent,specpath)
    r=protected_recipe(source,parent,specpath)
    output.mkdir(parents=True)
    shutil.copytree(parent/'data',output/'data');shutil.copytree(parent/'validation',output/'validation')
    for name in ('CURRENT-BUILD.json','CURRENT-REGION-CROSSWALK.json','REGION-COUNT-CONTRACT.json',
                 'PHYSICAL-ACCESS-CONTRACT.json','map_regions.native.png'):
        shutil.copyfile(parent/name,output/name)
    (output/BASE/'map_heights.tga').write_bytes(c.tga_bytes(r['heights']))
    (output/BASE/'map_roughness.tga').write_bytes(c.tga_bytes(r['roughness']))
    c.write_hgt_patch(parent/BASE/'map_heights.hgt',output/BASE/'map_heights.hgt',r['after'],r['box'],r['minimum'],r['maximum'])
    evidence.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(evidence/'native-delta.npz',box=np.array(r['box']),height_before=r['before'],
        height_after=r['after'],roughness_before=r['rough_before'],roughness_after=r['rough_after'])
    maps={name:{'before_sha256':c.sha(source/BASE/name),'parent_sha256':c.sha(parent/BASE/name),
        'after_sha256':c.sha(output/BASE/name),'bytes':(output/BASE/name).stat().st_size} for name in CHANGED}
    entry={'id':r['spec']['id'],'title':r['spec']['title'],'scope':r['spec']['geographic_scope_degrees'],
        'apron':r['spec']['geographic_apron_degrees'],'box':r['box'],
        'delta_path':(evidence/'native-delta.npz').relative_to(ROOT).as_posix(),
        'delta_sha256':c.sha(evidence/'native-delta.npz'),
        'maps':{name:{'before_sha256':v['parent_sha256'],'after_sha256':v['after_sha256'],'bytes':v['bytes']} for name,v in maps.items()}}
    manifest={'status':'UNPROMOTED_CUMULATIVE_NATIVE_SOURCE_CANDIDATE','format_version':2,
        'id':r['spec']['id'],'index':r['spec']['index'],'title':r['spec']['title'],
        'baseline_commit':r['spec']['baseline_commit'],'baseline_edition':r['spec']['baseline_edition'],
        'baseline_build_sha256':r['spec']['baseline_build_sha256'],
        'parent_delivery_commit':r['spec']['parent_delivery_commit'],
        'parent_candidate_manifest_sha256':c.sha(parent/'CANDIDATE.json'),
        'source_receipt_sha256':c.sha(specpath),'maps':maps,'refinement_chain':r['chain']+[entry],
        'increment_height_RGB_pixels_changed':int(np.any(r['before']!=r['after'],axis=2).sum()),
        'increment_roughness_RGB_pixels_changed':int(np.any(r['rough_before']!=r['rough_after'],axis=2).sum()),
        'held_out_zoom8_new_interior':r['quality'],'all_other_388_native_files_exact':True,
        'packet_application':'Cumulative packet starts only from pinned main 6142260 and already includes Alps. Incremental delta starts only from the named parent. Never stack full-raster packets.',
        'published_tree_unchanged':True,'native_runtime_tested':False,
        'cache_plan':'Preserve the original runtime control. Promote only in a separately identified combined source; refresh manifests and chained receipts, validate its package and fresh extraction, then rebuild a separate test cache and run editor/movement/ports/crossings/campaign/battle/end-turn/save-reload gates.'}
    c.dump(output/'CANDIDATE.json',manifest);c.dump(evidence/'CANDIDATE.json',manifest)
    c.dump(evidence/'geography-before-elevation.json',geo)
    render(r,evidence)
    return manifest


def render(r,evidence):
    before,land=c.decode(r['before'],r['minimum'],r['maximum'])
    after,_=c.decode(r['after'],r['minimum'],r['maximum'])
    colours=np.array([[143,181,122],[180,197,134],[202,187,145],
                      [174,149,126],[174,169,160],[245,245,243]])
    stops=[0,400,1000,2200,3300,4800]
    width=1260;height=round(before.shape[0]*width/before.shape[1]);panels=[]
    for key,label,values in [('before','named parent',before),('after','cumulative candidate',after)]:
        dy,dx=np.gradient(values/(5146.083829366276/2))
        normals=np.stack([-dx*2,-dy*2,np.ones_like(dx)],axis=-1)
        normals/=np.linalg.norm(normals,axis=-1,keepdims=True)
        light=.65+.4*np.clip(normals@np.array([-.5,-.5,.70710678]),0,1)
        colour=np.stack([np.interp(values,stops,colours[:,i]) for i in range(3)],axis=-1)*light[...,None]
        colour[~land]=(44,95,139)
        picture=Image.fromarray(np.clip(colour,0,255).astype('uint8')).resize((width,height))
        canvas=Image.new('RGB',(width,height+50),(244,243,238));canvas.paste(picture,(0,50))
        ImageDraw.Draw(canvas).text((18,15),f'{r["spec"]["title"]}: {key.upper()} - {label} | same colours, 2x hillshade, preserved map aspect',fill=(30,35,40))
        canvas.save(evidence/f'{r["spec"]["id"]}-{key}.png');panels.append(canvas)
    combined=Image.new('RGB',(width,2*(height+50)));combined.paste(panels[0]);combined.paste(panels[1],(0,height+50))
    combined.save(evidence/f'{r["spec"]["id"]}-comparison.png')
    delta=after-before;scale=np.clip(np.abs(delta)/800,0,1)
    picture=np.full((*delta.shape,3),240.,dtype='float64')
    for sign,colour in [(delta>0,[191,55,46]),(delta<0,[41,102,181])]:
        picture[sign]=picture[sign]*(1-scale[sign,None])+np.array(colour)*scale[sign,None]
    picture[~land]=(44,95,139)
    Image.fromarray(picture.astype('uint8')).resize((width,height)).save(evidence/f'{r["spec"]["id"]}-height-delta.png')


def reverse_chain(source,candidate,manifest):
    height=c.rgb(candidate/BASE/'map_heights.tga');rough=c.rgb(candidate/BASE/'map_roughness.tga')
    steps=[]
    with tempfile.TemporaryDirectory(prefix='dlva-physical-sequence-reverse-') as temporary:
        hgt=candidate/BASE/'map_heights.hgt'
        for index,entry in enumerate(reversed(manifest['refinement_chain'])):
            relative=Path(entry['delta_path'])
            if relative.is_absolute() or '..' in relative.parts:
                raise ValueError('Delta path must stay within the repository')
            delta=ROOT/relative
            if c.sha(delta)!=entry['delta_sha256']:raise ValueError('Historical delta changed')
            with np.load(delta,allow_pickle=False) as patch:
                box=patch['box'].tolist();x1,y1,x2,y2=box
                if not np.array_equal(height[y1:y2,x1:x2],patch['height_after']):raise ValueError('Height chain order mismatch')
                if not np.array_equal(rough[y1:y2,x1:x2],patch['roughness_after']):raise ValueError('Roughness chain order mismatch')
                height[y1:y2,x1:x2]=patch['height_before'];rough[y1:y2,x1:x2]=patch['roughness_before']
                target=Path(temporary)/f'{index}.hgt'
                c.write_hgt_patch(hgt,target,patch['height_before'],box,-3122.256,9511.272);hgt=target
                passed=(hashlib.sha256(c.tga_bytes(height)).hexdigest()==entry['maps']['map_heights.tga']['before_sha256']
                    and hashlib.sha256(c.tga_bytes(rough)).hexdigest()==entry['maps']['map_roughness.tga']['before_sha256']
                    and c.sha(hgt)==entry['maps']['map_heights.hgt']['before_sha256'])
                steps.append({'id':entry['id'],'exact_named_parent_reconstructed':passed})
        baseline=(hashlib.sha256(c.tga_bytes(height)).hexdigest()==c.sha(source/BASE/'map_heights.tga')
            and hashlib.sha256(c.tga_bytes(rough)).hexdigest()==c.sha(source/BASE/'map_roughness.tga')
            and c.sha(hgt)==c.sha(source/BASE/'map_heights.hgt'))
    return {'status':'PASS' if baseline and all(s['exact_named_parent_reconstructed'] for s in steps) else 'FAIL',
        'steps':steps,'exact_original_baseline_reconstructed':baseline}


def verify(source,parent,specpath,candidate,evidence):
    r=protected_recipe(source,parent,specpath);manifest=json.loads((evidence/'CANDIDATE.json').read_text())
    checks={}
    checks['parent_and_source_receipts_exact']=manifest['parent_candidate_manifest_sha256']==c.sha(parent/'CANDIDATE.json') and manifest['source_receipt_sha256']==c.sha(specpath)
    expected=dict(r['build']['native_data'])
    for name,row in manifest['maps'].items():expected['world/maps/base/'+name]={'bytes':row['bytes'],'sha256':row['after_sha256']}
    actual={p.relative_to(candidate/'data').as_posix():{'bytes':p.stat().st_size,'sha256':c.sha(p)} for p in (candidate/'data').rglob('*') if p.is_file()}
    checks['all_three_result_hashes_and_other_388_native_files_exact']=actual==expected and len(actual)==391 and set(manifest['maps'])==set(CHANGED)
    checks['increment_reproduces_exact_full_TGA_rasters']=hashlib.sha256(c.tga_bytes(r['heights'])).hexdigest()==c.sha(candidate/BASE/'map_heights.tga') and hashlib.sha256(c.tga_bytes(r['roughness'])).hexdigest()==c.sha(candidate/BASE/'map_roughness.tga')
    checks['baseline_and_parent_map_hashes_pinned']=all(row['before_sha256']==c.sha(source/BASE/name) and row['parent_sha256']==c.sha(parent/BASE/name) for name,row in manifest['maps'].items())
    reversal=reverse_chain(source,candidate,manifest)
    checks['each_delta_reverses_to_named_parent_then_exact_published_baseline']=reversal['status']=='PASS'
    heights=c.rgb(candidate/BASE/'map_heights.tga');before=c.rgb(parent/BASE/'map_heights.tga')
    changed=np.any(heights!=before,axis=2);x1,y1,x2,y2=r['box'];inside=np.zeros(changed.shape,dtype=bool);inside[y1:y2,x1:x2]=r['selected']
    checks['height_increment_only_where_new_reference_coverage_improves']=not np.any(changed&~inside)
    checks['all_town_port_platforms_and_water_shore_bands_preserved']=np.array_equal(r['before'][r['protected']|~r['land']],r['after'][r['protected']|~r['land']]) and not np.any(changed[y1:y2,x1:x2]&(ndi.distance_transform_edt(r['land'])<=2))
    values=np.memmap(candidate/BASE/'map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(4081,8161))[::-1]
    checks['full_signed_bottom_up_HGT_TGA_equality']=all(np.array_equal(values[y:y+64],c.decode(heights[y:y+64],-3122.256,9511.272)[0]) and np.isfinite(values[y:y+64]).all() for y in range(0,4081,64))
    checks['quality_report_reproduces_and_MAE_improves_by_half']=c.measurements_agree(r['quality'],manifest['held_out_zoom8_new_interior']) and r['quality']['after']['mean_absolute_metres']<r['quality']['before']['mean_absolute_metres']*.5
    checks['frozen_Alpine_delivery_and_history_receipts_intact']=c.sha(V1/'evidence/CANDIDATE.json')==json.loads((HERE/'increments/02-pyrenees/inputs/sources.json').read_text())['parent_candidate_manifest_sha256']
    sys.path.insert(0,str(ROOT/'tools'))
    from audit_physical_refinement import audit
    physical=audit(candidate);checks['all_16_physical_topology_marker_and_passage_checks_pass']=physical['status']=='PASS'
    from verify_runtime_map import verify as legacy
    original=legacy(source);checks['baseline_original_and_source_marker_chains_pass']=original['status']=='PASS'
    geo=geography_review(parent,specpath);checks['geography_passes_before_elevation']=geo==json.loads((evidence/'geography-before-elevation.json').read_text())
    return {'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'baseline_commit':manifest['baseline_commit'],
        'parent_delivery_commit':manifest['parent_delivery_commit'],'candidate_id':manifest['id'],
        'quality':r['quality'],'reversal':reversal,'physical':physical,'original_chain':original,'geography':geo,
        'measurement_report_tolerance':{'absolute_metres':c.MEASUREMENT_ABSOLUTE_TOLERANCE_METRES,
            'relative':c.MEASUREMENT_RELATIVE_TOLERANCE,'sample_counts_and_all_native_byte_checks':'exact'},
        'native_runtime_tested':False}


def package(candidate,evidence):
    manifest=json.loads((evidence/'CANDIDATE.json').read_text());path=evidence/f'DLVA-Old-World-physical-candidate-{manifest["index"]:02}.zip'
    files=[BASE/name for name in CHANGED]+[Path('CANDIDATE.json')]
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for name in files:archive.write(candidate/name,name.as_posix())
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        assert all(hashlib.sha256(archive.read(name.as_posix())).hexdigest()==c.sha(candidate/name) for name in files)
    receipt={'status':'PASS','baseline_commit':manifest['baseline_commit'],'candidate_id':manifest['id'],
        'included_increments':[row['id'] for row in manifest['refinement_chain']],
        'bytes':path.stat().st_size,'sha256':c.sha(path),'members':[name.as_posix() for name in files],
        'CRC_and_all_member_SHA256_verified':True,'application':'Apply once from exact original baseline only. This packet already contains all earlier increments.','native_runtime_tested':False}
    c.dump(path.with_suffix('.zip.receipt.json'),receipt);return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['build','verify','package'])
    p.add_argument('--source',type=Path,default=ROOT);p.add_argument('--parent',type=Path,required=True)
    p.add_argument('--spec',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True)
    args=p.parse_args();source=args.source.resolve();parent=args.parent.resolve();specpath=args.spec.resolve();candidate=args.candidate.resolve();evidence=specpath.parent.parent/'evidence'
    if args.action=='build':result=build(source,parent,specpath,candidate,evidence)
    else:
        result=verify(source,parent,specpath,candidate,evidence);c.dump(evidence/'validation.json',result)
        if result['status']=='FAIL':raise SystemExit(json.dumps(result,indent=2))
        if args.action=='package':result=package(candidate,evidence)
    print(json.dumps({k:v for k,v in result.items() if k not in {'physical','original_chain','refinement_chain'}},indent=2))


if __name__=='__main__':main()
