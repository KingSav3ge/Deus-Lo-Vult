"""Exact BASIC650/towns2 consumer join and coordinate-only Neka candidate.

Declared finite readset. No installed source, recursive search, global consumer
inventory, native launch, external mutation or inherited-scene transplant.
"""
from pathlib import Path
import importlib.util,json,re,copy
import numpy as np
from PIL import Image
from castle_classification_1180 import pin,digest
from audit_world_environment import region_identity

W=Path(__file__).resolve().parent;O=W/'central-plains-basic650-join-20261112-v4'
V3=W/'central-plains-composition-20261112-v3'
ROOT=Path(r'C:\Users\ian_c\Documents\DLVA\work\beta-integration-20261109')
BASE=ROOT/'builds/1180-beta-20261109-02/payload'
PLAN=ROOT/'control-plans-20261110/BASIC650-TOWNS2-222-SOURCE-01/CONTROL-PLAN.json'
NOMINATED_SCENE=Path(r'C:\Users\ian_c\Documents\Codex\2026-11-01\task-3\priority-castles-1180-27\inputs\CURRENT-SCENE.txt')
PARSER=Path(r'C:\Users\ian_c\Documents\Codex\2026-11-01\task-3\all-settlement-starts-1180-01\proposal\tools\all_settlement_starts_1180.py')
LEDGER=Path(r'C:\Users\ian_c\Documents\Codex\2026-11-01\task-3\accepted-basic650-towns2-replay-1180-22\final\FULL-1613-LEDGER.json')
PHYSICAL=Path(r'C:\Users\ian_c\Documents\Codex\2026-11-01\task-5\asset-assignment\basic650-physical-role-admission-20261110\ACCEPTED-PHYSICAL-650.json')
CHOICES=Path(r'C:\Users\ian_c\Documents\Codex\2026-11-01\task-5\asset-assignment\basic-levy-final650-20261110\GENERATOR-CHOICES-BY-REGION-650.json')
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
MAP='data/world/maps/base/map_regions.tga';CW='RUNTIME-REGION-CROSSWALK.json'
# Deliberately bounded to active campaign, named metadata and specific consumers.
NATIVE=[SCENE,CW,MAP,'data/world/maps/campaign/imperial_campaign/campaign_script.txt',
 'data/world/maps/campaign/imperial_campaign/descr_win_conditions.txt',
 'data/world/maps/campaign/imperial_campaign/descr_missions.txt','data/descr_missions.txt',
 'data/descr_campaign_db.xml','data/world/maps/base/descr_regions.txt','data/world/maps/base/descr_terrain.txt',
 'data/world/maps/base/map_features.tga','data/world/maps/base/map_trade_routes.tga',
 'data/world/maps/base/map_heights.hgt','data/world/maps/base/map_heights.tga',
 'data/world/maps/base/map_ground_types.tga','data/world/maps/base/map_roughness.tga',
 'data/export_descr_buildings.txt','data/export_descr_unit.txt',
 'data/text/imperial_campaign_regions_and_settlement_names.txt',
 'data/text/english/imperial_campaign_regions_and_settlement_names.txt',
 'data/text/imperial_campaign_regions_and_settlement_names.txt.strings.bin',
 'data/text/english/imperial_campaign_regions_and_settlement_names.txt.strings.bin',
 'data/text/imperial_campaign_regions_and_settlement_names.strings.bin']


def dump(name,value):
    (O/name).write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def patch_scene(raw):
    if digest(raw)!='b07adb4f1768318eec6387326c135abac9916f75247182698557b94f64297498':
        raise ValueError('Current BASIC650/towns2 scene drift: explicit rebase required')
    header=re.search(rb'(?m)^character\tsub_faction apachean, Neka, general, male, age 20, x (910), y (792)\r?$',raw)
    if not header:raise ValueError('Exact Neka header missing')
    edits=[{'offset':header.start(1),'before_hex':b'910'.hex(),'after_hex':b'918'.hex()},
           {'offset':header.start(2),'before_hex':b'792'.hex(),'after_hex':b'844'.hex()}]
    out=raw
    for e in reversed(edits):
        n=e['offset'];old=bytes.fromhex(e['before_hex']);new=bytes.fromhex(e['after_hex'])
        if out[n:n+len(old)]!=old:raise ValueError('Coordinate preimage changed')
        out=out[:n]+new+out[n+len(old):]
    inverse=out
    for e in reversed(edits):
        n=e['offset'];inverse=inverse[:n]+bytes.fromhex(e['before_hex'])+inverse[n+3:]
    assert inverse==raw and len(out)==len(raw)
    return out,edits


