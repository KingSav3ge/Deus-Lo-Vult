"""Read-only, full-coverage physical/region audit of the selected R13 geometry.

Only writes reports under this script's workspace. Native/source paths are read-only.
"""
from pathlib import Path
from collections import Counter, defaultdict
from datetime import datetime, timezone
import ast, hashlib, importlib.util, json, math, re, struct, zipfile
import numpy as np
from PIL import Image, ImageDraw

W = Path(__file__).parent
O = W / 'world-environment-v2'
R = Path(r'C:\Users\ian_c\Documents\DLVA\Map-Review-R13\Deus_Lo_Vult_Ascendance')
B = R / 'data/world/maps/base'
Q = Path(r'C:\Users\ian_c\Documents\Codex\2026-10-30\task-2\runtime-smoke-audit-20261101\map-scale85-20261101\qa\editor-r8-20261102')
M = Q / 'britain-wales-east-review/geography_math.py'
P = Path(r'C:\Users\ian_c\Documents\Codex\2026-11-02\task\maine-review')
A = Path(r'C:\Users\ian_c\Documents\DLVA\Deus-Lo-Vult\regional-maps\world-redraw-review\DLVA-world-redraw-method-and-audit-v3.zip')

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def dump(name, obj):
    (O/name).write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')

def rgbcode(a):
    a = np.asarray(a, dtype=np.uint32)
    return (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]

def climate_table(text):
    result = {}
    for m in re.finditer(r'(?m)^climate\s+(\w+)\s*\n\{', text):
        tail = text[m.end():].split('\n}', 1)[0]
        c = re.search(r'\bcolour\s+(\d+)\s+(\d+)\s+(\d+)', tail)
        if not c:
            raise ValueError('Climate lacks color')
        rgb = tuple(map(int, c.groups()))
        result[rgb] = {'name':m[1], 'sparse_summer_models': re.findall(r'(?m)^\s*strategy\s+summer\s+sparse_tree\s+(\S+)', tail)}
    return result

def region_identity(a, cw):
    table = sorted((int(rgbcode(r['rgb'])), r['index']) for r in cw)
    cols = np.array([x[0] for x in table], dtype=np.uint32)
    ids = np.array([x[1] for x in table], dtype=np.int32)
    packed = rgbcode(a); loc = np.minimum(np.searchsorted(cols, packed), len(cols)-1)
    identity = np.where(cols[loc] == packed, ids[loc], 0).astype(np.int32)
    unknown = set(map(int, np.unique(packed[cols[loc] != packed]))) - {0, 16777215, int(rgbcode([41,140,233]))}
    if unknown:
        raise ValueError('Unknown region categories '+str(unknown))
    for r in cw:
        if not r.get('active'):
            continue
        for kind, xy in [('city', r.get('city_game_xy'))]+[('port', p) for p in r.get('ports_game_xy', [])]:
            if xy:
                x, gy = xy; y = a.shape[0]-1-gy
                expected = [0,0,0] if kind == 'city' else [255,255,255]
                if list(a[y,x]) != expected:
                    raise ValueError('Marker pixel drift '+str(r['index']))
                identity[y,x] = r['index']
    return identity

