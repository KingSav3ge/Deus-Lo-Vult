"""Verify exact map amendments and reconstruct the sealed V3 raster bytes."""
import argparse
import copy
import hashlib
import io
import json
from pathlib import Path
import numpy as np
from PIL import Image
from verify_faction_display_names import historical_native_manifest

ROOT=Path(__file__).resolve().parents[1]
RUNTIME_RECEIPT='validation/runtime-map-compatibility/changes.json'


class InvalidPixelLedger(ValueError):
    def __init__(self, code, name, **details):
        super().__init__(f'{name}: {code}')
        self.diagnostic = {'code': code, 'receipt': RUNTIME_RECEIPT, 'map': name, **details}


def validated_pixel_rows(name, item, image):
    rows = item.get('pixel_changes') if type(item) is dict else None
    if type(rows) is not list:
        raise InvalidPixelLedger('V3_PIXEL_LEDGER_SHAPE', name, field='pixel_changes')
    height, width = image.shape[:2]
    seen = set()
    for index, row in enumerate(rows):
        if type(row) is not dict:
            raise InvalidPixelLedger('V3_PIXEL_ROW_SHAPE', name, row_index=index)
        point = row.get('image_xy')
        if type(point) is not list or len(point) != 2 or any(type(v) is not int for v in point):
            raise InvalidPixelLedger('V3_PIXEL_COORDINATE_SHAPE', name, row_index=index, field='image_xy')
        # The receipt uses [column, row] from the top-left decoded image.
        x, y = point
        location = {'row_index': index, 'image_xy': point}
        if not (0 <= x < width and 0 <= y < height):
            raise InvalidPixelLedger('V3_PIXEL_COORDINATE_OUT_OF_BOUNDS', name,
                                     **location, field='image_xy', image_size=[width, height])
        if (x, y) in seen:
            raise InvalidPixelLedger('V3_PIXEL_DUPLICATE_COORDINATE', name, **location, field='image_xy')
        seen.add((x, y))
        for field in ('before_RGB', 'after_RGB'):
            rgb = row.get(field)
            if type(rgb) is not list or len(rgb) != 3 or any(type(v) is not int or not 0 <= v <= 255 for v in rgb):
                raise InvalidPixelLedger('V3_PIXEL_RGB_SHAPE', name, **location, field=field)
        actual = image[y, x].tolist()
        if actual != row['after_RGB']:
            raise InvalidPixelLedger('V3_PIXEL_POSTIMAGE_MISMATCH', name, **location, field='after_RGB',
                                     declared_RGB=row['after_RGB'], actual_RGB=actual)
    return rows


