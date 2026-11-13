"""Explicit source-cohort and typed-owner review; military eligibility stays separate."""
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path

CONTRACT_PATH='config/1180-receiver-source-contract-v1.json'
CONTRACT_PIN={'bytes': 12258, 'sha256': '05cba9220922a7edcec77eb6b2960976c22ef57dfb5cddb07d1f8dcec44f1adf'}
CATALOGUE='config/faction-native-standard-v2.json'
SCENE='data/world/maps/campaign/imperial_campaign/descr_strat.txt'
CW='RUNTIME-REGION-CROSSWALK.json'
ASSETS='development/assets-1180-reconciliation-20261109/reconciliation.json'
EPOCHS=('donor_1180_v1_existing93','standard_1180_v2')


def need(ok,message):
    if not ok:raise ValueError(message)


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def encode(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()


def unique_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            need(key not in result,'Duplicate JSON key: '+key);result[key]=value
        return result
    return json.loads(raw,object_pairs_hook=pairs)


def checked(root,path,expected):
    target=root/path
    need(not target.is_symlink() and target.resolve().is_relative_to(root),'Source path escapes or symlinks: '+path)
    raw=target.read_bytes();need(pin(raw)==expected,'Wrong source cohort or changed input: '+path)
    return raw


def full_owner_map(catalogue):
    rows=catalogue['factions'];forward={r['legacy_native_id']:r['native_id'] for r in rows}
    need(len(rows)==len(forward)==len(set(forward.values()))==93,'Catalogue identity coverage differs')
    need(sum(k!=v for k,v in forward.items())==44,'Catalogue key changes differ')
    return forward


def native_owner(legacy,forward,epoch):
    need(epoch in EPOCHS,'Explicit supported source epoch required')
    need(legacy in forward,'Unknown legacy typed owner: '+str(legacy))
    return legacy if epoch==EPOCHS[0] else forward[legacy]


def project_references(document,spec,forward,epoch):
    """Only declared fields are projected; all other values remain exact metadata."""
    refs=[];scalar=set(spec.get('scalar_fields',[]));arrays=set(spec.get('array_fields',[]))
    def walk(value,path=''):
        if isinstance(value,dict):
            out={};masked={}
            for key,item in value.items():
                location=path+'/'+key
                if key in scalar:
                    need(isinstance(item,str),'Typed owner is not a string: '+location)
                    projected=native_owner(item,forward,epoch)
                    refs.append({'pointer':location,'legacy_owner':item,'native_owner':projected})
                    out[key]=projected;masked[key]='<typed-native-owner>'
                elif key in arrays:
                    need(isinstance(item,list),'Typed owner collection is not a list: '+location)
                    out[key]=[];masked[key]=[]
                    for index,owner in enumerate(item):
                        need(isinstance(owner,str),'Typed owner is not a string')
                        projected=native_owner(owner,forward,epoch)
                        refs.append({'pointer':location+'/'+str(index),'legacy_owner':owner,'native_owner':projected})
                        out[key].append(projected);masked[key].append('<typed-native-owner>')
                else:out[key],masked[key]=walk(item,location)
            return out,masked
        if isinstance(value,list):
            items=[walk(item,path+'/'+str(i)) for i,item in enumerate(value)]
            return [x[0] for x in items],[x[1] for x in items]
        return deepcopy(value),deepcopy(value)
    projected,masked=walk(document)
    # Re-mask the projected data using its declared target epoch, without guessing
    # the epoch from lexical overlap. This proves non-ID metadata conservation.
    def mask_projected(value):
        if isinstance(value,dict):
            return {k:('<typed-native-owner>' if k in scalar else ['<typed-native-owner>']*len(v) if k in arrays else mask_projected(v)) for k,v in value.items()}
        if isinstance(value,list):return [mask_projected(v) for v in value]
        return value
    need(mask_projected(projected)==masked,'Non-ID reference metadata changed')
    return projected,refs,pin(encode(masked))


def actor_index(actors,forward,epoch):
    result={}
    for actor in actors:
        legacy=actor['canonical_id'];key=native_owner(legacy,forward,epoch)
        need(key not in result,'Duplicate actor after typed epoch join')
        result[key]={'legacy_owner':legacy,'metadata':{k:v for k,v in actor.items() if k!='canonical_id'}}
    need(len(result)==93,'Historical actor coverage differs')
    return result


def descriptor(raw):
    headers=list(re.finditer(rb'(?m)^[ \t]*faction[ \t]+([a-z0-9_]+)',raw));result={}
    for i,h in enumerate(headers):
        key=h[1].decode();need(key not in result,'Duplicate descriptor actor')
        block=raw[h.end():headers[i+1].start() if i+1<len(headers) else len(raw)];fields={}
        for field in ('culture','religion','symbol','loading_logo'):
            m=re.search(rb'(?m)^[ \t]*'+field.encode()+rb'[ \t]+([^\r\n;]+)',block)
            need(m is not None,'Missing actor metadata: '+field);fields[field]=m[1].decode('cp1252').strip()
        result[key]=fields
    need(len(result)==93,'Descriptor actor coverage differs')
    return result


def inspect_scene(raw,ids,rebel,edu_names,crosswalk,mapping,profiles,ai_xml):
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
    need(characters==1616 and units==1624,'Selected actor/unit records differ')
    return actual,{'native_slots':93,'settlements':len(owned),'character_headers':characters,'unit_records':units,
                   'typed_character_subfaction_refs':typed_subfactions,'selection_lists':{k:len(v) for k,v in lists.items()}}


def project_typed_atoms(value,forward,before_epoch,after_epoch):
    if isinstance(value,dict):
        out={k:project_typed_atoms(v,forward,before_epoch,after_epoch) for k,v in value.items()}
        if value.get('type')=='native_faction':
            need(value.get('value') in forward,'Unknown typed native faction')
            out['value']=forward[value['value']]
            if 'epoch' in value:
                need(value['epoch']==before_epoch,'Typed actor origin epoch differs')
                out['epoch']=after_epoch
        return out
    if isinstance(value,list):return [project_typed_atoms(v,forward,before_epoch,after_epoch) for v in value]
    return deepcopy(value)


def validate_typed_evidence(report,contract,forward):
    """Validate by typed keys; array order and catalogue ordinals carry no identity."""
    old_epoch=contract['source_epochs'][EPOCHS[0]]['Assets_epoch'];new_epoch=contract['source_epochs'][EPOCHS[1]]['Assets_epoch']
    joins={}
    for row in report['owner_join']['rows']:
        old=row['before'];new=row['after'];key=old['value']
        need(key not in joins and old=={'type':'native_faction','epoch':old_epoch,'value':key},'Duplicate or mistyped owner join')
        need(key in forward and new=={'type':'native_faction','epoch':new_epoch,'value':forward[key]},'Owner collision or epoch misjoin')
        joins[key]=row
    need(set(joins)==set(forward),'Evidence owner join coverage differs')
    def indexed(name):
        out={}
        for row in report['epochs'][name]['actors']:
            ref=row['actor_ref'];need(ref=={'type':'native_faction','epoch':name,'value':ref['value']},'Actor reference type/epoch differs')
            need(ref['value'] not in out,'Duplicate evidence actor');out[ref['value']]=row
        need(len(out)==93,'Evidence actor coverage differs');return out
    before=indexed(old_epoch);after=indexed(new_epoch)
    need(set(before)==set(forward) and set(after)==set(forward.values()),'Evidence owner epoch coverage differs')
    for key in forward:
        need(project_typed_atoms(before[key],forward,old_epoch,new_epoch)==after[forward[key]],'Typed owner or non-ID actor metadata changed: '+key)
    return before,after


def evidence_context(directory,contract,inputs,epoch,forward):
    directory=Path(directory).resolve()
    checked(directory,'rejoin.py',contract['Assets_evidence']['api_pin'])
    spec=importlib.util.spec_from_file_location('dlva_pinned_assets_definition_api_v2',directory/'rejoin.py')
    api=importlib.util.module_from_spec(spec)
    previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(api)
    finally:sys.dont_write_bytecode=previous
    report=api.read_verified_report(directory/'SELECTED-EPOCH-EVIDENCE.json',contract['Assets_evidence']['report_pin'])
    before,after=validate_typed_evidence(report,contract,forward)
    old_epoch=contract['source_epochs'][EPOCHS[0]]['Assets_epoch']
    active=contract['source_epochs'][epoch]['Assets_epoch']
    receiving={path:inputs[path] for path in (SCENE,'data/export_descr_unit.txt','data/export_descr_buildings.txt','data/descr_sm_factions.txt')}
    api.verify_epoch_inputs(report,active,receiving)
    for field in ('edb_final_non_ID_changes','edu_final_non_ID_changes','sm_final_non_ID_changes','scene_final_non_ID_changes'):
        need(report['differences'][field]==0,'Assets reported non-ID migration change: '+field)
    return api,report,active,receiving,(before if active==old_epoch else after)


def review_root(root,baseline,epoch,evidence_directory):
    root=Path(root).resolve();need(epoch in EPOCHS,'Explicit supported source epoch required')
    raw=checked(root,CONTRACT_PATH,CONTRACT_PIN);contract=unique_json(raw)
    need(baseline==contract['source_reference_commit'],'Source reference commit differs')
    catalogue=unique_json(checked(root,CATALOGUE,contract['catalogue_pin']));forward=full_owner_map(catalogue)
    ids={native_owner(k,forward,epoch) for k in forward};rebel=native_owner('slave',forward,epoch)
    cohort=contract['source_epochs'][epoch];inputs={path:checked(root,path,expected) for path,expected in cohort['inputs'].items()}
    historical={path:checked(root,path,spec['pin']) for path,spec in contract['historical_reference_inputs'].items()}
    projections=[]
    for path,spec in contract['historical_reference_inputs'].items():
        if spec.get('scalar_fields') or spec.get('array_fields'):
            _,refs,metadata_pin=project_references(unique_json(historical[path]),spec,forward,epoch)
            need(len(refs)==spec['typed_reference_count'] and metadata_pin==spec['non_id_metadata_pin'],'Historical typed reference or non-ID metadata differs: '+path)
            projections.append({'source_path':path,'origin_epoch':EPOCHS[0],'target_epoch':epoch,'typed_refs':refs,
                                'non_ID_metadata_pin':metadata_pin,'eligibility_or_historical_authority_requalified':False})
    asset=unique_json(historical[ASSETS]);actors=actor_index(asset['actors'],forward,epoch)
    dss=descriptor(inputs['data/descr_sm_factions.txt']);need(set(dss)==ids,'Descriptor source epoch differs')
    for key,record in actors.items():
        need(all(record['metadata'][field]==value for field,value in dss[key].items()),'Typed actor non-ID descriptor metadata differs: '+key)
    display=unique_json(inputs['config/faction-display-names.json'])['actors']
    need(len(display)==len({r['canonical_id'] for r in display})==93 and {r['canonical_id'] for r in display}==ids,'Display actor epoch differs')
    mapping=unique_json(inputs['Ascendance_AI/canonical_mapping.json']);profiles=unique_json(inputs['Ascendance_AI/personalities.json'])
    need(set(mapping)==ids-{rebel},'Canonical AI owner epoch differs')
    edu_names={v.decode('cp1252') for v in re.findall(rb'(?m)^type[ \t]+([^\r\n]+)',inputs['data/export_descr_unit.txt'])}
    need(len(edu_names)==503,'Selected unit definition count differs')
    scene,counts=inspect_scene(inputs[SCENE],ids,rebel,edu_names,unique_json(inputs[CW]),mapping,profiles,inputs['data/descr_campaign_ai_db_ex.xml'])
    assets_api,evidence,assets_epoch,receiving,current=evidence_context(evidence_directory,contract,inputs,epoch,forward)
    queries=0
    for key,observed in scene.items():
        row=current[key]
        starting=row['starting_units']
        need(starting['records']==observed['starting_unit_records'] and
             set(starting['unique'])==set(observed['starting_unit_counts']) and
             not starting['rejected_definition_ownership'],'Evidence starting units differ from actual source: '+key)
        need(row['settlement_regions']==observed['settlement_regions'],'Evidence settlement references differ')
        for field in ('culture','religion','symbol','loading_logo'):
            need(row['descriptor'][field]==dss[key][field],'Evidence actor descriptor metadata differs: '+key)
        groups=row['definitions'];ordinary=groups['ordinary_regular_land_units'];guards=groups['bodyguard_units']
        need(len(ordinary)==row['ordinary_definition_count'] and not set(ordinary)&set(guards),'Ordinary/bodyguard definition partition differs')
        need(all(row[field] is False for field in ('TRAINED_role_admission','period_admission','recruitment_route_admission','beta_qualified')),'Definition evidence promoted to admission')
        for unit in observed['starting_unit_counts']:
            query=assets_api.typed_definition_query(evidence,epoch=assets_epoch,receiving_bytes=receiving,
                   actor_type='native_faction',actor_id=key,unit=unit,purpose='definition_ownership')
            need(query['admitted'] is False,'Definition query unexpectedly admitted a unit');queries+=1
    rows=[{'native_id':key,'historical_origin_legacy_id':actors[key]['legacy_owner'],
           'actor_non_ID_metadata_pin':pin(encode(actors[key]['metadata'])),
           'actual_descriptor_metadata':dss[key],**scene[key],
           'selected_ordinary_definition_count':current[key]['ordinary_definition_count'],
           'definition_ownership_evidence_valid':True,'TRAINED_role_admission':False,'beta_qualified':False} for key in sorted(ids)]
    return {'schema':'dlva1180-explicit-receiver-source-acceptance-review/1','result':'SOURCE_AND_DEFINITION_EVIDENCE_VALID_BETA_HELD',
       'source_contract_valid':True,'source_reference_commit':baseline,'source_epoch':epoch,'contract_pin':pin(raw),
       'actual_active_scene_path':SCENE,'counts':counts,'rows':rows,'historical_reference_projections':projections,
       'actual_source_readset':{p:pin(v) for p,v in inputs.items()},'historical_reference_readset':{p:pin(v) for p,v in historical.items()},
       'join_method':'Explicit full93 legacy/native catalogue keys; no array ordinal or lexical-overlap inference. JSON pointers locate immutable reference fields only.',
       'eligibility_owner_status':contract['eligibility_owner_status'],'Assets_evidence_epoch':assets_epoch,
       'Assets_code_and_evidence_pins':contract['Assets_evidence'],'definition_ownership_queries':queries,
       'historical_EDB_and_asset_routes_reused_as_current_eligibility':False,'classification_authority_inferred':False,
       'legacy_gate_scope':'Unchanged default gate remains historical-profile-only and must reject a mixed selected receiver. This explicit mode does not relabel its old assertions as selected-source passes.',
       'native_or_quality_or_65_description_admission':False,'native_tests':'UNRUN','source_or_runtime_writes':[]}


def markdown(report):
    return '# Explicit selected receiver source review\n\n'+report['result']+'\n\nEpoch: '+report['source_epoch']+'\n\nExact coupled source and typed-owner references validate. Military eligibility, historical authority and native qualification remain separate.\n'
