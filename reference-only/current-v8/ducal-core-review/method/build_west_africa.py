"""Build an unapplied three-way core review strictly inside V8's Bight07.

No source/installed game files or the earlier two-way candidate are modified.
"""
from pathlib import Path
import argparse,csv,hashlib,json,re,shutil,sys
import audit_v8_regions as audit
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

ROOT=Path(__file__).resolve().parent
REGION_SHA='7c0a85774362be75450e38e66ce3b9363814a0588f9eb948ce146f7ca7fd0eec'
TEXT_NAMES=['expanded_geo.txt','historical_campaign_regions_and_settlement_names.txt','imperial_campaign_regions_and_settlement_names.txt','nogarrison_dlv_campaign_regions_and_settlement_names.txt','vanillastyle_dlv_campaign_regions_and_settlement_names.txt']

def js(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,default=lambda o:o.item())+'\n',encoding='utf-8')

def core_models():
    folder=ROOT/'regional-audit/ne-registration'
    j=json.loads((folder/'registration.json').read_text(encoding='utf-8'))
    s=json.loads((folder/'sensitivity.json').read_text(encoding='utf-8'))
    names=[r['core'] for r in j['cores']]
    variants=[dict(model='main_Ghana_holdout',points=[r['image_xy'] for r in j['cores']])]
    variants += [dict(model=r['model']+str(r.get('holdout_x','')),points=r['core_positions']) for r in j['model_stability']]
    variants += [dict(model=r['model'],points=r['core_image_xy']) for r in s['models']]
    assert len(variants)==10
    return names,variants

def make_graph(mask,heights):
    verts=np.flatnonzero(mask)
    index=np.full(mask.size,-1,np.int32);index[verts]=np.arange(len(verts));index=index.reshape(mask.shape)
    er=[];ec=[];ew=[]
    for valid,left,right,hl,hr in [(mask[:,:-1]&mask[:,1:],index[:,:-1],index[:,1:],heights[:,:-1],heights[:,1:]),(mask[:-1,:]&mask[1:,:],index[:-1,:],index[1:,:],heights[:-1,:],heights[1:,:])]:
        u=left[valid];v=right[valid];cost=1+.2*np.abs(hl[valid]-hr[valid])
        er.extend([u,v]);ec.extend([v,u]);ew.extend([cost,cost])
    graph=coo_matrix((np.concatenate(ew),(np.concatenate(er),np.concatenate(ec))),shape=(len(verts),len(verts))).tocsr()
    return verts,index,graph

def count_reach(labels,label,seed,verts,index,graph,box):
    x0,y0,x1,y1=box
    allowed=labels.ravel()[verts]==label
    co=graph.tocoo();keep=allowed[co.row]&allowed[co.col]
    g=coo_matrix((np.ones(int(keep.sum())),(co.row[keep],co.col[keep])),shape=graph.shape).tocsr()
    distances=dijkstra(g,directed=False,indices=index[seed[1]-y0,seed[0]-x0])
    assert np.isfinite(distances[allowed]).all(),'Detached district cannot reach its centre'
    return int(distances[allowed].max())

def infer_region(b,palette,x,y):
    return palette.get(tuple(map(int,b[y,x])))

def evaluate_models(a,b,palette,assigned,box,region_ids):
    x0,y0,x1,y1=box;names,variants=core_models();report=[]
    for variant in variants:
        for name,point in zip(names,variant['points']):
            x,y=np.rint(point).astype(int)
            rid=infer_region(b,palette,x,y)
            if rid is None and x0<=x<x1 and y0<=y<y1 and assigned[y-y0,x-x0]:
                rid=region_ids[assigned[y-y0,x-x0]-1]
            expected=None
            if name=='Ile_Ife':expected=[region_ids[1]]
            elif name=='Abomey':expected=[region_ids[0]]
            elif name=='Benin_City':expected=[region_ids[2],'DLVA8_EA_Gold_Coast_Bight_08_Region']
            elif name=='Old_Oyo':expected=['DLVA8_EA_Gold_Coast_Bight_12_Region']
            report.append(dict(model=variant['model'],core=name,approx_image_xy=point,rounded_image_xy=[int(x),int(y)],candidate_region=rid,source_region=infer_region(a,palette,x,y),expected_regions=expected,constrained=expected is not None,passed=rid in expected if expected else True))
    assert all(r['passed'] for r in report if r['constrained']),[r for r in report if not r['passed']]
    return report