def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def verify(root=ROOT):
    checks={}
    def check(key,value):checks[key]=bool(value)
    proof=read(root/RUNTIME_RECEIPT)
    oldroot=root/'reference-only/runtime-map-baseline'
    old=read(oldroot/'CURRENT-BUILD.json');current=read(root/'CURRENT-BUILD.json')
    region_amendment=None
    if current.get('region_map_amendment'):
        from verify_region_map_amendment import reconstruct
        region_amendment=reconstruct(root)
        check('region_amendment_reconstructs_exact_b3',
              region_amendment.report['status']=='PASS_EXACT_B3_MAP_ROLLBACK')
    base=root/'data/world/maps/base'
    successor=None
    if current.get('map_refinement'):
        from verify_map_refinement import RECEIPT, restore_predecessor, tga_bytes, verify as verify_successor
        successor=verify_successor(root)
        check('successor_delta_reconstructs_exact_runtime_predecessor',successor['status']=='PASS')
        if successor['status']!='PASS':
            return {'status':'FAIL','checks':checks,'successor':successor,'runtime_playability_verified':False}
        successor_receipt=read(root/RECEIPT)
    arrays={}
    for name,item in proof['maps'].items():
        image=np.asarray(Image.open(base/name).convert('RGB'));arrays[name]=image
        check(name+'_current_matches_native_manifest',digest(base/name)==current['native_data']['world/maps/base/'+name]['sha256'])
        if region_amendment and name=='map_regions.tga':
            image=np.asarray(Image.open(io.BytesIO(region_amendment.regions)).convert('RGB'))
            predecessor_sha=hashlib.sha256(region_amendment.regions).hexdigest()
        elif region_amendment and region_amendment.features is not None and name=='map_features.tga':
            image=np.asarray(Image.open(io.BytesIO(region_amendment.features)).convert('RGB'))
            if successor:
                image=restore_predecessor(image,successor_receipt)
                predecessor_sha=hashlib.sha256(tga_bytes(image)).hexdigest()
            else:
                predecessor_sha=hashlib.sha256(region_amendment.features).hexdigest()
        elif successor and name=='map_features.tga':
            try:
                image=restore_predecessor(image,successor_receipt)
            except ValueError:
                return {'status':'FAIL','checks':checks,'successor':successor,'runtime_playability_verified':False}
            predecessor_sha=hashlib.sha256(tga_bytes(image)).hexdigest()
        else:
            predecessor_sha=digest(base/name)
        try:
            rows = validated_pixel_rows(name, item, image)
        except InvalidPixelLedger as error:
            return {'status':'FAIL','checks':checks,'diagnostic':error.diagnostic,'successor':successor,
                    'region_amendment':region_amendment.report if region_amendment else None,
                    'runtime_playability_verified':False}
        check(name+'_runtime_amendment_sha256',predecessor_sha==item['current_sha256'])
        restored=image.copy()
        for row in rows:
            x,y=row['image_xy']
            restored[y,x]=row['before_RGB']
        out=io.BytesIO();Image.fromarray(restored).save(out,format='TGA',compression=None)
        check(name+'_reconstructs_exact_sealed_source',hashlib.sha256(out.getvalue()).hexdigest()==item['baseline_sha256']==old['native_data']['world/maps/base/'+name]['sha256'])
    historical=historical_native_manifest(root,current['native_data'])
    changed={k for k,v in historical.items() if v!=old['native_data'].get(k)}
    change_check=('only_two_map_amendments_after_verified_naming_delta'
                  if current.get('faction_display_names') else 'only_two_declared_native_files_changed')
    check(change_check,set(current['native_data'])==set(old['native_data']) and changed=={'world/maps/base/map_regions.tga','world/maps/base/map_features.tga'})
    regions=arrays['map_regions.tga'];features=(np.asarray(Image.open(io.BytesIO(region_amendment.features)).convert('RGB'))
            if region_amendment and region_amendment.features is not None else arrays['map_features.tga']);h,w=regions.shape[:2]
    check('exact_region_and_feature_delta_counts',len(proof['maps']['map_regions.tga']['pixel_changes'])==4 and len(proof['maps']['map_features.tga']['pixel_changes'])==546)
    check('features_only_remove_blue_pixels',all(r['before_RGB']==[0,0,255] and r['after_RGB']==[0,0,0] for r in proof['maps']['map_features.tga']['pixel_changes']))
    check('canvas_town_and_port_counts',(w,h)==(4080,2040) and int(np.all(regions==0,axis=2).sum())==1844 and int(np.all(regions==255,axis=2).sum())==625)
    check('PNG_matches_native_TGA',np.array_equal(regions,np.asarray(Image.open(root/'map_regions.native.png').convert('RGB'))))
    sourcecw=read(oldroot/'CURRENT-REGION-CROSSWALK.json');expected=copy.deepcopy(sourcecw)
    for p in proof['port_selections']:next(r for r in expected if r['region']==p['region'])['ports_game_xy']=[p['kept_port_game_xy']]
    town=proof['town_anchor'];next(r for r in expected if r['region']==town['region'])['city_game_xy']=town['runtime_city_game_xy']
    actual=(json.loads(region_amendment.crosswalk) if region_amendment
            else read(root/'CURRENT-REGION-CROSSWALK.json'))
    check('crosswalk_has_only_approved_marker_edits',actual==expected)
    check('at_most_one_port_per_region',all(len(r['ports_game_xy'])<=1 for r in actual))
    original_contract=read(oldroot/'REGION-COUNT-CONTRACT.json');expected_contract=copy.deepcopy(original_contract)
    expected_contract['schema_version']=4;expected_contract['expected_counts'].update({'port_markers':625,'existing_port_markers':610})
    pins=[]
    for row in expected_contract['baseline_marker_pins']:
        if any(row['region']==p['region'] and row['kind']=='port' and row['game_xy']==p['removed_secondary_marker_game_xy'] for p in proof['port_selections']):continue
        if row['kind']=='port' and any(row['region']==p['region'] for p in proof['port_selections']):row['port_ordinal']=0
        if row['region']==town['region'] and row['kind']=='city':row['game_xy']=town['runtime_city_game_xy']
        pins.append(row)
    expected_contract['baseline_marker_pins']=pins
    expected_contract['runtime_marker_amendments']='validation/runtime-map-compatibility/changes.json'
    expected_contract['original_sealed_contract']='reference-only/runtime-map-baseline/REGION-COUNT-CONTRACT.json'
    actual_contract=(json.loads(region_amendment.region_contract)
                     if region_amendment and region_amendment.region_contract is not None
                     else read(root/'REGION-COUNT-CONTRACT.json'))
    check('sealed_marker_contract_has_only_explicit_amendments',actual_contract==expected_contract)
    check('original_547_owner_editor_scenario_exact',digest(root/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt')==original_contract['scenario_sha256'])
    # Audit the same cardinal routing graph which caused the native recursion.
    code=features[:,:,0].astype(np.uint32)*65536+features[:,:,1].astype(np.uint32)*256+features[:,:,2]
    def graph(colors):
        y,x=np.where(np.isin(code,list(colors)));nodes={int(yy)*w+int(xx) for yy,xx in zip(y,x)}
        unseen=set(nodes);components=edges=0;maxdegree=0
        while unseen:
            components+=1;stack=[unseen.pop()]
            while stack:
                p=stack.pop();neighbors=[q for q in (p-w,p+w,p-1 if p%w else -1,p+1 if p%w<w-1 else -1) if q in nodes]
                edges+=len(neighbors);maxdegree=max(maxdegree,len(neighbors))
                for q in neighbors:
                    if q in unseen:unseen.remove(q);stack.append(q)
        return components,edges//2-len(nodes)+components,maxdegree
    full=graph({0xff,0xffff,0xff00,0xffffff});transit=graph({0xff,0xffff})
    check('river_components_preserved_and_crossroads_absent',full[0]==660 and full[2]<=3)
    check('blue_cyan_transit_is_acyclic',transit[1]==0)
    return {'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'successor':successor,
            'region_amendment':region_amendment.report if region_amendment else None,
            'runtime_playability_verified':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);a=p.parse_args()
    r=verify(a.root.resolve());print(json.dumps(r,indent=2));raise SystemExit(r['status']!='PASS')