def physical_identity(identity, y0, y1):
    # Half-open 2x2 nodes per logical cell for scheduling. Outer row/column unassigned.
    ys = np.minimum(np.arange(y0,y1)//2, identity.shape[0]-1)
    out = np.repeat(identity[ys], 2, axis=1)
    out = np.pad(out, ((0,0),(0,1)))
    out[np.arange(y0,y1) == 2*identity.shape[0]] = 0
    return out

def main():
    O.mkdir(exist_ok=True)
    paths = [R/'CANDIDATE-MANIFEST.json', R/'CURRENT-REGION-CROSSWALK.json',
        *[B/n for n in ['map_regions.tga','map_features.tga','map_ground_types.tga','map_climates.tga','map_heights.hgt','map_heights.tga','map_roughness.tga','descr_regions.txt','descr_terrain.txt']],
        R/'data/descr_climates.txt', R/'data/descr_sm_resources.txt',
        R/'data/world/maps/campaign/imperial_campaign/descr_strat.txt',
        W/'global-1180-rebuild-v1/GLOBAL-DENSITY-AND-ADJACENCY.json',
        W/'global-1180-rebuild-v1/GLOBAL-STRUCTURAL-REVIEW-PAIRS.json',
        M, P/'inputs/projection.json', P/'geometry-qualified/robinson_coefficients.json']
    # Scenario location may be selected elsewhere. Do not substitute another profile.
    paths = [p for p in paths if p.exists()]
    pins = {str(p):{'sha256':sha(p), 'bytes':p.stat().st_size} for p in paths}
    if pins[str(B/'map_regions.tga')]['sha256'] != '37d1d0e5f2045bf3c2a35d73a745bdf40d7c4ef594db687b67ab3066f1d8572c':
        raise ValueError('Geometry changed; explicitly select successor')
    with zipfile.ZipFile(A) as z:
        raw = z.read('terrain-audit/m2_physical_encoding.py')
    if hashlib.sha256(raw).hexdigest() != '5760990f95450455ccb9ee0d58cd8d7c095b38296aa7b6c914f10a7d71efd4ae':
        raise ValueError('Authoring palette drift')
    constants = {}
    for n in ast.parse(raw.decode()).body:
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name) and t.id in {'GROUND','FEATURES'}:
                    constants[t.id] = ast.literal_eval(n.value)
    gr = {int(rgbcode(v)):k for k,v in constants['GROUND'].items()}
    ft = {int(rgbcode(v)):k for k,v in constants['FEATURES'].items()}
    cl = climate_table((R/'data/descr_climates.txt').read_text())
    cl_codes = {int(rgbcode(rgb)):v for rgb,v in cl.items()}
    cw = json.loads((R/'CURRENT-REGION-CROSSWALK.json').read_bytes())
    active = {r['index']:r for r in cw if r.get('active')}
    density = json.loads((W/'global-1180-rebuild-v1/GLOBAL-DENSITY-AND-ADJACENCY.json').read_bytes())
    dr = {r['id']:r for r in density['regions']}
    regions = np.asarray(Image.open(B/'map_regions.tga').convert('RGB'))
    identity = region_identity(regions, cw)
    features = np.asarray(Image.open(B/'map_features.tga').convert('RGB'))
    ground = np.asarray(Image.open(B/'map_ground_types.tga').convert('RGB'))
    climate = np.asarray(Image.open(B/'map_climates.tga').convert('RGB'))
    ht = np.asarray(Image.open(B/'map_heights.tga').convert('RGB'))
    rough = np.asarray(Image.open(B/'map_roughness.tga').convert('RGB'))
    width,height = struct.unpack('<II', (B/'map_heights.hgt').read_bytes()[:8])
    if (width,height)!=(6801,3081) or regions.shape!=(1540,3400,3) or rough.shape!=(3080,6800,3):
        raise ValueError('Grid convention changed')
    h = np.memmap(B/'map_heights.hgt',dtype='<f4', mode='r',offset=8,shape=(height,width))[::-1]
    terrain = (B/'descr_terrain.txt').read_text()
    maximum = float(re.search(r'max_land_height\s+([\d.]+)',terrain)[1])
    minimum = float(re.search(r'min_sea_height\s+(-[\d.]+)',terrain)[1])
    N=max(active)+1
    agg = {i:defaultdict(Counter) for i in active}
    hmin = np.full(N, np.inf); hmax = np.full(N, -np.inf); nodes = np.zeros(N,dtype=np.int64)
    mismatch = Counter(); example = defaultdict(list); global_ground=Counter(); global_climate=Counter()
    land_codes = np.array([c for c,n in gr.items() if n not in {'ocean','deep_sea','shallow_sea','impassable_sea'}])
    water_codes = np.array([c for c,n in gr.items() if n in {'ocean','deep_sea','shallow_sea','impassable_sea'}])
    for y0 in range(0,height,160):
        y1=min(y0+160,height); ids=physical_identity(identity,y0,y1)
        hh=np.asarray(h[y0:y1]); gg=rgbcode(ground[y0:y1]); cc=rgbcode(climate[y0:y1]); tt=ht[y0:y1]
        if not np.isfinite(hh).all():
            raise ValueError('Nonfinite height')
        positive=hh>0; gray=np.all(tt==tt[...,:1],axis=2); blue=(tt[...,0]==0)&(tt[...,1]==0)
        decoded=np.where(positive,tt[...,0].astype('float64')*maximum/255,minimum*(255-tt[...,2].astype('float64'))/255).astype('float32')
        checks={'height_pair_difference_over_0.01m':np.abs(decoded-hh)>.01,
            'positive_land_non_gray_TGA':positive&~gray,'nonpositive_water_non_blue_TGA':~positive&~blue,
            'ground_water_on_positive_HGT':positive&np.isin(gg,water_codes),
            'ground_land_on_nonpositive_HGT':~positive&np.isin(gg,land_codes),
            'unknown_ground_RGB':~np.isin(gg,list(gr)), 'unknown_climate_RGB':~np.isin(cc,list(cl_codes))}
        for label,mask in checks.items():
            mismatch[label]+=int(mask.sum())
            for yy,xx in zip(*np.where(mask)):
                if len(example[label])>=12:break
                example[label].append({'physical_IMAGE':[int(xx),int(y0+yy)],'schedule_region_id':int(ids[yy,xx]),'HGT_metres':float(hh[yy,xx])})
            ii,nn=np.unique(ids[mask],return_counts=True)
            for i,n in zip(ii,nn):
                if i in agg:agg[int(i)]['diagnostics'][label]+=int(n)
        for values,kind,global_counter in [(gg,'ground',global_ground),(cc,'climate',global_climate)]:
            code = ids.astype(np.int64)*(1<<24)+values
            keys,counts=np.unique(code,return_counts=True)
            for key,n in zip(keys,counts):
                i=int(key>>24); c=int(key&0xFFFFFF); global_counter[c]+=int(n)
                if i in agg:agg[i][kind][c]+=int(n)
        valid=ids>0; ii=ids[valid]; vv=hh[valid]
        np.minimum.at(hmin,ii,vv); np.maximum.at(hmax,ii,vv)
        nodes+=np.bincount(ii,minlength=N)
    featurecode=rgbcode(features)
    # River graph is a diagnostic only: estuary outlets and diagonals need actual design review.
    river=np.isin(featurecode,[int(rgbcode(constants['FEATURES'][s])) for s in ['river','ford','river_source']])
    pad=np.pad(river,1); degree=np.zeros(river.shape,dtype=np.uint8)
    for dy in range(3):
        for dx in range(3):
            if dx!=1 or dy!=1:degree+=pad[dy:dy+river.shape[0],dx:dx+river.shape[1]]
    for name,color in constants['FEATURES'].items():
        if name=='none':continue
        mask=featurecode==int(rgbcode(color)); ii,nn=np.unique(identity[mask],return_counts=True)
        for i,n in zip(ii,nn):
            if i in agg:agg[int(i)]['features'][name]+=int(n)
    hydrology_flags=[]
    for label,mask in {'isolated_river_node_N8':river&(degree==0),'ford_fewer_than_two_river_neighbors_N8':(featurecode==int(rgbcode(constants['FEATURES']['ford'])))&(degree<2)}.items():
        mismatch[label]=int(mask.sum())
        ii,nn=np.unique(identity[mask],return_counts=True)
        for i,n in zip(ii,nn):
            if i in agg:agg[int(i)]['diagnostics'][label]+=int(n)
        for yy,xx in zip(*np.where(mask)):
            i=int(identity[yy,xx]);x=int(xx);y=int(yy)
            item={'logical_IMAGE':[x,y],'GAME_xy':[x,1539-y],'region_id':i,'feature':ft[int(featurecode[y,x])],
                'N8_river_neighbors':int(degree[y,x]),'flag':label,
                'N8_feature_RGB':features[max(0,y-1):y+2,max(0,x-1):x+2].tolist(),
                'physical_center_height_m':float(h[2*y+1,2*x+1])}
            hydrology_flags.append(item)
            if len(example[label])<12:example[label].append(item)
    marker_records=[]
    for i,r in active.items():
        for kind,xy in [('town',r.get('city_game_xy'))]+[('port',p) for p in r.get('ports_game_xy',[])]:
            if not xy:continue
            x,gy=xy; y=1539-gy; px,py=2*x+1,2*y+1
            hood=identity[max(0,y-1):y+2,max(0,x-1):x+2].copy(); hood[min(1,y),min(1,x)]=0
            candidates=sorted(set(map(int,hood.ravel()))-{0})
            ph=np.asarray(h[max(0,py-2):py+3,max(0,px-2):px+3])
            rh=rough[max(0,py-2):min(py+3,3080),max(0,px-2):min(px+3,6800),0]
            near=identity[max(0,y-3):min(y+4,1540),max(0,x-3):min(x+4,3400)]
            hh=np.asarray(h[max(0,py-6):py+7,max(0,px-6):px+7])
            rec={'id':i,'region':r['region'],'kind':kind,'GAME_xy':xy,'physical_IMAGE':[px,py],
                'center_height_m':float(h[py,px]),'platform_5x5_height_range_m':[float(ph.min()),float(ph.max())],
                'roughness_5x5_grey_range':[int(rh.min()),int(rh.max())],
                'center_ground':gr.get(int(rgbcode(ground[py,px])),'UNKNOWN'),
                'N8_region_candidates':candidates,'crosswalk_host_in_N8':i in candidates,
                'water_node_within_6_physical_nodes':bool((hh<=0).any()),
                'feature_RGB_at_marker':list(map(int,features[y,x])),
                'diagnostic_flags':[]}
            if h[py,px]<=0:rec['diagnostic_flags'].append('MARKER_CENTER_NONPOSITIVE_HGT_REVIEW')
            if i not in candidates:rec['diagnostic_flags'].append('CROSSWALK_HOST_NOT_IN_N8_REVIEW')
            if kind=='port' and not rec['water_node_within_6_physical_nodes']:rec['diagnostic_flags'].append('PORT_NO_WATER_IN_18KM_PROJECTED_WINDOW_REVIEW')
            marker_records.append(rec)
    areas=np.bincount(identity.ravel(),minlength=N)
    result=[]; bands=defaultdict(list)
    for i,r in sorted(active.items()):
        if int(areas[i])!=r['candidate_tiles'] or i not in dr:raise ValueError('Density join drift '+str(i))
        record={**dr[i], 'physical_schedule_nodes':int(nodes[i]),'height_range_m':[float(hmin[i]),float(hmax[i])],
            'ground_nodes':{gr.get(c,str(c)):n for c,n in agg[i]['ground'].items()},
            'climate_nodes':{cl_codes.get(c,{'name':str(c)})['name']:n for c,n in agg[i]['climate'].items()},
            'features_logical_cells':dict(agg[i]['features']),'physical_diagnostic_counts':dict(agg[i]['diagnostics']),
            'marker_diagnostic_count':sum(bool(m['diagnostic_flags']) for m in marker_records if m['id']==i),
            'completion':{'automated_intake':'COMPLETE_SELECTED_FILES','1180_region_design':'PENDING_OR_SEPARATE_PACKET','terrain_detail':'PENDING_OR_SEPARATE_PACKET','native_applied':'NONE_BY_THIS_AUDIT','runtime':'NOT_TESTED_BY_THIS_AUDIT'}}
        result.append(record);bands[r'{}'.format(dr[i]['review_band'])].append(record)
    band_summary=[]
    for band,rows in bands.items():
        band_summary.append({'scheduling_band':band,'regions':len(rows),'towns':sum(r['towns'] for r in rows),'ports':sum(r['ports'] for r in rows),
            'logical_cells':sum(r['cells'] for r in rows),'median_region_cells':float(np.median([r['cells'] for r in rows])),
            'regions_under150_cells':sum(r['cells']<150 for r in rows),'physical_schedule_nodes':sum(r['physical_schedule_nodes'] for r in rows),
            'diagnostic_counts':dict(sum((Counter(r['physical_diagnostic_counts']) for r in rows),Counter())),
            'next_batch_status':'REGIONAL_RESEARCH_AND_ADMISSION_PENDING'})
    # Source readback prevents mixing concurrent saves during this audit.
    stable={str(p):sha(p)==pins[str(p)]['sha256'] for p in paths}
    if not all(stable.values()):raise ValueError('Source changed during read-only audit '+str([k for k,v in stable.items() if not v]))
    dump('SOURCE-RECEIPT.json',{'created_UTC':datetime.now(timezone.utc).isoformat(),'selected_root':str(R),
        'source_status':'EDITOR_MODIFIED_R13_NOT_WHOLE_FOLDER_FROZEN','pins':pins,'readback_stable':stable,
        'native_writes':0,'policy':'Current file fingerprints, not stale historical manifest qualification. Preserve later editor and scenario changes; no runtime mutation.',
        'authoring_palette':{'archive':str(A),'member':'terrain-audit/m2_physical_encoding.py','sha256':hashlib.sha256(raw).hexdigest()},
        'node_allocation':'Half-open 2x2 physical nodes per logical cell for scheduling only. Last physical row/column and sea cells have no region assignment; not proof of cadastral ownership.'})
    dump('REGION-ENVIRONMENT-INVENTORY.json',{'regions':result,'scheduling_bands':band_summary,'counts':{'active_regions':len(result),'towns':sum(r['towns'] for r in result),'ports':sum(r['ports'] for r in result),'all_physical_nodes':width*height,'region_assigned_physical_nodes':int(nodes.sum())},
        'limitations':['Modern topographic and ecological sources need dated 1180 interpretation.','No uniform density target or automatic merge authorization.','N8 river-neighbor rules are review flags, not a full hydrological graph qualification.','Marker height/terrain samples do not prove engine pathfinding or port embarkation.']})
    dump('GLOBAL-PHYSICAL-DIAGNOSTICS.json',{'diagnostic_counts':dict(mismatch),'examples':dict(example),
        'ground_node_histogram':{gr.get(c,str(c)):n for c,n in global_ground.items()},
        'climate_node_histogram':{cl_codes.get(c,{'name':str(c)})['name']:n for c,n in global_climate.items()},
        'climate_render_bindings':list(cl.values()),'feature_semantics':constants['FEATURES'],
        'feature_counts':{ft.get(int(c),str(int(c))):int(n) for c,n in zip(*np.unique(featurecode,return_counts=True))},
        'height_transfer':{'land_max':maximum,'sea_min':minimum,'paired_tolerance_m':.01},
        'interpretation':'These observations are review candidates. Existing source differences and legal feature arrangements must be inspected before any correction.'})
    dump('TOWN-PORT-PLATFORM-AUDIT.json',{'markers':marker_records,'flags':dict(Counter(f for m in marker_records for f in m['diagnostic_flags'])),
        'marker_count':len(marker_records),'native_operations':'NONE','limits':'Physical sample and host-neighbor diagnostics only; actual movement, siege, embarkation and port consumer choice remain native tests.'})
    dump('HYDROLOGY-REVIEW-LOCATORS.json',{'status':'REVIEW_FLAGS_NOT_ADMITTED_DEFECTS','flags':hydrology_flags,
        'scope':'All selected map features, including inherited and pasted coverage. N8 graph measure does not prove missing water or a failed engine crossing.'})
    # Visual only: source height relief and region density, no generated/native raster output.
    image=Image.new('RGB',(1360,660),'#17222b'); draw=ImageDraw.Draw(image)
    sample=np.asarray(h)[::5,::5]; positive=sample>0; val=np.clip(sample/4000,0,1)
    relief=np.zeros(sample.shape+(3,),dtype=np.uint8);relief[:]=[24,48,72]
    for c,lo,hi in [(0,75,220),(1,110,215),(2,58,200)]:relief[...,c][positive]=(lo+(hi-lo)*val[positive]).astype(np.uint8)
    im=Image.fromarray(relief).resize((1320,598))
    image.paste(im,(20,35)); draw.text((20,12),'Full selected map: physical height and regional review coverage (not a finished terrain map)',fill='white')
    spec=importlib.util.spec_from_file_location('pinned_projection',M);gm=importlib.util.module_from_spec(spec);spec.loader.exec_module(gm)
    pr=json.loads((P/'inputs/projection.json').read_bytes());co=json.loads((P/'geometry-qualified/robinson_coefficients.json').read_bytes())
    for label,lon,lat in [('Southern US',-97,31),('Mexico',-101,21),('Guanacaste',-85.4,10.5),('Brittany',-3,48),('Sicily',13.5,37.5),('Nile',31,26),('Andes',-73,-5),('Central Asia',65,40)]:
        x,y=gm.forward(lon,lat,pr,co);sx=20+(x-68)/3400*1320;sy=35+(y-85)/1540*598
        if 20<=sx<1340 and 35<=sy<633:draw.ellipse((sx-3,sy-3,sx+3,sy+3),fill='#ffd580');draw.text((sx+5,sy-8),label,fill='white')
    draw.text((20,640),'Automated intake complete for every active region. Historical design, native admission and runtime checks remain tracked separately.',fill='#d0dae0')
    image.save(O/'WHOLE-MAP-COVERAGE.png')
    print(json.dumps({'counts':{'regions':len(result),'markers':len(marker_records),'physical_nodes':width*height},'diagnostics':dict(mismatch),'marker_flags':dict(Counter(f for m in marker_records for f in m['diagnostic_flags'])),'source_files_stable':len(stable),'scheduling_bands':band_summary}))

if __name__=='__main__':main()