def choose_centres(mask,heights,ground,features,box,new):
    x0,y0,x1,y1=box
    physical=mask&np.all(ground==(0,128,0),axis=2)&(heights>0)&np.all(features==0,axis=2)
    # Every source tile in the full centre ring must already be ordinary grassland.
    fullring=ndi.binary_erosion(physical,structure=np.ones((3,3),bool),border_value=0)
    centres=[]
    gy,gx=np.indices(mask.shape)
    for child in new:
        tx,ty=child['approx_core_image_xy'];d2=(gx+x0-tx)**2+(gy+y0-ty)**2
        candidates=np.argwhere(fullring&(d2<=12**2))
        assert len(candidates),'No 3x3 source-passable centre within12tiles'
        yy,xx=min(candidates,key=lambda pos:(d2[tuple(pos)],pos[0],pos[1]))
        centres.append([int(xx+x0),int(yy+y0)])
    return centres,physical

def run(source,out,planpath):
    source=source.resolve();out=out.resolve();planpath=planpath.resolve()
    assert source!=out and source not in out.parents
    assert out!=ROOT/'deliverable/v8-ducal-morphology-review'
    out.mkdir(parents=True,exist_ok=True);base=source/'data/world/maps/base'
    assert audit.sha(base/'map_regions.tga')==REGION_SHA,'Wrong V8 baseline; do not apply to local edits.'
    source_hashes={p.relative_to(source).as_posix():audit.sha(p) for p in (source/'data').rglob('*') if p.is_file()}
    plan=json.loads(planpath.read_text(encoding='utf-8'));rid=plan['source_region'];new=plan['proposed_children']
    assert len(new)==2
    rows=audit.defs(base/'descr_regions.txt');parent=next(r for r in rows if r['region']==rid)
    owners=audit.owners(source/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt')
    assert len(owners)==547 and rid not in owners
    a=np.array(Image.open(base/'map_regions.tga'));h,w=a.shape[:2];assert (w,h)==(2762,1520)
    old_xy=plan['retained_region']['existing_city_image_xy'];cx,cy=old_xy
    assert np.all(a[cy,cx]==0)
    footprint=np.all(a==parent['rgb'],axis=2);footprint[cy,cx]=True
    assert int(footprint.sum())==3010
    ys,xs=np.where(footprint);box=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)];x0,y0,x1,y1=box
    mask=footprint[y0:y1,x0:x1]
    hg=np.array(Image.open(base/'map_heights.tga'))[1::2,1::2]
    local_hg=hg[y0:y1,x0:x1]
    assert np.all(local_hg[:,:,0][mask]==local_hg[:,:,1][mask]) and np.all(local_hg[:,:,1][mask]==local_hg[:,:,2][mask])
    heights=local_hg[:,:,0].astype(float)
    ground=np.array(Image.open(base/'map_ground_types.tga'))[1::2,1::2][y0:y1,x0:x1]
    features=np.array(Image.open(base/'map_features.tga'))[y0:y1,x0:x1]
    centres,physical=choose_centres(mask,heights,ground,features,box,new)
    anchors=[old_xy]+centres
    verts,index,graph=make_graph(mask,heights)
    seeds=[index[y-y0,x-x0] for x,y in anchors]
    ds=dijkstra(graph,directed=False,indices=seeds);assert np.isfinite(ds).all()
    assigned=np.zeros(mask.shape,np.uint8);assigned.ravel()[verts]=np.argmin(ds,axis=0)+1
    # Fixed deterministic ties retain parent, then Ife, then Benin in plan order.
    for i,(x,y) in enumerate(anchors,1):
        assert np.all(assigned[y-y0-1:y-y0+2,x-x0-1:x-x0+2]==i),'Centre neighbourhood crosses new border'
    sizes=[int((assigned==i).sum()) for i in [1,2,3]]
    assert min(sizes)>=100 and sum(sizes)==3010
    assert all(ndi.label(assigned==i,audit.CROSS)[1]==1 for i in [1,2,3])
    reaches=[count_reach(assigned,i,xy,verts,index,graph,box) for i,xy in enumerate(anchors,1)]
    assert max(reaches)<=100
    used={tuple(r['rgb']) for r in rows}|{(0,0,0),(255,255,255),(41,140,233)}
    new_rgb=[]
    for child in new:
        k=0
        while True:
            rgb=[32+v%192 for v in hashlib.sha256((child['region']+str(k)).encode()).digest()[:3]]
            if tuple(rgb) not in used and np.linalg.norm(np.array(rgb)-parent['rgb'])>100:break
            k+=1
        used.add(tuple(rgb));new_rgb.append(rgb)
    b=a.copy();local=b[y0:y1,x0:x1]
    for i,(rgb,(x,y)) in enumerate(zip(new_rgb,centres),2):
        local[assigned==i]=rgb;b[y,x]=0
    region_ids=[rid]+[r['region'] for r in new]
    overlay=out/'overlay';files={}
    def output(rel,data):
        p=overlay/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        files[rel]=dict(expected_v8_sha256=audit.sha(source/rel) if (source/rel).exists() else None,candidate_sha256=audit.sha(p),bytes=p.stat().st_size)
    imagepath=overlay/'data/world/maps/base/map_regions.tga';imagepath.parent.mkdir(parents=True,exist_ok=True)
    Image.fromarray(b).save(imagepath,compression=None)
    files['data/world/maps/base/map_regions.tga']=dict(expected_v8_sha256=REGION_SHA,candidate_sha256=audit.sha(imagepath),bytes=imagepath.stat().st_size)
    Image.fromarray(b).save(out/'map_regions.native.png')
    addition=''
    for child,rgb in zip(new,new_rgb):
        addition+='\n; V8 West African core review: internally bounded '+child['label']+'; editing owner unassigned.\n'+child['region']+'\n\t'+child['settlement']+'\n\t'+parent['creator']+'\n\t'+parent['rebels']+'\n\t'+' '.join(map(str,rgb))+'\n\tnone\n\t0\n\t1\n\t'+parent['religions']+'\n'
    output('data/world/maps/base/descr_regions.txt',(base/'descr_regions.txt').read_bytes()+addition.encode('utf-8'))
    for name in TEXT_NAMES:
        rel='data/text/'+name;original=(source/rel).read_bytes();assert original.startswith(b'\xff\xfe')
        existing=set(re.findall(r'\{([^}]+)\}',original.decode('utf-16')))
        extra=''
        for child in new:
            assert child['region'] not in existing and child['settlement'] not in existing
            extra+='\n{'+child['region']+'}'+child['label']+'\n{'+child['settlement']+'}'+child['label'].replace(' Core','')+'\n'
        output(rel,original+extra.encode('utf-16-le'))
    lookup='data/world/maps/campaign/Ascendance_Editing/descr_regions_and_settlement_name_lookup.txt'
    output(lookup,(source/lookup).read_bytes()+''.join('\n'+r['region']+'\n'+r['settlement']+'\n' for r in new).encode('utf-8'))
    districtrows=list(csv.DictReader((source/'NEW-GEOGRAPHIC-REGIONS.csv').open(encoding='utf-8-sig',newline='')))
    record=next(r for r in districtrows if r['region']==rid)
    record.update(tiles=sizes[0],maximum_city_cardinal_steps=reaches[0],boundary_basis='Original centre and outer envelope retained; two internal Ife/Benin core review districts separated')
    for i,(child,(x,y)) in enumerate(zip(new,centres),1):
        districtrows.append(dict(region=child['region'],settlement=child['settlement'],label=child['label'],group='africa',owner='',status='unassigned_editor_core_review',city_x=x,city_y=h-1-y,tiles=sizes[i],maximum_city_cardinal_steps=reaches[i],offshore_tiles=0,boundary_basis='Cardinal native-terrain-cost partition within original Gold Coast Bight07; historical frontier not certified'))
    catalogpath=overlay/'NEW-GEOGRAPHIC-REGIONS.csv';audit.writecsv(catalogpath,districtrows)
    files['NEW-GEOGRAPHIC-REGIONS.csv']=dict(expected_v8_sha256=audit.sha(source/'NEW-GEOGRAPHIC-REGIONS.csv'),candidate_sha256=audit.sha(catalogpath),bytes=catalogpath.stat().st_size)
    changed=np.any(a!=b,axis=2)
    Image.fromarray(changed.astype('uint8')*255).save(out/'changed-pixel-mask.png')
    Image.fromarray(footprint.astype('uint8')*255).save(out/'authorized-parent-mask.png')
    newrows=audit.defs(overlay/'data/world/maps/base/descr_regions.txt');palette={tuple(r['rgb']):r['region'] for r in newrows}
    models=evaluate_models(a,b,palette,assigned,box,region_ids)
    js(out/'core-model-verification.json',dict(models=10,core_tests=len(models),constrained_tests=sum(r['constrained'] for r in models),results=models))
    oldcity,_=audit.marker_votes(a,rows,0);newcity,_=audit.marker_votes(b,newrows,0)
    oldports,_=audit.marker_votes(a,rows,16777215);newports,_=audit.marker_votes(b,newrows,16777215)
    ca=audit.code(a);cb=audit.code(b)
    # Restore each reserved city to its district label for an exact union check.
    restored=np.zeros(footprint.shape,bool)
    for rgb in [parent['rgb']]+new_rgb:restored|=np.all(b==rgb,axis=2)
    for x,y in anchors:restored[y,x]=True
    checks={
        'pinned_v8_source_hash':audit.sha(base/'map_regions.tga')==REGION_SHA,
        'native_dimensions_retained':b.shape==a.shape,
        'png_and_tga_decode_exact':np.array_equal(np.array(Image.open(out/'map_regions.native.png')),np.array(Image.open(imagepath))),
        'all_external_pixels_exact':np.array_equal(a[~footprint],b[~footprint]),
        'parent_and_two_child_union_exact':np.array_equal(footprint,restored),
        'all_existing_black_and_white_marker_pixels_exact':np.array_equal(a[(ca==0)|(ca==16777215)],b[(ca==0)|(ca==16777215)]),
        'all_existing_city_affiliations_exact':all(newcity.get(k)==v for k,v in oldcity.items()),
        'all_existing_port_affiliations_exact':oldports==newports,
        'two_new_black_markers_only':int((cb==0).sum())==1781 and all(newcity[r['region']]==[[xy[0],h-1-xy[1]]] for r,xy in zip(new,centres)),
        'unchanged_608_physical_ports':int((cb==16777215).sum())==608,
        'unique_nonreserved_definition_palette':len({tuple(r['rgb']) for r in newrows})==1803 and all(tuple(rgb) not in {(0,0,0),(255,255,255),(41,140,233)} for rgb in new_rgb),
        'unique_region_and_normal_settlement_ids':len({r['region'] for r in newrows})==1803 and len({r['settlement'] for r in newrows if not r['wasteland']})==sum(not r['wasteland'] for r in newrows),
        'no_unknown_raster_colours':set(np.unique(cb))<={audit.rgbcode(r['rgb']) for r in newrows}|{0,16777215,0x298ce9},
        'each_of_three_districts_cardinal_connected':all(ndi.label(assigned==i,audit.CROSS)[1]==1 for i in [1,2,3]),
        'each_of_three_districts_minimum100_and_maximum3500_tiles':all(100<=n<=3500 for n in sizes),
        'each_centre_exact_cardinal_reach_at_most100':max(reaches)<=100,
        'original_centre_full3x3_ring_unchanged':np.array_equal(a[cy-1:cy+2,cx-1:cx+2],b[cy-1:cy+2,cx-1:cx+2]),
        'new_centres_full3x3_source_grassland_height_feature_passable':all(physical[y-y0-1:y-y0+2,x-x0-1:x-x0+2].all() for x,y in centres),
        'new_centres_full3x3_final_child_interior':all(np.all(assigned[y-y0-1:y-y0+2,x-x0-1:x-x0+2]==i) for i,(x,y) in enumerate(centres,2)),
        'all40_constrained_core_model_tests_pass':sum(r['constrained'] for r in models)==40 and all(r['passed'] for r in models if r['constrained']),
        'all_547_owners_and_town_payloads_untouched':len(owners)==547 and not (overlay/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt').exists(),
        'all_physical_layers_untouched':all(not (overlay/'data/world/maps/base'/name).exists() for name in ['map_heights.tga','map_ground_types.tga','map_features.tga','map_climates.tga','map_fog.tga','map_roughness.tga','map_trade_routes.tga','descr_terrain.txt']),
        'all_source_definition_bytes_preserved':(overlay/'data/world/maps/base/descr_regions.txt').read_bytes().startswith((base/'descr_regions.txt').read_bytes()),
        'all_existing_wasteland_pixels_exact':all(np.array_equal(a[np.all(a==r['rgb'],axis=2)],b[np.all(a==r['rgb'],axis=2)]) for r in rows if r['wasteland']),
        'all_five_localization_files_preserve_source_prefix_and_add_all_keys':all((overlay/'data/text'/name).read_bytes().startswith((source/'data/text'/name).read_bytes()) and all('{'+r['region']+'}' in audit.read(overlay/'data/text'/name) and '{'+r['settlement']+'}' in audit.read(overlay/'data/text'/name) for r in new) for name in TEXT_NAMES),
        'district_catalog_has482_unique_entries':len(districtrows)==len({r['region'] for r in districtrows})==482,
        'all377_active_source_files_remain_byte_exact':len(source_hashes)==377 and all(audit.sha(source/k)==v for k,v in source_hashes.items()),
    }
    header=imagepath.read_bytes()[:18]
    checks['tga_uncompressed_24bit_bottom_origin']=header[2]==2 and header[16]==24 and header[17]==0
    assert all(checks.values()),{k:v for k,v in checks.items() if not v}
    plain=graph.copy();plain.data[:]=1
    plainassigned=np.argmin(dijkstra(plain,directed=False,indices=seeds),axis=0)
    changedmethod=int(np.sum(assigned.ravel()[verts]-1!=plainassigned))
    records=[]
    for i,(region,xy,rgb) in enumerate(zip(region_ids,anchors,[parent['rgb']]+new_rgb)):
        records.append(dict(source_region=rid,result_region=region,settlement=parent['settlement'] if i==0 else new[i-1]['settlement'],rgb=','.join(map(str,rgb)),city_x=xy[0],city_y=h-1-xy[1],owner='',footprint_pixels=sizes[i],coloured_pixels=sizes[i]-1,maximum_cardinal_steps=reaches[i],role='retained_parent_existing_town_exact' if i==0 else 'new_unassigned_'+new[i-1]['label'].replace(' ','_')+'_review'))
    audit.writecsv(out/'stable-id-crosswalk.csv',records)
    report=dict(status='PASS',scope='Two provisional internally bounded Ife/Benin core review districts; offline data checks only',checks=checks,source_receipt=json.loads((ROOT/'source-receipt.json').read_text(encoding='utf-8-sig')),source_dimensions=[w,h],definitions_before=1801,definitions_after=1803,cities_before=1779,cities_after=1781,ports_unchanged=608,owners_unchanged=547,district_catalog_entries_after=482,changed_pixels=int(changed.sum()),protected_pixels=int((~footprint).sum()),source_parent_footprint=int(footprint.sum()),districts=records,terrain_cost_assignment_changes_vs_unit_cost=changedmethod,new_city_displacements_from_estimate_tiles=[float(np.linalg.norm(np.array(xy)-new[i]['approx_core_image_xy'])) for i,xy in enumerate(centres)],method='Four-neighbour shortest native terrain cost; edge=1+0.2*absolute grayscale-height jump. Equal costs prefer parent, Ife, Benin in this order. No terrain painting or foreign height transfer.',model_tests=dict(variants=10,constrained_core_points=40,passed=40,full_report='core-model-verification.json'),historical_frontier_certified=False,engine_runtime_tested=False,files=files,output_raw_rgb_sha256=hashlib.sha256(b.tobytes()).hexdigest())
    js(out/'validation.json',report)
    js(out/'overlay-manifest.json',dict(baseline=report['source_receipt'],files=files,status='Unapplied review overlay; baseline manifests must be regenerated after deliberate integration'))
    shutil.copyfile(planpath,out/'west-africa-refinement-plan.json')
    draw_preview(a,b,box,anchors,out)
    Image.fromarray(b).resize((1600,round(h*1600/w)),Image.Resampling.NEAREST).save(out/'world-preview.png')
    print(json.dumps({k:report[k] for k in ['status','definitions_after','cities_after','changed_pixels','protected_pixels','districts','terrain_cost_assignment_changes_vs_unit_cost','model_tests']},indent=2))

def draw_preview(a,b,box,anchors,out):
    x0,y0,x1,y1=box;pad=12;box=[x0-pad,y0-pad,x1+pad,y1+pad];scale=5
    pw=(box[2]-box[0])*scale;ph=(box[3]-box[1])*scale
    preview=Image.new('RGB',(pw*2,ph+90),'#171d25');d=ImageDraw.Draw(preview);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',16)
    for ix,(data,title) in enumerate([(a,'Pinned V8'),(b,'Internal Ife and Benin core review')]):
        crop=Image.fromarray(data).crop(box).resize((pw,ph),Image.Resampling.NEAREST);preview.paste(crop,(ix*pw,32));d.text((ix*pw+8,7),title,font=font,fill='white')
        for i,((x,y),label) in enumerate(zip(anchors,['Existing centre','Ife review centre','Benin review centre'])):
            if ix==0 and i>0:continue
            px=ix*pw+(x-box[0])*scale+2;py=32+(y-box[1])*scale+2
            d.ellipse((px-6,py-6,px+6,py+6),outline='white',width=2)
            textxy=(px+8,py+4) if i!=2 else (px-139,py-28)
            d.text(textxy,label,font=font,fill='white',stroke_fill='black',stroke_width=1)
    d.text((8,ph+40),'Original outer envelope, coast, terrain and town preserved. No dated political frontier is certified.',font=font,fill='white')
    d.text((8,ph+63),'New core districts remain unassigned editing regions; all ten tested geographic models keep Ife and Benin separate.',font=font,fill='white')
    preview.save(out/'west-africa-split-preview.png')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'source-v8/ascendance-geography-factions-v8');p.add_argument('--out',type=Path,default=ROOT/'deliverable/v8-west-africa-core-review');p.add_argument('--plan',type=Path,default=ROOT/'west-africa-refinement-plan.json');args=p.parse_args();run(args.source,args.out,args.plan)
