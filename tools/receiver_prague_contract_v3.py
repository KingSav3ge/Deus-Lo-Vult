"""Exact Prague17 scene successor; independent changed-scene evidence required."""
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

CONTRACT_PATH='config/1180-prague17-receiver-source-contract-v3.json'
CONTRACT_PIN={'bytes': 22045, 'sha256': '02a4ec89ee683591047afb7d05502c2baeadb5688df5daccd374bef10d8c0e55'}
SOURCE_EPOCH='standard_1180_v2_three_owner_mail_prague17_v1'
OWNER_SOURCE_EPOCH='standard_1180_v2_three_owner_mail_prague_context_v1'
NATIVE_EPOCH='standard_1180_v2'
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
UNIT='DLVA 1180 Mail Spearmen Proxy'


def need(ok,message):
    if not ok:raise ValueError(message)


def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def checked(root,path,expected):
    target=root/path
    need(not target.is_symlink() and target.resolve().is_relative_to(root),'Escaping or symlink source path: '+path)
    raw=target.read_bytes();need(pin(raw)==expected,'Wrong Prague17 source cohort or changed input: '+path)
    return raw


def load_module(root,path,expected,name):
    checked(root,path,expected);spec=importlib.util.spec_from_file_location(name,root/path)
    module=importlib.util.module_from_spec(spec);previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(module)
    finally:sys.dont_write_bytecode=previous
    return module


def transform(raw,target,inverse=False):
    need(pin(raw)==target['after' if inverse else 'before'],'Wrong scene component prerequisite')
    spans=[];shift=0;cursor=0
    for span in target['spans']:
        offset=span['offset'];old=bytes.fromhex(span['old_hex']);new=bytes.fromhex(span['new_hex'])
        need(offset>=cursor,'Overlapping source scene spans');cursor=offset+len(old)
        spans.append((offset+shift,new,old) if inverse else (offset,old,new));shift+=len(new)-len(old)
    result=bytearray(raw)
    for offset,old,new in reversed(spans):
        need(result[offset:offset+len(old)]==old,'Scene component byte span differs')
        result[offset:offset+len(old)]=new
    result=bytes(result);need(pin(result)==target['before' if inverse else 'after'],'Scene postimage differs')
    return result


def faction_blocks(raw):
    headers=list(re.finditer(rb'(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,',raw));result={}
    for i,h in enumerate(headers):
        key=h[1].decode();need(key not in result,'Duplicate faction block')
        result[key]=raw[h.start():headers[i+1].start() if i+1<len(headers) else len(raw)]
    return result


