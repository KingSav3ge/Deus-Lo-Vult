"""Read-only source key QA; no table writer, updater, runtime or log access."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess

BASE='2d20676e20f20d507ce82625e42cc7b79613b60a'
TREE='213e8d80dbca9ca111170e2c86c791e9b7d77b31'
NATIVE_TREE='bb3e06d2cc34865fb3039d14d0e3c711785d475d'
CW_BLOB='4b94ac29085d95d07db34fd410cd937cc9ea97d8'
NATIVE_METADATA='8e36d82b3a4da3d71e6ad51aafe259e51468e6246e4cae46eb71773b7af0ece5'
ROUTING='reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
ROUTING_PIN={'bytes':20526,'sha256':'7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7'}
COMPONENT='references/alpha06/WASTELAND-DISTINCT-PROVIDERS-V2.json'
COMPONENT_PIN={'bytes':2615,'sha256':'4c34fa0fdceb4c4e0f0864be83fe8d4af41067efbe4f3ef06787d601b0e01370'}
ATOM='{Wasteland}Wasteland\n'.encode('utf-16-le')
SPECS=(
 {'target':'data/text/imperial_campaign_regions_and_settlement_names.txt','witness':'profiles/1180-observed/payload/data/text/imperial_campaign_regions_and_settlement_names.txt','before':{'bytes':488708,'sha256':'73acc459a574a790c1495e9a11230dedbad598c76b9c20bcb6efc6ba1aa018bd'},'after':{'bytes':488750,'sha256':'041722ba2f5180ff623d2aa45241bfaddc43f3073bfc8f414d0990356dfbae37'}},
 {'target':'data/text/english/imperial_campaign_regions_and_settlement_names.txt','witness':'runtime-overlay/files/data/text/english/imperial_campaign_regions_and_settlement_names.txt','before':{'bytes':488120,'sha256':'f4129d4b8a0b01ab1cac2ee5b4e3be327e794ac3241e5e99b9bac33cb6faec0e'},'after':{'bytes':488162,'sha256':'337ee8d41b944c7f2d7d692107545eb3c22705db0ce3f74a467415f98e253080'}},
)

class Refusal(ValueError):pass
def need(ok,why):
 if not ok:raise Refusal(why)
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def lookups(raw,expected):
 need(raw.startswith(b'\xff\xfe'),'UTF16LE_BOM_REQUIRED')
 try:text=raw[2:].decode('utf-16-le','strict')
 except UnicodeDecodeError as error:raise Refusal('MALFORMED_UTF16LE') from error
 need(text.endswith('\n') and '\r' not in text,'CAPTURED_LF_ENCODING_CHANGED')
 hits={}
 for key,value in re.findall(r'(?m)^\{([^}\r\n]+)\}([^\r\n]*)$',text):
  if key.casefold()=='wasteland':
   need(key not in hits,'DUPLICATE_CASE_SPECIFIC_KEY');hits[key]=value
 need(hits==expected,'CASE_SPECIFIC_KEY_OR_BODY_MISMATCH')
 return hits
def check_table(after,before,spec):
 need(spec in SPECS,'UNKNOWN_TARGET_SPEC')
 need(pin(before)==spec['before'] and pin(after)==spec['after'],'EXACT_PROVIDER_BODY_MISMATCH')
 need(len(ATOM)==42 and after.endswith(ATOM) and after[:-42]==before,'ORIGINAL_PROVIDER_PREFIX_CHANGED')
 lookups(before,{'wasteland':'wasteland'})
 keys=lookups(after,{'wasteland':'wasteland','Wasteland':'Wasteland'})
 return {'runtime_target':spec['target'],'before':pin(before),'after':pin(after),'source_case_sensitive_values':keys,'all_original_bytes_preserved':True,'suffix_bytes':42}
def git(repo,*args):
 result=subprocess.run(['git','--no-optional-locks','-C',str(repo),*args],capture_output=True)
 need(result.returncode==0,'SOURCE_GIT_OBJECT_UNAVAILABLE')
 return result.stdout
def inspect(repo,ref=BASE):
 commit=git(repo,'rev-parse','--verify','--end-of-options',ref+'^{commit}').decode().strip()
 need(re.fullmatch('[0-9a-f]{40}',commit) is not None,'COMMIT_ID')
 tree=git(repo,'rev-parse',commit+'^{tree}').decode().strip()
 native=git(repo,'rev-parse',commit+':authoring/current-source36/data').decode().strip()
 need(native==NATIVE_TREE,'SELECTED_NATIVE_EPOCH_CHANGED')
 need(git(repo,'rev-parse',commit+':RUNTIME-REGION-CROSSWALK.json').decode().strip()==CW_BLOB,'CROSSWALK_CHANGED')
 def read(path):return git(repo,'show',commit+':'+path)
 metadata=json.loads(read('CURRENT-SOURCE-BASELINE.json'))['active_authoring_data']
 need(len(metadata)==414 and hashlib.sha256(json.dumps(metadata,sort_keys=True,separators=(',',':')).encode()).hexdigest()==NATIVE_METADATA,'NATIVE_METADATA_CHANGED')
 route_raw=read(ROUTING);need(pin(route_raw)==ROUTING_PIN,'PROVIDER_ROUTING_CHANGED')
 component_raw=read(COMPONENT);need(pin(component_raw)==COMPONENT_PIN,'DISTINCT_PROVIDER_COMPONENT_CHANGED')
 routes=json.loads(route_raw)['targets'];need(len(routes)==40 and len({r['runtime_target_path'] for r in routes})==40,'PROVIDER_ROUTE_MULTIPLICITY')
 rows=[]
 for spec in SPECS:
  source='authoring/current-source36/'+spec['target']
  selected=[r for r in routes if r['runtime_target_path']==spec['target']]
  need(len(selected)==1 and selected[0]['canonical_authoring_path']==source and selected[0]['after']==spec['after'] and selected[0]['before_minimum']==spec['before'],'TABLE_PROVIDER_ASSOCIATION_CHANGED')
  need(metadata[spec['target']]==spec['after'],'SELECTED_TABLE_METADATA_CHANGED')
  rows.append(check_table(read(source),read(spec['witness']),spec))
 need(rows[0]['before']!=rows[1]['before'] and rows[0]['after']!=rows[1]['after'],'DISTINCT_TABLES_COLLAPSED')
 regions=read('authoring/current-source36/data/world/maps/base/descr_regions.txt')
 need(regions.splitlines()[-3:]==[b'Wasteland',b'\twasteland',b'\t122 201 141'],'NATIVE_REGION_SETTLEMENT_KEYS_CHANGED')
 return {'status':'PASS_SOURCE_WASTELAND_KEY_QA_ONLY','review_base':{'commit':BASE,'tree':TREE},'tested_source':{'commit':commit,'tree':tree},'selected_native_epoch':'Alpha 0.6','native_tree':native,'native_metadata_binding':NATIVE_METADATA,'provider_routing_pin':ROUTING_PIN,'distinct_component_pin':COMPONENT_PIN,'tables':rows,'geometry_identity_scope':'All414 selected native Git/LFS identities, CW and40 provider routes remain pinned; raster bodies not resampled or physically read back','table_or_runtime_writes':0,'logs_read':0,'native_operations':0,'compiled_strings_read':False,'runtime_lookup_observed':False,'loader_precedence_proved':False,'native_qualified':False}
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--git-repo',type=Path,required=True);parser.add_argument('--ref',default=BASE);args=parser.parse_args()
 try:print(json.dumps(inspect(args.git_repo,args.ref),indent=2))
 except (Refusal,ValueError,OSError) as error:
  print(json.dumps({'status':'REFUSED_SOURCE_QA','reason':str(error),'native_qualified':False}));return 2
 return 0
if __name__=='__main__':raise SystemExit(main())
