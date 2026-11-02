"""Validate the complete staged naming profile against captured source evidence."""
import csv,hashlib,importlib.util,io,json,re
from pathlib import Path

HERE=Path(__file__).resolve().parent
DEFAULT=HERE/'faction-names/final-profile/development/faction-names-standardized-v1'
INPUT=HERE/'faction-names/inputs'
POOL='main/historical-registry/research/dynamic-faction-pool-v1/'

def load(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def csv_rows(path):return list(csv.DictReader(io.StringIO(path.read_text(encoding='utf-8-sig'),newline='')))
def require(test,message):
 if not test:raise ValueError(message)

def verify(root=DEFAULT,inputs=INPUT):
 checks={}
 try:
  receipt=load(root/'SOURCE-RECEIPT.json')
  require(receipt==load(inputs/'SOURCE-RECEIPT.json'),'Source receipt changed')
  for file in receipt['files']:
   raw=(inputs/file['input']).read_bytes();require(sha(raw)==file['sha256'] and len(raw)==file['bytes'],'Captured source input changed')
  checks['all32_captured_inputs_exact']=len(receipt['files'])==32
  pool=load(root/'POOL-NAMES.json');original=load(inputs/POOL/'faction_research_pool.json');pool_by={r['research_key']:r for r in pool}
  require(len(pool)==len(pool_by)==526 and set(pool_by)=={r['research_key'] for r in original},'Pool identity coverage or uniqueness changed')
  for row in original:
   entry=pool_by[row['research_key']]
   require(entry['source_metadata']==row,'Source pool dates, scope, sources or status changed')
   require(entry['source_start_year']==row['historical_start_year'] and entry['source_end_year']==row['historical_end_year'] and entry['source_review_status']==row['source_review_status'],'Flattened pool date/status differs from source')
  checks['all526_pool_keys_and_source_fields_preserved']=True
  native=load(root/'EDITOR-NAMES.json');original_contract=load(inputs/'main/config/faction-display-names.json');native_by={r['canonical_id']:r for r in native}
  require(len(native)==len(native_by)==93 and set(native_by)=={r['canonical_id'] for r in original_contract['actors']},'Editor identity coverage changed')
  for row in native:
   require(row['native_primary_value']==row['full_name'] and row['native_short_value']==row['basic_name'],'Native name fields disagree')
   require(' - ' not in row['native_primary_value'],'Native value duplicates basic prefix')
  checks['all93_technical_keys_and_consumer_values']=True
  campaign=load(root/'CAMPAIGN-ACTOR-NAMES.json');original_actors=csv_rows(inputs/'desk/faction-viability-20261102/actor-index.csv');campaign_by={r['actor_id']:r for r in campaign}
  require(len(campaign)==len(campaign_by)==364 and set(campaign_by)=={r['actor_id'] for r in original_actors},'Campaign actor coverage changed')
  for actor in original_actors:require(campaign_by[actor['actor_id']]['source_metadata']==actor,'Campaign metadata or1428 authority changed')
  cross=load(inputs/POOL/'roster_actor_crosswalk.json')
  for row in cross:require(campaign_by[row['roster_actor_id']]['existing_crosswalk']==row,'Original crosswalk changed')
  require({r['actor_id'] for r in load(root/'V2-EXTENSIONS.json')}=={'chalco-polities','coyoacan','xochimilco'},'V2 extension set changed')
  checks['all364_references_and_three_extensions_preserved']=True
  for row in [*pool,*native,*campaign]:
   basic,full=row['basic_name'],row['full_name'];expected=basic if basic==full else basic+' - '+full
   require(row['display_name']==expected,'Display composition differs')
   require(row['valid_for_all_bookmarks'] is False and row['historical_truth_certified'] is False,'Naming record falsely certifies history')
   for value in [basic,full]:
    require(isinstance(value,str) and value.strip()==value and value and value.isprintable() and not any(c in value for c in '{}\r\n\t\0'),'Unsafe display text')
    require(not re.search(r'\bDLVA(?:\b|_)',value,re.I),'DLVA branding in human name')
    require(' - ' not in value,'Nested composed name')
   require(not re.search(r'\b(Empire|Kingdom) of (?:Empire|Kingdom)\b',full),'Duplicated institutional title')
  checks['English_format_no_DLVA_no_duplicate_prefix']=True
  aliases=csv_rows(root/'ALIASES.csv');alias_set={(r['domain'],r['source_key'],r['alias_as_supplied']) for r in aliases}
  for row in original:
   require(('pool',row['research_key'],row['name_as_source']) in alias_set,'Pool source alias lost')
  for row in original_contract['actors']:
   for alias in row['legacy_display_search_aliases']+[row['display_name'],row['basic_name'],row['native_value']]:
    require(('editor',row['canonical_id'],alias) in alias_set,'Editor legacy alias lost')
  checks['all_original_names_and_editor_legacy_aliases_searchable']=True
  dated=load(root/'DATED-NAMES.json')['rows'];research=load(inputs/'desk/italian-identities/DECISIONS.json')
  require(len(dated)==17,'Dated research coverage changed')
  for row in dated:
   group,offset=row['source_pointer'].strip('/').split('/');source=research[group][int(offset)]
   require(row['source_row']==source and row['year']==source['year'],'Dated phase evidence changed')
   require(row['native_binding'] is None and row['selection_automatic'] is False,'Dated proposal activated')
   require(row['basic_name']==source['basic_english'] and row['full_name']==source['formal_english'],'Dated researched name changed')
  checks['all17_dated_rows_and_holds_unchanged']=True
  require(len(load(root/'NAME-CATALOGUE.json')['records'])==983 and len(csv_rows(root/'NAME-CATALOGUE.csv'))==983,'Combined catalogue coverage changed')
  require(pool_by['DLVA-0044']['display_name']=='Burgundy - Duchy of Burgundy' and pool_by['DLVA-0057']['display_name']=='Burgundy - Free County of Burgundy' and pool_by['DLVA-0045']['display_name']=='Burgundy - Burgundian State','Burgundy identity distinctions lost')
  require(native_by['timurids']['display_name']=='Georgia - Kingdom of Georgia' and native_by['dlva_timurid_empire']['display_name']=='Timurids - Timurid Empire','Georgia and Timurid technical keys confused')
  require(pool_by['DLVA-0073']['research_key']!=pool_by['DLVA-0074']['research_key'],'Two Sicilian scopes collapsed')
  checks['combined_catalogue_and_distinct_identity_controls']=True
  spec=importlib.util.spec_from_file_location('legacy_display_names',inputs/'main/tools/verify_faction_display_names.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
  activation=load(root/'ACTIVATION-CONTRACT.json')
  require({r['active_relative_path'] for r in activation['files']}==set(original_contract['baseline_files']),'Seven staged consumer file set changed')
  names={a['canonical_id']:a['display_name'] for a in native};values={k:v for a in native for k,v in [(a['canonical_id'].upper(),a['full_name']),('ST_'+a['canonical_id'].upper(),a['basic_name'])]}
  for info in activation['files']:
   relative=info['active_relative_path'];before=(inputs/'main'/relative).read_bytes();after=(root/'staged-files'/relative).read_bytes();baseline=original_contract['baseline_files'][relative]
   require(sha(before)==info['before_sha256'] and sha(after)==info['after_sha256'],'Staged file hash mismatch')
   if baseline['kind']=='localization':
    require(helper.localization_values(after,values)==values,'Staged localization names differ')
    restored=helper.replace_localization(after,info['old_values'])
   else:
    require({r[baseline['id_field']]:r[baseline['display_field']] for r in helper.csv_rows(after)}==names,'Staged CSV display values differ')
    restored=helper.replace_csv(after,baseline['id_field'],baseline['display_field'],info['old_values'])
   require(restored==before,'Unrelated native or roster bytes changed')
  checks['seven_consumer_files_exact_value_only_reverse']=True
  for name in ['expanded.txt','expanded_geo.txt']:
   require((root/'staged-files/data/text'/name).read_bytes()==(root/'staged-files/runtime-overlay/files/data/text/english'/name).read_bytes(),'Native and runtime label mirrors disagree')
  require((root/'staged-files/FACTION-ROSTER.csv').read_bytes()==(root/'staged-files/Ascendance_AI/canonical-faction-roster.csv').read_bytes(),'Roster mirror disagrees')
  checks['all_localization_and_roster_mirrors_match']=True
  standard=load(root/'NAMING-STANDARD.json')
  require(standard['identity_merges']==standard['new_native_slots']==standard['ownership_changes']==[] and standard['native_activation'] is False,'Unrequested identity/ownership/runtime mutation')
  require(activation['active_files_written']==[] and activation['legacy_frozen_naming_validator_modified'] is False,'Active source or frozen guard modified')
  require(all(r['identities_merged'] is False for r in load(root/'SHARED-NAMES.json')),'Shared names merged historical entities')
  checks['presentation_only_no_identity_or_native_activation']=True
  return {'status':'PASS','checks':checks,'counts':{'editor':93,'pool':526,'campaign_actor_references':364,'dated':17,'combined_name_rows':983,'aliases':len(aliases)},'native_game_or_UI_tested':False}
 except (ValueError,KeyError,TypeError,OSError) as error:
  return {'status':'FAIL','checks':checks,'error':str(error),'native_game_or_UI_tested':False}

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=DEFAULT);parser.add_argument('--inputs',type=Path,default=INPUT);args=parser.parse_args()
 report=verify(args.root,args.inputs);print(json.dumps(report,ensure_ascii=True,indent=2));raise SystemExit(0 if report['status']=='PASS' else 1)
