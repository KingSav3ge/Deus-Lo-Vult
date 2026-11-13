"""Strict three-owner source tuple; independent Assets evidence is mandatory."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

CONTRACT_PATH='config/1180-military-three-owner-source-contract-v2.json'
CONTRACT_PIN={'bytes': 22586, 'sha256': '9386e09a69199cf7c988ea2a3c292a36eedbdc3a3397be37eb3ba465c200116c'}
SOURCE_EPOCH='standard_1180_v2_three_owner_mail_private_v1'
OWNER_SOURCE_EPOCH='three_owner_mail_private_source_v1_OWNER_REVIEW_REQUIRED'
NATIVE_EPOCH='standard_1180_v2'
UNIT='DLVA 1180 Mail Spearmen Proxy'


def need(ok,message):
    if not ok:raise ValueError(message)


def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def checked(root,path,expected):
    target=root/path
    need(not target.is_symlink() and target.resolve().is_relative_to(root),'Escaping or symlink source path: '+path)
    raw=target.read_bytes();need(pin(raw)==expected,'Wrong three-owner source cohort or changed input: '+path)
    return raw


def _tuple_context(root,baseline,epoch):
    root=Path(root).resolve();need(epoch==SOURCE_EPOCH,'Explicit three-owner source epoch required')
    raw=checked(root,CONTRACT_PATH,CONTRACT_PIN);contract=json.loads(raw)
    need(contract['source_epoch']==epoch,'Consumer source epoch differs')
    need(baseline==contract['source_reference_commit'],'Source reference commit differs')
    predecessor=contract['predecessor']
    checked(root,predecessor['helper_path'],predecessor['helper_pin'])
    spec=importlib.util.spec_from_file_location('dlva_pinned_receiver_source_v1',root/predecessor['helper_path'])
    base=importlib.util.module_from_spec(spec)
    previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(base)
    finally:sys.dont_write_bytecode=previous
    old=base.unique_json(checked(root,predecessor['contract_path'],predecessor['contract_pin']))
    inputs={path:checked(root,path,expected) for path,expected in contract['actual_source_inputs'].items()}
    catalogue=base.unique_json(inputs[base.CATALOGUE]);forward=base.full_owner_map(catalogue)
    need(base.pin(inputs[base.CATALOGUE])==old['catalogue_pin'],'Sole identity catalogue changed')
    native_epoch=contract['native_identity_epoch'];need(native_epoch=='standard_1180_v2','Wrong native identity epoch')
    old_cohort=old['source_epochs'][native_epoch]['inputs']
    need({p for p in old_cohort if old_cohort[p]!=contract['actual_source_inputs'][p]}=={'data/export_descr_unit.txt'},'Unexpected coupled10 successor changes')
    ids=set(forward.values());rebel=forward['slave'];historical={};projections=[]
    for path,record in old['historical_reference_inputs'].items():
        historical[path]=checked(root,path,record['pin'])
        if record.get('scalar_fields') or record.get('array_fields'):
            _,refs,metadata=base.project_references(base.unique_json(historical[path]),record,forward,native_epoch)
            need(len(refs)==record['typed_reference_count'] and metadata==record['non_id_metadata_pin'],'Historical reference/non-ID metadata differs')
            projections.append({'source_path':path,'typed_refs':refs,'non_ID_metadata_pin':metadata,'historical_authority_requalified':False})
    actors=base.actor_index(base.unique_json(historical[base.ASSETS])['actors'],forward,native_epoch)
    dss=base.descriptor(inputs['data/descr_sm_factions.txt']);need(set(dss)==ids,'Descriptor identity cohort differs')
    for key,record in actors.items():
        need(all(record['metadata'][field]==value for field,value in dss[key].items()),'Actor non-ID metadata changed: '+key)
    display=base.unique_json(inputs['config/faction-display-names.json'])['actors']
    need(len(display)==len({r['canonical_id'] for r in display})==93 and {r['canonical_id'] for r in display}==ids,'Display identity cohort differs')
    mapping=base.unique_json(inputs['Ascendance_AI/canonical_mapping.json']);profiles=base.unique_json(inputs['Ascendance_AI/personalities.json'])
    need(set(mapping)==ids-{rebel},'AI identity cohort differs')
    edu_names=[v.decode('cp1252') for v in re.findall(rb'(?m)^type[ \t]+([^\r\n]+)',inputs['data/export_descr_unit.txt'])]
    need(len(edu_names)==len(set(edu_names))==504 and UNIT in edu_names,'Expected exact504 unit identities')
    scene,counts=base.inspect_scene(inputs[base.SCENE],ids,rebel,set(edu_names),base.unique_json(inputs[base.CW]),mapping,profiles,inputs['data/descr_campaign_ai_db_ex.xml'])
    need(all(UNIT not in row['starting_unit_counts'] for row in scene.values()),'Proxy unexpectedly placed into a starting army')
    need(set(contract['expected_proxy_owners'])=={forward[x] for x in ('hre','elo','bohemia')},'Proxy owner identity contract differs')
    need(len(inputs)==25,'Exact25 source path union differs')
    for target in contract['native_target_pins']:
        need(base.pin(inputs[target['path']])==target['after'],'Native15 after pin differs')
    return {'contract':contract,'base':base,'inputs':inputs,'forward':forward,'actors':actors,'descriptor':dss,'scene':scene,
            'counts':counts,'projections':projections,'contract_pin':pin(raw)}


def inspect_tuple(root,baseline,epoch):
    c=_tuple_context(root,baseline,epoch)
    return {'schema':'dlva-three-owner-tuple-identity-preflight/1','result':'TUPLE_IDENTITIES_VALID_SEMANTIC_REVIEW_REQUIRED',
        'source_epoch':epoch,'native_identity_epoch':c['contract']['native_identity_epoch'],'contract_pin':c['contract_pin'],
        'actual_source_readset':{p:pin(raw) for p,raw in c['inputs'].items()},'counts':{**c['counts'],'EDU_definitions':504},
        'historical_reference_projections':c['projections'],'expected_proxy_owners':c['contract']['expected_proxy_owners'],
        'proxy_starting_army_records':0,'semantic_definition_ownership_queries':0,'source_semantic_evidence_accepted':False,
        'BMDB996_semantic_rejoin':'NOT_QUERIED_BY_TUPLE_PREFLIGHT','Menaulatoi_separator_semantic_rejoin':'NOT_QUERIED_BY_TUPLE_PREFLIGHT',
        'TRAINED_or_recruitment_or_native_admission':False,'beta_qualified':False,'source_writes':[],'native_tests':'UNRUN'}


def validate_epoch_relationship(contract,interface,report):
    relation=contract['epoch_relationship'];evidence=contract['Assets_evidence']
    need(relation['schema']=='dlva-explicit-consumer-owner-source-epoch-relationship/1','Wrong epoch relationship schema')
    need(relation['consumer_source_epoch']=={'type':'source_epoch','value':SOURCE_EPOCH} and
         contract['source_epoch']==SOURCE_EPOCH,'Consumer source epoch relationship differs')
    need(relation['owner_source_epoch']=={'type':'source_epoch','value':OWNER_SOURCE_EPOCH} and
         evidence['epoch']==interface['source_epoch']==report['source_epoch']==OWNER_SOURCE_EPOCH,'Owner source epoch relationship differs')
    need(relation['native_faction_epoch']=={'type':'native_faction_epoch','value':NATIVE_EPOCH} and
         contract['native_identity_epoch']==evidence['native_faction_epoch']==interface['native_faction_epoch']==report['native_faction_epoch']==NATIVE_EPOCH,
         'Native faction epoch relationship differs')
    need(relation['provisional_owner_label_retained_verbatim'] is True,'Owner provisional label was not preserved')
    need(relation['same_exact_after_readset']==contract['actual_source_inputs']==evidence['receiving_readset']==interface['readset']==report['cohort']['after'],
         'Consumer/owner source epoch readsets differ')
    need(relation['coupled_manifest']==contract['coupled_manifest']==report['cohort']['coupled_manifest_pin'],'Source manifest relationship differs')
    need(interface['evidence']==evidence['report_pin']|{'path':evidence['report_path']},'Interface evidence pin differs')
    need(interface['admission']=='HELD','Owner evidence admission hold changed')


def validate_actor_rows(report,c):
    ids=set(c['forward'].values());rows={};groups=('ordinary_regular_land_units','bodyguard_units','mercenary_land_units','ships','siege_and_other')
    for row in report['actors']:
        ref=row['actor_ref'];key=ref['value']
        need(ref=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':key} and key in ids,'Mistyped or unknown owner in successor evidence')
        need(key not in rows,'Duplicate successor actor identity');rows[key]=row
        observed=c['scene'][key];starting=row['starting_units']
        need(starting['records']==observed['starting_unit_records'] and set(starting['unique'])==set(observed['starting_unit_counts']) and
             not starting['rejected_definition_ownership'],'Successor starting units differ: '+key)
        need(row['settlement_regions']==observed['settlement_regions'],'Successor settlement order/owner differs: '+key)
        need(all(row['descriptor'][field]==value for field,value in c['descriptor'][key].items()),'Successor actor non-ID descriptor differs: '+key)
        definitions=row['definitions'];need(set(definitions)==set(groups),'Definition partition keys differ')
        flat=[unit for group in groups for unit in definitions[group]]
        need(len(flat)==len(set(flat)) and set(flat)==set(row['owned_definitions']),'Definition ownership/partition differs')
        need(len(definitions['ordinary_regular_land_units'])==row['ordinary_definition_count'],'Ordinary definition count differs')
        for unit,definition in row['owned_definitions'].items():
            need(unit in report['units'],'Owned definition absent from source report')
            for atom in definition['ownership_basis']:
                need(atom=={'type':'native_faction','value':key} or
                     atom=={'type':'native_culture','value':row['descriptor']['culture']},'Typed faction/culture ownership basis differs')
        need(all(row[field] is False for field in ('TRAINED_role_admission','period_admission','recruitment_route_admission','beta_qualified')),
             'Definition evidence promoted to admission')
    need(set(rows)==ids and len(rows)==93,'Successor evidence actor coverage differs')
    deltas={}
    for row in report['actor_definition_deltas']:
        ref=row['actor_ref'];key=ref['value']
        need(ref=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':key} and key not in deltas,'Duplicate or mistyped definition delta')
        need(row['added_definition']==UNIT and row['role_or_period_or_native_admission'] is False,'Definition delta scope changed')
        need(row['era0_declared'] is True and row['era1_declared']==(key!='bohemia'),'Era declaration boundary differs')
        deltas[key]=row
    need(set(deltas)==set(c['contract']['expected_proxy_owners']),'Three-owner definition delta differs')
    for key in ids:
        owns=UNIT in rows[key]['owned_definitions'];need(owns==(key in deltas),'New definition ownership widened or missing')
        if owns:need(deltas[key]['ordinary_count_before_after'][1]==rows[key]['ordinary_definition_count'] and
                     deltas[key]['ordinary_count_before_after'][1]-deltas[key]['ordinary_count_before_after'][0]==1,'New ordinary definition increment differs')
    summary=report['summary']
    need(summary['actors']==len(rows) and summary['starting_unit_records']==sum(x['starting_unit_records'] for x in c['scene'].values()) and
         summary['settlement_regions']==sum(x['settlement_count'] for x in c['scene'].values()),'Source summary differs from actual scene')
    need(summary['owned_definition_pairs_before_after'][1]==sum(len(x['owned_definitions']) for x in rows.values()) and
         summary['ordinary_definition_pairs_before_after'][1]==sum(x['ordinary_definition_count'] for x in rows.values()),'Definition summary differs from owner records')
    return rows


def evidence_context(c,evidence_directory):
    contract=c['contract'];e=contract['Assets_evidence'];directory=Path(evidence_directory).resolve()
    need(e['status']=='VERIFIED_AND_JOINED','Independent Assets evidence has not been joined')
    seal=c['base'].unique_json(checked(directory,e['seal_path'],e['seal_pin']))
    for path_key,pin_key in (('api_path','api_pin'),('report_path','report_pin'),('interface_path','interface_pin')):
        need(seal['files'][e[path_key]]==e[pin_key],'Sealed owner evidence pin differs')
    interface=c['base'].unique_json(checked(directory,e['interface_path'],e['interface_pin']))
    checked(directory,e['api_path'],e['api_pin'])
    checked(directory,e['report_path'],e['report_pin'])
    spec=importlib.util.spec_from_file_location('dlva_pinned_military_successor_api',directory/e['api_path'])
    api=importlib.util.module_from_spec(spec)
    previous=sys.dont_write_bytecode;sys.dont_write_bytecode=True
    try:spec.loader.exec_module(api)
    finally:sys.dont_write_bytecode=previous
    report=api.read_verified_report(directory/e['report_path'],e['report_pin'])
    validate_epoch_relationship(contract,interface,report)
    need(report['status']=='SOURCE_SEMANTICS_VERIFIED_ADMISSION_HELD','Unexpected Assets evidence status')
    api.verify_successor_inputs(report,OWNER_SOURCE_EPOCH,NATIVE_EPOCH,c['inputs'])
    need(report['EDU_semantic_transition']['separator_rejoin']==interface['old_raw_boundary_rejoined']==contract['Menaulatoi_separator_rejoin'],
         'Menaulatoi exact separator rejoin differs')
    need(report['EDU_semantic_transition']['all_prior_field_maps_equal'] is True and
         report['EDU_semantic_transition']['old_raw_records_exact']==502 and
         report['EDU_semantic_transition']['separator_rejoin']['separator_hex']=='0d0a0d0a' and
         report['EDU_semantic_transition']['separator_rejoin']['statistics_changed'] is False,'Prior503 semantic conservation differs')
    graph=report['source_graph']
    need(graph['native_record_whitespace_rejoin']==interface['native_model_boundary_rejoined']==contract['BMDB_native_record_rejoin'] and
         graph['models_before_after']==[995,996] and graph['prior_model_raw_records_exact']==995,'BMDB exact rejoin differs')
    need(len(graph['six_actual_UI_copies'])==6 and len(graph['four_private_meshes'])==4,'Required UI/private mesh scope differs')
    need(report['summary']['new_unit_EDB_routes']==report['summary']['new_unit_scene_placements']==0 and
         report['EDB_scope']['conditions_evaluated'] is False and report['EDB_scope']['new_unit_routes']==[],'Recruitment/placement scope changed')
    need(report['native_component_replay']=={'targets':15,'exact_postimages':True,'modified':5,'new_absences':10,'exact_inverse':True,'execution':'in-memory source bytes only'},'Source inverse evidence differs')
    return api,report,validate_actor_rows(report,c)


def review_root(root,baseline,epoch,evidence_directory):
    c=_tuple_context(root,baseline,epoch);api,report,rows=evidence_context(c,evidence_directory)
    queries=0;proxy=[]
    def query(key,unit):
        result=api.definition_query(report,source_epoch=OWNER_SOURCE_EPOCH,native_faction_epoch=NATIVE_EPOCH,
            receiving_bytes=c['inputs'],actor_type='native_faction',actor_id=key,unit=unit,purpose='definition_ownership')
        need(result['source_epoch']==OWNER_SOURCE_EPOCH and result['actor_ref']=={'type':'native_faction','epoch':NATIVE_EPOCH,'value':key},'Definition query epoch/actor differs')
        need(result['scope']=='DEFINITION_OWNERSHIP_AND_DECLARED_SOURCE_FIELDS_ONLY' and
             result['TRAINED_role_admitted'] is False and result['historical_or_recruitment_or_native_admission'] is False,'Definition query promoted to admission')
        return result
    for key,observed in c['scene'].items():
        for unit in observed['starting_unit_counts']:query(key,unit);queries+=1
    for key in c['contract']['expected_proxy_owners']:
        result=query(key,UNIT);need(result['era0_declared'] is True and result['era1_declared']==(key!='bohemia'),'Proxy era declarations differ')
        proxy.append(result);queries+=1
    actor_rows=[{'native_id':key,'historical_origin_legacy_id':c['actors'][key]['legacy_owner'],
        **c['scene'][key],'ordinary_source_definition_count':rows[key]['ordinary_definition_count'],
        'definition_ownership_source_evidence_valid':True,'TRAINED_or_recruitment_or_native_admission':False,'beta_qualified':False} for key in sorted(rows)]
    return {'schema':'dlva-three-owner-military-consumer-review/2','result':'SOURCE_AND_DEFINITION_EVIDENCE_VALID_BETA_HELD',
        'source_contract_valid':True,'source_semantic_evidence_accepted_for_definition_ownership_only':True,
        'source_epoch':SOURCE_EPOCH,'Assets_source_epoch':OWNER_SOURCE_EPOCH,'native_identity_epoch':NATIVE_EPOCH,
        'epoch_relationship':c['contract']['epoch_relationship'],'source_reference_commit':baseline,'contract_pin':c['contract_pin'],
        'counts':{**c['counts'],'EDU_definitions':504,'BMDB_source_models':996},'actor_rows':actor_rows,
        'actual_source_readset':{p:pin(raw) for p,raw in c['inputs'].items()},'historical_reference_projections':c['projections'],
        'Assets_evidence_pins':c['contract']['Assets_evidence'],'definition_ownership_queries':queries,
        'starting_definition_queries':queries-len(proxy),'proxy_definition_source_evidence':proxy,
        'Menaulatoi_separator_rejoin':report['EDU_semantic_transition']['separator_rejoin'],
        'BMDB_native_record_rejoin':report['source_graph']['native_record_whitespace_rejoin'],
        'EDB_changed':False,'proxy_recruitment_routes':0,'proxy_scene_records':0,
        'old_contracts_modified':False,'TRAINED_history_encoding_recruitment_prose_or_native_admission':False,
        'placement_policy':'All placements including Karak/Schwerin remain held; no actor removed.',
        'beta_qualified':False,'source_or_runtime_writes':[],'native_tests':'UNRUN'}


def markdown(report):
    return '# Three-owner source review\n\n'+report['result']+'\n\nExact25 source tuple and independent Assets definition-ownership evidence joined. Consumer and owner source labels stay distinct; native namespace stays standard_1180_v2. No quality, history, recruitment, placement or native admission.\n'