def verify_scene_chain(actual,contract,crosswalk):
    chain=contract['scene_chain'];need(chain['path']==SCENE and chain['strict_tier_prerequisite'] is True,'Tier prerequisite required')
    components=[row['component'] for row in chain['ordered_components']]
    need(len(components)==2 and all(c['schema']=='dlva-byte-component/1' and len(c['targets'])==1 for c in components),'Exact two scene components required')
    tier,garrison=[c['targets'][0] for c in components]
    need(tier['path']==garrison['path']==SCENE and tier['before']==chain['before'] and tier['after']==garrison['before']==chain['tier'] and
         garrison['after']==chain['after'],'Scene component order or tier prerequisite differs')
    tier_bytes=transform(actual,garrison,True);before=transform(tier_bytes,tier,True)
    need(transform(transform(before,tier),garrison)==actual,'Scene chain replay differs')
    previous=faction_blocks(before);current=faction_blocks(actual)
    need(set(previous)==set(current) and len(current)==93,'Scene actor context differs')
    need(all(previous[k]==current[k] for k in previous if k!='bohemia'),'Other faction body changed')
    for expression in (rb'(?m)^character[^\r\n]+',rb'(?m)^[ \t]*population[ \t]+[^\r\n]+',rb'(?m)^denari[ \t]+[^\r\n]+'):
        need(re.findall(expression,before)==re.findall(expression,actual),'Actor/population/treasury bytes changed')
    unit_pattern=rb'(?m)^[ \t]*unit[ \t]+[^\r\n]+'
    old_units=re.findall(unit_pattern,before);tier_units=re.findall(unit_pattern,tier_bytes);new_units=re.findall(unit_pattern,actual)
    need(len(old_units)==1624 and old_units==tier_units and len(new_units)==1628,'Original unit records or count differ')
    need(len(garrison['spans'])==1 and garrison['spans'][0]['old_hex']=='','Garrison must be a single exact insertion')
    inserted=bytes.fromhex(garrison['spans'][0]['new_hex']);added=re.findall(unit_pattern,inserted)
    need(len(added)==4,'Exactly four additions required')
    insertion=garrison['spans'][0]['offset'];at=len(re.findall(unit_pattern,tier_bytes[:insertion]))
    need(new_units==old_units[:at]+added+old_units[at:],'Original unit line order changed')
    prague=contract['Prague'];need(prague['actor_ref']=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':'bohemia'},'Wrong Prague actor contract')
    h=bytes.fromhex(prague['retained_character_header_hex']);prefix=bytes.fromhex(prague['retained_header_and_first_guard_hex'])
    need(previous['bohemia'].count(prefix)==current['bohemia'].count(prefix)==1,'Retained local character/first guard differs')
    # Given names recur elsewhere: political owner and complete local header are required.
    block=current['bohemia'];start=block.index(h);next_character=re.search(rb'(?m)^character[ \t]+',block[start+len(h):])
    end=start+len(h)+next_character.start() if next_character else len(block)
    force=[x.decode('cp1252') for x in re.findall(rb'(?m)^unit[ \t]+([^\r\n]+)',block[start:end])]
    need(force==prague['expected_force_records'],'Prague retained/appended force order differs')
    settlements=list(re.finditer(rb'(?ms)^settlement\s*\n\{(.*?)^\}',block))
    matches=[m[1] for m in settlements if re.search(rb'(?m)^[ \t]*region[ \t]+'+prague['site_region'].encode()+rb'\s*$',m[1])]
    need(len(matches)==1,'Prague settlement association differs');site=matches[0]
    for pattern in (rb'(?m)^[ \t]*level[ \t]+large_town\s*$',rb'(?m)^[ \t]*population[ \t]+400\s*$',rb'(?m)^[ \t]*type[ \t]+core_building[ \t]+wooden_wall\s*$'):
        need(re.search(pattern,site),'Explicit Prague tier/core/population prerequisite differs')
    town=next(row for row in crosswalk if row['region']==prague['site_region'])
    xy=re.search(rb'\bx ([0-9]+), y ([0-9]+)',h);need(xy is not None and [int(xy[1]),int(xy[2])]==town['city_game_xy'],'Retained actor/Prague marker join differs')
    return {'strict_tier_then_garrison':True,'before':pin(before),'tier':pin(tier_bytes),'after':pin(actual),
        'character_headers_preserved':1616,'original_unit_records_preserved':1624,'final_unit_records':1628,
        'other92_faction_bytes_exact':True,'all_populations_and_treasuries_exact':True,'retained_actor_header':h.decode('cp1252'),
        'Prague_force_records':force,'Prague_population':400,'Prague_level':'large_town','Prague_core':'wooden_wall',
        'campaign_placement_rule_uses_optional_multiplayer_era':False,'native_or_quality_or_cost_admission':False}


def tuple_context(root,baseline,epoch):
    root=Path(root).resolve();need(epoch==SOURCE_EPOCH,'Explicit Prague17 source epoch required')
    contract=json.loads(checked(root,CONTRACT_PATH,CONTRACT_PIN));need(contract['source_epoch']==epoch and contract['source_reference_commit']==baseline,'Source epoch or reference differs')
    dep=contract['predecessor'];load_module(root,dep['military_helper_path'],dep['military_helper_pin'],'unchanged_military_v2')
    military=json.loads(checked(root,dep['military_contract_path'],dep['military_contract_pin']))
    base=load_module(root,dep['base_helper_path'],dep['base_helper_pin'],'unchanged_receiver_v1')
    historical_contract=base.unique_json(checked(root,dep['base_contract_path'],dep['base_contract_pin']))
    inputs={p:checked(root,p,expected) for p,expected in contract['actual_source_inputs'].items()}
    need(len(inputs)==25 and set(inputs)==set(military['actual_source_inputs']),'Exact25 current source path set required')
    need([p for p in military['actual_source_inputs'] if military['actual_source_inputs'][p]!=pin(inputs[p])]==[SCENE],'Only scene may differ from accepted military tuple')
    need(military['actual_source_inputs'][SCENE]==contract['scene_chain']['before'],'Wrong military scene prerequisite')
    catalogue=base.unique_json(inputs[base.CATALOGUE]);forward=base.full_owner_map(catalogue);ids=set(forward.values())
    need(contract['native_identity_epoch']==NATIVE_EPOCH and base.pin(inputs[base.CATALOGUE])==historical_contract['catalogue_pin'],'Native identity namespace/catalogue changed')
    projections=[];historical={}
    for path,record in historical_contract['historical_reference_inputs'].items():
        historical[path]=checked(root,path,record['pin'])
        if record.get('scalar_fields') or record.get('array_fields'):
            _,refs,metadata=base.project_references(base.unique_json(historical[path]),record,forward,NATIVE_EPOCH)
            need(len(refs)==record['typed_reference_count'] and metadata==record['non_id_metadata_pin'],'Historical typed metadata changed')
            projections.append({'path':path,'typed_refs':refs,'non_ID_metadata_pin':metadata,'historical_authority_requalified':False})
    actors=base.actor_index(base.unique_json(historical[base.ASSETS])['actors'],forward,NATIVE_EPOCH);dss=base.descriptor(inputs['data/descr_sm_factions.txt'])
    need(set(dss)==ids,'Descriptor actor epoch differs')
    for key,actor in actors.items():need(all(actor['metadata'][field]==value for field,value in dss[key].items()),'Actor non-ID descriptor metadata differs')
    display=base.unique_json(inputs['config/faction-display-names.json'])['actors'];need(len(display)==len({x['canonical_id'] for x in display})==93 and {x['canonical_id'] for x in display}==ids,'Display identity epoch differs')
    edu={x.decode('cp1252') for x in re.findall(rb'(?m)^type[ \t]+([^\r\n]+)',inputs['data/export_descr_unit.txt'])};need(len(edu)==504 and UNIT in edu,'Unit definition set differs')
    cw=base.unique_json(inputs[base.CW]);mapping=base.unique_json(inputs['Ascendance_AI/canonical_mapping.json']);profiles=base.unique_json(inputs['Ascendance_AI/personalities.json'])
    need(set(mapping)==ids-{forward['slave']},'AI actor epoch differs')
    scene,counts=inspect_current_scene(inputs[SCENE],ids,forward['slave'],edu,cw,mapping,profiles,inputs['data/descr_campaign_ai_db_ex.xml'])
    scene_proof=verify_scene_chain(inputs[SCENE],contract,cw)
    need(scene['bohemia']['starting_unit_counts'].get(UNIT)==2 and sum(row['starting_unit_counts'].get(UNIT,0) for row in scene.values())==2,'Unexpected proxy placement count or owner')
    return {'contract':contract,'inputs':inputs,'base':base,'forward':forward,'actors':actors,'scene':scene,'counts':counts,'descriptor':dss,'historical_projections':projections,'scene_proof':scene_proof}


def inspect_tuple(root,baseline,epoch):
    c=tuple_context(root,baseline,epoch)
    return {'schema':'dlva-prague17-source-preflight/1','result':'PRAGUE17_IDENTITIES_AND_ORDERED_SCENE_VALID_SEMANTIC_REVIEW_REQUIRED',
        'source_epoch':SOURCE_EPOCH,'native_identity_epoch':NATIVE_EPOCH,'counts':c['counts'],
        'actual_source_readset':{p:pin(b) for p,b in c['inputs'].items()},'historical_reference_projections':c['historical_projections'],
        'scene_proof':c['scene_proof'],'source_semantic_placement_evidence_accepted':False,'definition_ownership_queries':0,
        'new_named_actor_added':False,'optional_multiplayer_era_is_campaign_placement_rule':False,'native_or_quality_or_recruitment_admission':False,
        'source_writes':[],'native_tests':'UNRUN'}


def validate_epoch_relationship(contract,interface,report):
    relation=contract['epoch_relationship'];evidence=contract['Assets_evidence']
    need(relation['schema']=='dlva-prague17-explicit-consumer-owner-source-epoch/1','Wrong epoch relationship schema')
    need(relation['consumer_source_epoch']=={'type':'source_epoch','value':SOURCE_EPOCH} and contract['source_epoch']==SOURCE_EPOCH,'Consumer source epoch relationship differs')
    need(relation['owner_source_epoch']=={'type':'source_epoch','value':OWNER_SOURCE_EPOCH} and
         evidence['owner_source_epoch']==interface['source_epoch']==report['source_epoch']==OWNER_SOURCE_EPOCH,'Owner source epoch relationship differs')
    need(relation['native_faction_epoch']=={'type':'native_faction_epoch','value':NATIVE_EPOCH} and
         contract['native_identity_epoch']==interface['native_faction_epoch']==report['native_faction_epoch']==NATIVE_EPOCH,'Native faction epoch differs')
    need(relation['same_exact_readset']==contract['actual_source_inputs']==evidence['receiving_readset']==interface['cohort']==report['cohort'],'Exact source epoch input relationship differs')
    need(relation['source_provider_manifest']==contract['source_provider_acceptance']==interface['source_provider_manifest']==report['source_inputs']['accepted_provider_manifest'],'Accepted military provider relationship differs')
    need(interface['reader']==evidence['api_pin']|{'path':evidence['api_path']} and interface['report']==evidence['report_pin']|{'path':evidence['report_path']},'Interface reader/report pin differs')
    need(interface['all_quality_history_recruitment_native_approval'] is False and interface['other_placement_holds_unchanged'] is True,'Owner admission boundary changed')


def actual_force_locators(c):
    raw=c['inputs'][SCENE];headers=list(re.finditer(rb'(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,',raw))
    faction=next(h for h in headers if h[1]==b'bohemia');end=next((h.start() for h in headers if h.start()>faction.start()),len(raw))
    h=bytes.fromhex(c['contract']['Prague']['retained_character_header_hex']);block=raw[faction.start():end]
    need(block.count(h)==1,'Ambiguous retained Bohemian source header');start=faction.start()+block.index(h)
    header=re.match(rb'character[ \t]+[^\r\n]*\r?\n',raw[start:end]);need(header is not None,'Missing exact source header line')
    next_header=re.search(rb'(?m)^character[ \t]+',raw[start+len(header[0]):end]);stop=start+len(header[0])+next_header.start() if next_header else end
    force=raw[start:stop];pattern=rb'(?m)^unit[ \t]+(.+?)[ \t]+exp[ \t]+(\d+)[ \t]+armour[ \t]+(\d+)[ \t]+weapon_lvl[ \t]+(\d+)[ \t]*\r?\n'
    rows=[]
    for match in re.finditer(pattern,force):
        rows.append({'actor_ref':{'type':'native_faction','epoch':NATIVE_EPOCH,'value':'bohemia'},'region':'Prague_Province',
            'commander_header_sha256':pin(header[0])['sha256'],'commander_header_pin':pin(header[0]),
            'record_ref':{'type':'source_unit_record','scene_sha256':pin(raw)['sha256'],'byte_offset':start+match.start(),**pin(match[0])},
            'unit':match[1].decode('cp1252'),'experience':int(match[2]),'armour':int(match[3]),'weapon_lvl':int(match[4])})
    need(len(rows)==5 and [r['unit'] for r in rows]==['NE Bodyguard','Peasants','Peasants',UNIT,UNIT],'Exact finite force differs')
    return rows


def validate_source_context(c,interface,report):
    need(report['status']=='EXACT_SOURCE_CONTEXT_VERIFIED_ADMISSION_HELD','Owner context status changed')
    contexts=report['actor_contexts'];need(set(contexts)==set(c['forward'].values()) and len(contexts)==93,'Political actor source set differs')
    for actor,fields in contexts.items():
        need(fields=={k:c['descriptor'][actor][k] for k in ('culture','religion')},'Actor non-ID culture/religion context differs')
    need(len(report['units'])==504,'Definition cohort differs')
    preservation=report['preservation']
    need(preservation['factions']==93 and preservation['other_faction_bodies_byte_exact']==92 and
         preservation['character_headers_before_after']==[1616,1616] and preservation['other_source_forces_byte_exact']==1615 and
         preservation['original_unit_records_retained']==1624 and preservation['unit_records_before_after']==[1624,1628] and
         preservation['settlement_regions']==c['counts']['settlements']==1613 and preservation['all_populations_and_treasuries_unchanged'] is True and
         preservation['all1628_unit_definition_ownership_joins'] is True and preservation['unit_definitions_unchanged']==504,'Retained scene context or ownership differs')
    transition=report['scene_transition'];proof=c['scene_proof']
    need(transition['before']==proof['before'] and transition['tier_only']==proof['tier'] and transition['final']==proof['after'] and
         transition['ordered_component_replay_and_inverse'] is True,'Strict scene tier/append prerequisite differs')
    need(transition['tier_changes']==[['village','large_town'],['wooden_pallisade','wooden_wall']] and
         transition['four_record_append']['bytes']==218 and transition['Prague_final']['population']==400 and transition['Prague_final']['owner']=='bohemia' and
         transition['Prague_final']['kind']=='city' and transition['Prague_final']['level']=='large_town' and transition['Prague_final']['core_level']=='wooden_wall','Prague tier or force context differs')
    actual=actual_force_locators(c)
    def key(row):return row['record_ref']['scene_sha256'],row['record_ref']['byte_offset']
    observed={key(row):row for row in actual};owner={};interface_rows={}
    for row in report['Prague_placements']:
        need(key(row) not in owner,'Duplicate source placement locator');owner[key(row)]=row
    for row in interface['Prague_source_placement_locators']:
        need(key(row) not in interface_rows,'Duplicate interface source locator');interface_rows[key(row)]=row
    need(set(owner)==set(interface_rows)==set(observed) and len(owner)==5,'Five source locator set differs')
    for k,row in observed.items():
        item=owner[k];ref=interface_rows[k]
        need(item['actor_ref']==ref['actor_ref']==row['actor_ref'] and item['region']==ref['region']==row['region'] and
             item['unit']==ref['unit']==row['unit'] and item['record_ref']==ref['record_ref']==row['record_ref'],'Placement political/region/unit/source-byte join differs')
        need(item['commander_ref']['type']=='source_character_header' and item['commander_ref']['pin']==row['commander_header_pin'] and
             item['commander_ref']['pin']['sha256']==ref['commander_header_sha256']==row['commander_header_sha256'] and
             item['commander_ref']['historical_person_admission'] is False,'Exact source header locator differs')
        need(all(item[f]==row[f] for f in ('experience','armour','weapon_lvl')) and item['new_record']==(row['unit']!='NE Bodyguard'),'Retained/appended unit attributes differ')
        need(item['era_fields_are_campaign_placement_gate'] is False and item['quality_or_native_admission'] is False,'Optional era or source record promoted to admission')
    need(report['nominal_force']==c['contract']['Prague']['nominal_force_producer_reference'] and
         report['owner_reported_existing_wage_base_separate']==200 and report['measured_engine_charge_or_economics'] is None,'Nominal/wage/measured boundary differs')
    totals={field:sum(row[field] for row in owner.values()) for field in ('nominal_men','replacement_value','nominal_upkeep')};totals['companies']=len(owner)
    need(totals==report['nominal_force'] and owner[min(owner,key=lambda k:k[1])]['definition_group']=='bodyguard_units','Finite source force accounting/bodyguard partition differs')
    need(report['recruitment_context']['EDB_pin']==pin(c['inputs']['data/export_descr_buildings.txt']) and
         report['recruitment_context']['mail_proxy_recruit_lines']==0 and report['recruitment_context']['conditions_evaluated'] is False,'Recruitment scope changed')
    return actual


def evidence_context(c,directory):
    directory=Path(directory).resolve();e=c['contract']['Assets_evidence'];need(e['status']=='VERIFIED_AND_JOINED','Changed-scene Assets evidence not joined')
    seal=json.loads(checked(directory,e['seal_path'],e['seal_pin']))
    for path,pin_key in (('api_path','api_pin'),('report_path','report_pin'),('interface_path','interface_pin')):
        need(seal['files'][e[path]]==e[pin_key],'Sealed owner input pin differs')
    interface=json.loads(checked(directory,e['interface_path'],e['interface_pin']))
    checked(directory,e['report_path'],e['report_pin'])
    api=load_module(directory,e['api_path'],e['api_pin'],'pinned_prague_context_reader')
    report=api.read_verified_report(directory/e['report_path'],e['report_pin'])
    validate_epoch_relationship(c['contract'],interface,report)
    api.verify_inputs(report,OWNER_SOURCE_EPOCH,NATIVE_EPOCH,c['inputs'])
    return api,report,validate_source_context(c,interface,report)


def review_root(root,baseline,epoch,evidence_directory):
    c=tuple_context(root,baseline,epoch);api,report,locators=evidence_context(c,evidence_directory)
    definitions=[];placements=[];definition_index={}
    for actor,context in c['scene'].items():
        for unit in context['starting_unit_counts']:
            q=api.definition_query(report,source_epoch=OWNER_SOURCE_EPOCH,native_faction_epoch=NATIVE_EPOCH,receiving_bytes=c['inputs'],
                actor_type='native_faction',actor_id=actor,unit=unit,purpose='definition_ownership')
            need(q['actor_ref']=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':actor} and q['source_epoch']==OWNER_SOURCE_EPOCH and
                 q['era_fields_are_campaign_placement_gate'] is False and q['quality_history_recruitment_native_admission'] is False,'Definition source query scope differs')
            definitions.append(q)
            definition_index[actor,unit]=q
    for row in locators:
        q=api.placement_query(report,source_epoch=OWNER_SOURCE_EPOCH,native_faction_epoch=NATIVE_EPOCH,receiving_bytes=c['inputs'],
            actor_type='native_faction',actor_id=row['actor_ref']['value'],region=row['region'],commander_header_sha256=row['commander_header_sha256'],
            record_offset=row['record_ref']['byte_offset'],unit=row['unit'],purpose='source_placement')
        need(q['observed_in_exact_source'] is True and q['source_epoch']==OWNER_SOURCE_EPOCH and q['placement_or_quality_history_recruitment_native_admission'] is False and
             q['era_fields_are_campaign_placement_gate'] is False,'Observed placement query promoted to admission')
        need(q['definition_pin']==definition_index[row['actor_ref']['value'],row['unit']]['definition_pin'],'Observed record/definition pin differs')
        placements.append(q)
    return {'schema':'dlva-prague17-source-consumer-review/3','result':'SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD','source_contract_valid':True,
        'source_semantic_placement_evidence_accepted_for_observation_only':True,'source_epoch':SOURCE_EPOCH,'Assets_source_epoch':OWNER_SOURCE_EPOCH,'native_faction_epoch':NATIVE_EPOCH,
        'epoch_relationship':c['contract']['epoch_relationship'],'contract_pin':CONTRACT_PIN,'source_reference_commit':baseline,'counts':c['counts'],
        'actual_source_readset':{p:pin(b) for p,b in c['inputs'].items()},'historical_reference_projections':c['historical_projections'],'scene_proof':c['scene_proof'],
        'definition_ownership_queries':len(definitions),'finite_Prague_placement_queries':len(placements),'definition_source_results':definitions,'Prague_source_placements':placements,
        'nominal_force':report['nominal_force'],'existing_wage_base_separate':200,'measured_engine_charge_or_economics':None,
        'Assets_evidence_pins':c['contract']['Assets_evidence'],'retained_original_unit_records':1624,'new_named_actor_added':False,
        'optional_multiplayer_era_is_campaign_placement_rule':False,'TRAINED_quality_history_recruitment_or_native_admission':False,'beta_qualified':False,
        'Karak_Schwerin_and_other_placements':'HELD_UNCHANGED','source_or_runtime_writes':[],'native_tests':'UNRUN'}


def markdown(report):return '# Prague17 source context review\n\n'+report['result']+'\n\nExact tier prerequisite, retained forces and five scene-qualified source records verified. Source observation only; no quality, optional-era placement rule, measured economics or native admission.\n'


# Separate strict1628 parser; the original v1 function remains unchanged.
def inspect_current_scene(raw,ids,rebel,edu_names,crosswalk,mapping,profiles,ai_xml):
    need(re.search(rb'(?m)^start_date[ \t]+1180[ \t]+summer\s*$',raw),'Opening scene changed')
    lists={};seen=[]
    for name in ('playable','unlockable','nonplayable'):
        match=re.search(rb'(?ms)^'+name.encode()+rb'\s*\n(.*?)^end\s*$',raw);need(match is not None,'Missing selection list')
        values=[line.split(b';',1)[0].strip().decode() for line in match[1].splitlines() if line.split(b';',1)[0].strip()]
        lists[name]=values;seen+=values
    need(len(seen)==len(set(seen))==93 and set(seen)==ids,'Selection source epoch differs')
    need(rebel not in lists['playable']+lists['unlockable'],'Rebel command selectable')
    headers=list(re.finditer(rb'(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,',raw));actual={};owned={};characters=units=0;typed_subfactions=0
    labels=set(re.findall(rb'<faction_ai_label\s+name="([^"]+)"',ai_xml))
    towns={row['region']:row for row in crosswalk if row.get('active') and not row.get('wasteland') and row.get('city_game_xy')}
    need(len(towns)==1613,'Crosswalk source coverage differs')
    for i,h in enumerate(headers):
        owner=h[1].decode();need(owner not in actual and owner in ids,'Body actor epoch differs')
        block=raw[h.end():headers[i+1].start() if i+1<len(headers) else len(raw)]
        regions=[v.decode() for v in re.findall(rb'(?m)^[ \t]*region[ \t]+([^\s;]+)',block)]
        for region in regions:
            need(region in towns and region not in owned,'Unknown or repeated settlement')
            metadata_owner=towns[region].get('owner')
            need(not metadata_owner or metadata_owner==owner,'Nonblank crosswalk owner epoch differs')
            owned[region]=owner
        chars=re.findall(rb'(?m)^character[ \t]+[^\r\n]+',block)
        for header in chars:
            for value in re.findall(rb'\bsub_faction[ \t]+([a-z0-9_]+)',header):
                need(value.decode() in ids,'Character sub_faction epoch differs');typed_subfactions+=1
        unit_names=[v.decode('cp1252').strip() for v in re.findall(rb'(?m)^[ \t]*unit[ \t]+(.+?)[ \t]+exp[ \t]+',block)]
        need(all(name in edu_names for name in unit_names),'Starting unit definition absent')
        if owner!=rebel:
            need(owner in mapping and mapping[owner] in profiles,'AI typed owner/profile join differs')
            label=re.search(rb'(?m)^ai_label[ \t]+([^\s;]+)',block)
            need(label is not None and label[1]==('asc_'+mapping[owner]).encode() and label[1] in labels,'AI label binding differs')
        characters+=len(chars);units+=len(unit_names)
        actual[owner]={'settlement_count':len(regions),'settlement_regions':regions,'character_headers':len(chars),'starting_unit_records':len(unit_names),
                       'starting_unit_counts':dict(Counter(unit_names))}
    need(set(actual)==ids and set(owned)==set(towns),'Scene body/crosswalk coverage differs')
    need(characters==1616 and units==1628,'Selected actor/unit records differ')
    return actual,{'native_slots':93,'settlements':len(owned),'character_headers':characters,'unit_records':units,
                   'typed_character_subfaction_refs':typed_subfactions,'selection_lists':{k:len(v) for k,v in lists.items()}}