def main():
    if O.exists():raise ValueError('Preserve earlier output')
    O.mkdir()
    dump('DECLARED-READSET.json',{'native_paths':NATIVE,'external_paths':[str(p) for p in [PLAN,NOMINATED_SCENE,PARSER,LEDGER,PHYSICAL,CHOICES]],
        'scope':'Exact named files and plan keys only; absent entries are absence from this selected managed source, not global absence.'})
    planraw=PLAN.read_bytes();assert digest(planraw)=='22ddfbad8e6620729015d872cd02f83fb000bd86ecc694b3e56e42f762e5ceeb'
    plan=json.loads(planraw);data={};inventory={}
    for name in NATIVE:
        expected=plan['expected_manifest'].get(name)
        provider=PLAN.parent/'payload'/name
        if not provider.is_file():provider=BASE/name
        if expected is None:
            inventory[name]={'status':'NOT_IN_SELECTED_MANAGED_PLAN','provider_exists':provider.is_file()}
            continue
        if not provider.is_file():raise ValueError('Nominated provider missing: '+name)
        raw=provider.read_bytes();assert pin(raw)==expected,name
        data[name]=raw;inventory[name]={'status':'EXACT','provider':str(provider),'pin':pin(raw)}
    assert data[SCENE]==NOMINATED_SCENE.read_bytes()
    assert digest(PARSER.read_bytes())=='075e58c08c8730d5595e415c1011a4903559c200927552a271b99edca275cced'
    spec=importlib.util.spec_from_file_location('bounded_campaign_parser',PARSER)
    parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
    parent=json.loads((V3/'DELIVERY-MANIFEST.json').read_bytes())
    assert digest((V3/'DELIVERY-MANIFEST.json').read_bytes())=='ecbf3ee2b213b485cfaa1af91d02a5cf0e8fb234ed9a827cff5dea5a55f6072a'
    assert all(pin((W/n).read_bytes())==p for n,p in parent['files'].items())
    newmap=(V3/'adjacent-cumulative/payload'/MAP).read_bytes();newcw=(V3/'adjacent-cumulative/payload'/CW).read_bytes()
    before_cw=json.loads(data[CW]);after_cw=json.loads(newcw);by={r['index']:r for r in before_cw}
    oldrgb=np.array(Image.open(inventory[MAP]['provider']).convert('RGB'))
    from io import BytesIO
    newrgb=np.array(Image.open(BytesIO(newmap)).convert('RGB'))
    oldids=region_identity(oldrgb,before_cw);newids=region_identity(newrgb,after_cw)
    changed=np.any(oldrgb!=newrgb,axis=2);assert int(changed.sum())==3691
    regions=[by[i]['region'] for i in [1235,1302,1154]]
    def records(raw):
        out=[]
        for owner,faction in parser.faction_blocks(raw).items():
            for row in parser.character_records(faction['raw'],faction['start']):out.append({**row,'owner':owner})
        return out
    current=data[SCENE];actors=records(current);assert len(actors)==1616
    def actor_evidence(row):
        x,y=row['xy'];return {k:v for k,v in row.items() if k not in ['raw','start','end']}|{'record_pin':pin(row['raw']),
          'on_changed_cell':bool(changed[1539-y,x]),'old_region_id':int(oldids[1539-y,x]),'new_region_id':int(newids[1539-y,x])}
    affected=[r for r in actors if changed[1539-r['xy'][1],r['xy'][0]] or r['xy'] in [[910,792],[918,844]]]
    assert len(affected)==1 and affected[0]['name']=='Neka' and affected[0]['owner']=='slave'
    assert affected[0]['unit_records']==['Native Levy Archers\t\texp 0 armour 0 weapon_lvl 0']
    result,edits=patch_scene(current);after_actors=records(result)
    assert len(after_actors)==1616
    for old,new in zip(actors,after_actors):
        if old['name']=='Neka' and old['xy']==[910,792]:
            assert new['xy']==[918,844]
            assert new['raw'].replace(b'x 918, y 844',b'x 910, y 792',1)==old['raw']
        else:assert new['raw']==old['raw']
    assert re.findall(rb'(?m)^unit[^\r\n]*',result)==re.findall(rb'(?m)^unit[^\r\n]*',current)
    # Full town/army joins demonstrate failure first and exact recovery after correction.
    coverage={}
    for label,rows in [('map_only',actors),('with_coordinate_patch',after_actors)]:
        resident={}
        for row in rows:
            if row['has_army_keyword']:resident.setdefault(tuple(row['xy']),[]).append(row)
        missing=[];duplicates=[]
        for town in after_cw:
            xy=town.get('city_game_xy')
            if not town['active'] or not xy:continue
            count=len(resident.get(tuple(xy),[]))
            if count==0:missing.append(town['index'])
            if count>1:duplicates.append(town['index'])
        coverage[label]={'missing_town_armies':missing,'duplicate_town_armies':duplicates,'covered':1613-len(missing)}
    assert coverage['map_only']['missing_town_armies']==[1235]
    assert coverage['with_coordinate_patch']['covered']==1613 and not coverage['with_coordinate_patch']['duplicate_town_armies']
    resources=[]
    for match in re.finditer(rb'(?m)^resource\s+(\w+),\s*(\d+),\s*(\d+)',current):
        kind,x,y=match.groups();x=int(x);y=int(y)
        resources.append({'type':kind.decode(),'xy':[x,y],'on_changed_cell':bool(changed[1539-y,x]),'old_region_id':int(oldids[1539-y,x]),'new_region_id':int(newids[1539-y,x])})
    assert not any(r['on_changed_cell'] for r in resources)
    tokens=regions+[by[i]['settlement'] for i in [1235,1302,1154]]+['Neka','London_Province','London']
    consumer_hits={}
    text_paths=[n for n in NATIVE if n in data and n.endswith(('.txt','.xml')) and n not in [SCENE,'data/export_descr_unit.txt']]
    for name in text_paths:
        raw=data[name];text=raw.decode('utf-16') if raw[:2] in [b'\xff\xfe',b'\xfe\xff'] else raw.decode('utf-8-sig',errors='replace')
        hits=[]
        for number,line in enumerate(text.splitlines(),1):
            keys=[t for t in tokens if t.casefold() in line.casefold()]
            if keys:hits.append({'line':number,'keys':keys,'text':line[:400]})
        consumer_hits[name]=hits
    # London identity is the selected plan's existing block/text/script, held byte-exact.
    def sites(raw):
        return {s['region']:s for f in parser.faction_blocks(raw).values() for s in parser.settlements(f['raw'])}
    bs=sites(current);ns=sites(result)
    assert all(bs[k]['raw']==ns[k]['raw'] for k in bs)
    london={'region':'London_Province','settlement_block':pin(bs['London_Province']['raw']),
            'identity_policy':'Exactly the selected BASIC650/towns2 plan; alternative London-identity components are not silently selected or certified.',
            'unchanged':True}
    # Route/shoreline diagnostics are evidence, not an engine pathfinding certificate.
    route=np.array(Image.open(BytesIO(data['data/world/maps/base/map_trade_routes.tga'])).convert('RGB'))
    route_samples={}
    for x,gy in [[910,792],[918,844]]:
        y=1539-gy;route_samples[f'{x},{gy}']=np.unique(route[y-2:y+3,x-2:x+3].reshape(-1,3),axis=0).tolist()
    assert np.array_equal(np.all(oldrgb==[41,140,233],axis=2),np.all(newrgb==[41,140,233],axis=2))
    screen=parser.site_screen(next(r for r in after_cw if r['index']==1235),parser.TGA(newmap),
        parser.TGA(data['data/world/maps/base/map_ground_types.tga']),parser.HGT(data['data/world/maps/base/map_heights.hgt']),
        parser.TGA(data['data/world/maps/base/map_features.tga']))
    assert screen['pass']
    ledger_raw=LEDGER.read_bytes();ledger=json.loads(ledger_raw);entry=next(r for r in ledger if r['region']==regions[0])
    assert entry['xy']==entry['basic650_change']['xy']==[910,792]
    physical_raw=PHYSICAL.read_bytes();physical=json.loads(physical_raw)
    physical_rows=[r for r in physical['rows'] if r['region']==regions[0]]
    choices_raw=CHOICES.read_bytes();choice=json.loads(choices_raw)[regions[0]]
    amendment={'region':regions[0],'source_ledger':{'path':str(LEDGER),'pin':pin(ledger_raw)},
       'fields':[{'field':'xy','before':[910,792],'after':[918,844]},
                 {'field':'basic650_change.xy','before':[910,792],'after':[918,844]}],
       'existing_company':entry['basic650_change'],'physical_envelope':{'path':str(PHYSICAL),'pin':pin(physical_raw),'matching_rows':physical_rows},
       'choice_provider':{'path':str(CHOICES),'pin':pin(choices_raw),'matching_value':choice},
       'authority_status':'AMENDMENT_REQUEST_NOT_REISSUED_APPROVAL',
       'policy':'Unit/owner/region/band/definition and nominal budget unchanged. New scene/coordinate consumers must be rejoined by Campaigns/Integrator; no Assets/Campaigns authority is fabricated.'}
    outputs={SCENE:result,MAP:newmap,CW:newcw}
    for name,raw in outputs.items():p=O/'candidate/payload'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    dump('SOURCE-JOIN.json',{'status':'MAP_ONLY_FAILS_CURRENT_GARRISON_COORDINATE_PATCH_RESTORES_OFFLINE_JOIN',
      'plan_path':str(PLAN),'plan':pin(planraw),'reported_source_execution':plan['source_execution'],
      'nominated_scene':{'path':str(NOMINATED_SCENE),'pin':pin(current)},'parent_v3_manifest':pin((V3/'DELIVERY-MANIFEST.json').read_bytes()),
      'inventory':inventory,'parser':{'path':str(PARSER),'pin':pin(PARSER.read_bytes())},'london_identity':london,
      'native_tests':'UNRUN','installed_state_read':False,'canonical_runtime_writes':0})
    dump('ACTOR-RESOURCE-AUDIT.json',{'actors_examined':len(actors),'unit_records':len(re.findall(rb'(?m)^unit\b',current)),
      'affected_actors':[actor_evidence(r) for r in affected],'resource_records':resources,'coverage':coverage,
      'relocated_actor_after':actor_evidence(next(r for r in after_actors if r['name']=='Neka' and r['xy']==[918,844])),
      'all_other_actor_records_exact':True,'all_unit_lines_and_settlements_exact':True})
    dump('FINITE-CONSUMERS.json',{'scope':NATIVE,'text_reference_hits':consumer_hits,'route_neighbourhood_rgb':route_samples,
      'site_screen':screen,'water_mask_exact':True,'roads_and_access':'No road/route layer or road building changed; route samples do not certify engine roads/path/access.',
      'missing_scope':'Unmanaged/default engine missions, compiled localization, generated map cache and undeclared consumers remain unqualified; no global scan performed.'})
    dump('CAMPAIGNS-AMENDMENT-REQUEST.json',amendment)
    dump('COORDINATE-COMPONENT.json',{'schema':'dlva-plains-current-coordinate-component/1','current_scene_before':pin(current),
      'current_scene_after':pin(result),'edits':edits,'actor_record_before':pin(affected[0]['raw']),
      'actor_record_after':pin(next(r['raw'] for r in after_actors if r['name']=='Neka' and r['xy']==[918,844])),
      'scene_inverse_exact':True,'only_two_coordinate_fields_changed':True,'outputs':{n:pin(v) for n,v in outputs.items()},
      'native_tests':'UNRUN','historical_seat_identity':'HELD_GAMEPLAY_PROPOSAL'})
    rejected=[]
    for label,bad in [('Edited scene',current+b' '),('Old scene',data[SCENE].replace(b'x 910, y 792',b'x 911, y 792',1)),('Already relocated',result)]:
        try:patch_scene(bad)
        except ValueError:rejected.append(label)
        else:raise AssertionError('Stale scene accepted')
    dump('QA.json',{'status':'OFFLINE_CURRENT_GARRISON_JOIN_RESTORED_WITH_REMAINING_HOLDS',
      'checks':['Exact selected plan/source scene/providers','All3691 changed cells scanned for all1616 actors and resources',
                'Map-only loss of1235 local army demonstrated','Coordinate-only correction restores all1613 local armies',
                'Every other actor/unit/settlement byte-exact','Selected London identity and script/localization preserved',
                'Site screen/shoreline and finite route/mission/script/localization readset recorded','Scene inverse exact'],
      'checks_passed':8,'rejection_tests':rejected,'rejections_passed':len(rejected),
      'native_tests':'UNRUN','installed_state_read':False,'canonical_runtime_writes':0})
    print(json.dumps({'output':str(O),'scene_before':pin(current),'scene_after':pin(result),'affected_actors':[r['name'] for r in affected],
         'coverage':coverage,'site_screen':screen,'rejections':rejected},indent=2))


if __name__=='__main__':main()
