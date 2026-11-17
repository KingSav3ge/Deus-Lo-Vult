"""Alpha1.0 source candidate only: five exact receipts and held updater code."""
import ast
import hashlib
import json

BASE='2d20676e20f20d507ce82625e42cc7b79613b60a'
TREE='213e8d80dbca9ca111170e2c86c791e9b7d77b31'
DISPATCH={'schema':'dlva-source-review-iteration/4','label':'Alpha 1.0 candidate','base':BASE,'base_tree':TREE,'index':'CURRENT-REVIEW-ITERATION.json','source_only':True,'selected_native_epoch':'Alpha 0.6'}
NATIVE='8e36d82b3a4da3d71e6ad51aafe259e51468e6246e4cae46eb71773b7af0ece5'
PROVIDER={'bytes':20526,'sha256':'7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7'}
LANE_PATHS={
 'Assets':{'reports/assets-alpha10-launch-audio-hold-v1/RECEIPT.json'},
 'Campaigns':{'validation/alpha10-england-regression-v1/'+n for n in ('CONTRACT.json','HANDOFF.md','witness.py','test_witness.py')},
 'Factions':{'validation/alpha10-factions-wasteland-scope-v1/'+n for n in ('audit_scope.py','contract.json','test_audit_scope.py')},
 'Map':{'tests/test_wasteland_localization_qa.py','tools/check_wasteland_localization_qa.py','validation/alpha10-wasteland-qa-v1/README.md'},
 'Systems':{'validation/systems-alpha10-run-card-v1/'+n for n in ('CARD.json','RUN-CARD.md','check_card.py','test_check_card.py')}}
INTEGRATION={'integration/alpha10-wasteland-update-v1/'+n for n in ('CONTRACT.json','README.md','updater.py','test_updater.py','OFFLINE-RECEIPT.json')}

def need(ok,why):
 if not ok:raise ValueError(why)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def review(metadata,payload):
 need(metadata.get('review_iteration')==DISPATCH,'Wrong Alpha10 dispatch')
 index=json.loads(payload['CURRENT-REVIEW-ITERATION.json'])
 need(index['schema']=='dlva-alpha10-combined-source-review/1' and index['iteration']=='Alpha 1.0 candidate' and (index['base_commit'],index['base_tree'])==(BASE,TREE),'Wrong Alpha10 index context')
 need(index['source_only'] is True and index['selected_native_epoch']=='Alpha 0.6' and index['runtime_change_selected'] is False and index['publication_authorized'] is False and index['next_cycle_open'] is False and index['native_tests']=='NOT_RUN_FOR_ALPHA10' and index['physical_enabled'] is False,'Alpha10 authority broadened')
 need(index['native_milestones']==['launch','fresh_campaign','save','end_turn','reload_identified_save'] and index['additional_post_turn_save_is_user_requirement'] is False,'Native milestone scope differs')
 digest=hashlib.sha256(json.dumps(metadata['active_authoring_data'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
 need(index['native_binding']==digest==NATIVE and index['provider_map_pin']==pin(payload['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'])==PROVIDER,'Alpha10 native/provider binding changed')
 need(set(index['lane_receipts'])==set(LANE_PATHS),'Exactly five lane receipts required')
 seen=set()
 for lane,entry in index['lane_receipts'].items():
  need(entry['path']=='reports/alpha10/receipts/'+lane.lower()+'-v1.json' and pin(payload[entry['path']])==entry['pin'],'Exact lane receipt route/pin differs')
  r=json.loads(payload[entry['path']])
  need(r['lane']==lane and (r['base_commit'],r['base_tree'])==(BASE,TREE) and r['selected_outcome']=='OFFLINE_ONLY_PHYSICAL_AND_NATIVE_HELD' and r['runtime_change_selected'] is False and r['native_tests']=='NOT_RUN_BY_THIS_ITEM','Lane authority/context differs')
  need(set(r['files'])==LANE_PATHS[lane],'Lane exact path allowlist differs')
  for n,p in r['files'].items():
   need(n not in seen and pin(payload[n])==p,'Duplicate or changed lane contribution');seen.add(n)
 need(set(index['integration_files'])==INTEGRATION,'Integration exact path allowlist differs')
 for n,p in index['integration_files'].items():need(pin(payload[n])==p,'Integration contribution pin differs')
 c=json.loads(payload['integration/alpha10-wasteland-update-v1/CONTRACT.json'])
 need(c['physical_enabled'] is False and c['real_cli_modes']=='REFUSED_BEFORE_INPUT_IO' and all(v is None for v in c['local_bindings'].values()),'Updater local authority broadened')
 tree=ast.parse(payload['integration/alpha10-wasteland-update-v1/updater.py'])
 guards=[s for s in tree.body if isinstance(s,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PHYSICAL_ENABLED' for t in s.targets)]
 need(len(guards)==1 and isinstance(guards[0].value,ast.Constant) and guards[0].value.value is False,'Physical code guard changed')
 return {'status':'ALPHA10_SOURCE_CANDIDATE_ONLY_PHYSICAL_NATIVE_HELD','lanes':5,'lane_files':len(seen),'native_changes':0,'publication_authorized':False}
