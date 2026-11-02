"""Consolidate every declared DLVA name into a versioned, non-activating profile.

Names are English presentation, not new historical entity/date certifications.
The active legacy naming contract, native tree and pool inputs are read-only.
"""
import argparse,csv,hashlib,importlib.util,io,json,re,unicodedata
from collections import defaultdict
from pathlib import Path

HERE=Path(__file__).resolve().parent
INPUT=HERE/'faction-names/inputs'
POOL='historical-registry/research/dynamic-faction-pool-v1/'
STAGE='development/faction-names-standardized-v1'
ENGLISH={"Aragón":"Aragon","León":"Leon","Almería":"Almeria","Dénia":"Denia","Córdoba":"Cordoba","Liège":"Liege","Franche-Comté":"Franche-Comte","Kraków":"Krakow","Lezhë":"Lezhe","Durrës":"Durres","Raška":"Raska","Balsić":"Balsic","Balšić":"Balsic","Branković":"Brankovic","Kiev":"Kyiv","Aydın":"Aydin","Marajó":"Marajo","Mann":"Man","Río":"Rio","Chichén Itzá":"Chichen Itza","Yucatán":"Yucatan","Pátzcuaro":"Patzcuaro"}
PREFIX=re.compile(r'^(?:Grand Duchy|Grand Principality|Prince-Bishopric|Kingdom|Crown|Duchy|County|Principality|Republic|Empire|Despotate|Sultanate|Caliphate|Margraviate|Electorate|Archduchy|Banate|Judicate|Lordship|Khanate|Tsardom|Viceroyalty|Regency|Taifa|Sharifate) of (?:the )?(.+)$',re.I)

def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def rows(path):return list(csv.DictReader(io.StringIO(path.read_text(encoding='utf-8-sig'),newline='')))
def clean(value):
 value=unicodedata.normalize('NFC',str(value)).strip().replace('’',"'").replace('‘',"'").replace('–','-').replace('—','-')
 for old,new in ENGLISH.items():value=re.sub(r'\b'+re.escape(old)+r'\b',lambda _:new,value)
 return re.sub(r'\s+',' ',value)
def title(value):
 small={'of','and','the','in','under','with','by','de','la'}
 return ' '.join(w if w in small else w[:1].upper()+w[1:] for w in value.split())
def compose(basic,full):return basic if basic==full else basic+' - '+full
def folded(value):return ''.join(c for c in unicodedata.normalize('NFKD',clean(value)).casefold() if not unicodedata.combining(c))
def valid(value):
 return isinstance(value,str) and value==value.strip() and value and value.isprintable() and not any(c in value for c in '{}\r\n\t\0') and not re.search(r'\bDLVA(?:\b|_)',value,re.I)
def overrides():
 out={}
 for line in (HERE/'faction-names/name-overrides.txt').read_text(encoding='utf-8').splitlines():
  if not line.strip() or line.startswith('#'):continue
  key,basic,full=line.split('|')
  if key in out:raise ValueError('Duplicate naming override')
  out[key]=(clean(basic),clean(full))
 return out
def naming(key,original,kind=None,spec=None):
 original_clean=clean(original)
 if key in spec:
  basic,full=spec[key];rule='explicit_presentation_mapping'
 else:
  full=title(re.sub(r'\s*\([^)]*\)','',original_clean).strip())
  match=PREFIX.fullmatch(full)
  if match:basic=match.group(1);rule='source_title_reordered'
  elif kind in ['Kingdom','Empire','Sultanate','Principality','Duchy','County']:
   basic=full;full=kind+' of '+basic;rule='descriptive_from_source_classification'
  else:
   suffix=re.fullmatch(r'(.+?) (?:Empire|Republic|Commonwealth|Shogunate|Dynasty|Sultanate|Caliphate)',full)
   if suffix:basic=suffix.group(1);rule='source_institution_suffix'
   else:basic=full;rule='complete_source_name_exception'
 if not valid(basic) or not valid(full) or ' - ' in basic or ' - ' in full:raise ValueError('Invalid English name: '+key)
 return {'basic_name':basic,'full_name':full,'display_name':compose(basic,full),'complete_name_exception':basic==full,
         'naming_rule':rule,'full_name_role':'English presentation of supplied title or description; not attested official wording',
         'valid_for_all_bookmarks':False,'historical_truth_certified':False}
def write_json(path,value):
 path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
def write_csv(path,data,fields):
 with path.open('w',encoding='utf-8-sig',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields,extrasaction='ignore',lineterminator='\r\n');writer.writeheader()
  for row in data:writer.writerow({k:('; '.join(map(str,v)) if isinstance(v,list) else v) for k,v in row.items()})

def build(output):
 if output.exists():raise ValueError('Refuse overwrite')
 receipt=load(INPUT/'SOURCE-RECEIPT.json')
 for r in receipt['files']:
  raw=(INPUT/r['input']).read_bytes()
  if sha(raw)!=r['sha256'] or len(raw)!=r['bytes']:raise ValueError('Captured input changed: '+r['input'])
 pool=load(INPUT/'main'/POOL/'faction_research_pool.json');cross=load(INPUT/'main'/POOL/'roster_actor_crosswalk.json')
 master=load(INPUT/'main/historical-registry/faction-registry.json')['records'];registry={r['id']:r for r in master}
 contract=load(INPUT/'main/config/faction-display-names.json');old_editor={a['canonical_id']:a for a in contract['actors']}
 desk=INPUT/'desk/faction-viability-20261102';old_proposals=rows(desk/'inputs/names.csv');review={r['editor_actor_id']:r for r in rows(desk/'editor-cross-check.csv')}
 actors=rows(desk/'actor-index.csv');spec=overrides();pool_names=[];by_key={};aliases=[]
 def add_aliases(domain,key,values):
  for value in sorted({str(x) for x in values if x is not None and str(x).strip()}):
   aliases.append({'domain':domain,'source_key':key,'alias_as_supplied':value,'search_normalized':folded(value),'role':'search_compatibility_only_not_identity_equivalence_or_attested_official_title'})
 for source in pool:
  key=source['research_key'];entry={'research_key':key,**naming(key,source['name_as_source'],source['polity_type_as_source'],spec),
      'source_name':source['name_as_source'],'source_metadata':source,'source_row_sha256':sha(json.dumps(source,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()),
      'registry_aliases_preserved':registry.get(key,{}).get('alternate_names',[]),'native_slot_assigned':None,
      'source_start_year':source['historical_start_year'],'source_end_year':source['historical_end_year'],
      'record_scope':source['record_scope'],'source_review_status':source['source_review_status'],
      'historical_date_qualification':source['historical_date_qualification']}
  pool_names.append(entry);by_key[key]=entry
  add_aliases('pool',key,[key,source['name_as_source'],entry['display_name'],entry['basic_name'],entry['full_name'],*entry['registry_aliases_preserved']])
 editor=[]
 for r in old_proposals:
  key=r['actor_id'];old=old_editor[key];basic=clean(r['proposed_basic_name']);full=clean(r['proposed_full_value'])
  if key=='kiev':basic,full='Kyiv','Principality of Kyiv'
  if key=='milan':basic,full='Lombard League','League of Lombard Communes'
  entry={'canonical_id':key,**naming('editor:'+key,basic,None,{'editor:'+key:(basic,full)}),
         'native_primary_value':full,'native_short_value':basic,'previous_display':old['display_name'],
         'previous_native_value':old['native_value'],'proposal_review_status':r['proposal_status'],'latest_identity_review':review[key],
         'context':contract['context'],'registry_reference_ids':old['registry_reference_ids'],
         'historical_entity_binding_changed':False,'technical_key_changed':False}
  if not valid(full) or not valid(basic):raise ValueError('Invalid native name')
  editor.append(entry)
  add_aliases('editor',key,[key,old['display_name'],old['basic_name'],old['native_value'],r['proposed_display'],entry['display_name'],basic,full,*old['legacy_display_search_aliases']])
 cross_by_id={r['roster_actor_id']:r for r in cross};campaign=[];extensions=[]
 for actor in actors:
  key=actor['actor_id'];link=cross_by_id.get(key);references=link['pool_research_keys'] if link else []
  if len(references)==1:
   preferred={k:by_key[references[0]][k] for k in ['basic_name','full_name','display_name','complete_name_exception','naming_rule','full_name_role','valid_for_all_bookmarks','historical_truth_certified']}
  else:preferred=naming('actor:'+key,actor['proposed_name'],None,spec)
  entry={'actor_id':key,**preferred,'source_name':actor['proposed_name'],'pool_research_keys':references,
         'source_metadata':actor,'existing_crosswalk':link,'binding_role':'research_context_only_not_native_allocation',
         'opening_years_as_supplied':actor['opening_years'],'name_use_status':'source_identity_context_not_scenario_name_approval',
         '1428_evidence_relabelled_as_1415':False}
  campaign.append(entry)
  if not link:extensions.append(entry)
  add_aliases('campaign',key,[key,actor['proposed_name'],entry['display_name'],entry['basic_name'],entry['full_name'],*(link['labels_as_supplied'] if link else [])])
 dated=[];italian=load(INPUT/'desk/italian-identities/DECISIONS.json')
 for group in ['milan','sicily_apulia','genoa']:
  for i,row in enumerate(italian[group]):
   key=f"{group}:{row.get('actor_key',group)}:{row['year']}"
   dated.append({'dated_key':key,'year':row['year'],'exact_date':None,**naming(key,row['basic_english'],None,{key:(row['basic_english'],row['formal_english'])}),
                 'source_row':row,'source_pointer':f'/{group}/{i}','native_binding':None,'selection_automatic':False})
 entries=[('pool',r['research_key'],r) for r in pool_names]+[('editor',r['canonical_id'],r) for r in editor]+[('campaign',r['actor_id'],r) for r in campaign]
 groups=defaultdict(list)
 for domain,key,r in entries:groups[r['display_name']].append({'domain':domain,'key':key})
 shared=[{'display_name':label,'source_references':refs,'identities_merged':False,'qualification':'Shared display text only; keep source IDs, scopes and dated claims separate'} for label,refs in sorted(groups.items()) if len(refs)>1]
 if len(pool_names)!=526 or len(editor)!=93 or len(campaign)!=364 or len(extensions)!=3 or len(dated)!=17:raise ValueError('Declared complete inventory changed')
 root=output/STAGE;root.mkdir(parents=True)
 write_json(root/'NAMING-STANDARD.json',{'schema':'dlva-English-name-standard/2','selected_source_commit':receipt['selected_main'],'language':'English','separator':' - ',
  'display_rule':'Basic English name - full English title or description; use a complete name once when both are identical',
  'human_labels_have_DLVA_prefix':False,'technical_ids_and_legacy_aliases_preserved':True,'consolidation_changes_names_only':True,
  'historical_titles_are_not_universal':True,'formal_names_and_editorial_descriptions_require_source_metadata':True,
  'identity_merges':[],'new_native_slots':[],'ownership_changes':[],'native_activation':False,
  'counts':{'editor_actors':93,'pool_nodes':526,'campaign_actor_references':364,'v2_actor_extensions_not_pool_replacements':3,'dated_Italian_rows':17},
  'campaign_year_authority':'1066,1096,1185,1220,1280,1337,1378,1415,1444; retain1428 research separately; exact dates unset'})
 write_json(root/'POOL-NAMES.json',pool_names);write_json(root/'EDITOR-NAMES.json',editor);write_json(root/'CAMPAIGN-ACTOR-NAMES.json',campaign)
 write_json(root/'DATED-NAMES.json',{'rows':dated,'sources':load(INPUT/'desk/italian-identities/SOURCES.json')})
 write_json(root/'SHARED-NAMES.json',shared);write_json(root/'V2-EXTENSIONS.json',extensions)
 write_json(root/'SOURCE-RECEIPT.json',receipt)
 fields=['basic_name','full_name','display_name','complete_name_exception']
 write_csv(root/'POOL-526.csv',pool_names,['research_key',*fields,'source_start_year','source_end_year','record_scope','source_review_status','historical_date_qualification','source_name','native_slot_assigned'])
 write_csv(root/'EDITOR-93.csv',editor,['canonical_id',*fields,'previous_display','proposal_review_status','registry_reference_ids'])
 write_csv(root/'CAMPAIGN-ACTORS-364.csv',campaign,['actor_id',*fields,'opening_years_as_supplied','name_use_status','source_name','pool_research_keys','binding_role'])
 write_csv(root/'ALIASES.csv',aliases,['domain','source_key','alias_as_supplied','search_normalized','role'])
 all_names=[{'domain':domain,'source_key':key,**{field:r[field] for field in fields},
             'date_scope':'explicit_fixture' if domain=='editor' else 'source_identity_dates_retained_not_universal',
             'identity_merged':False} for domain,key,r in entries]
 write_csv(root/'NAME-CATALOGUE.csv',all_names,['domain','source_key',*fields,'date_scope','identity_merged'])
 write_json(root/'NAME-CATALOGUE.json',{'schema':'dlva-consolidated-name-catalogue/1','records':all_names,'research_entities_are_not_native_slots':True})
 # Reuse the known encoding-preserving replacement helpers, without invoking the legacy active verifier.
 helper_path=INPUT/'main/tools/verify_faction_display_names.py';specification=importlib.util.spec_from_file_location('legacy_names',helper_path)
 helper=importlib.util.module_from_spec(specification);specification.loader.exec_module(helper)
 native_values={key:value for a in editor for key,value in [(a['canonical_id'].upper(),a['native_primary_value']),('ST_'+a['canonical_id'].upper(),a['native_short_value'])]}
 display_values={r['canonical_id']:r['display_name'] for r in editor};staged=[]
 for relative,baseline in contract['baseline_files'].items():
  before=(INPUT/'main'/relative).read_bytes()
  if baseline['kind']=='localization':
   old=helper.localization_values(before,native_values);after=helper.replace_localization(before,native_values)
   restored=helper.replace_localization(after,old)
  else:
   id_field=baseline['id_field'];display_field=baseline['display_field'];old={r[id_field]:r[display_field] for r in helper.csv_rows(before)}
   after=helper.replace_csv(before,id_field,display_field,display_values);restored=helper.replace_csv(after,id_field,display_field,old)
  if restored!=before:raise ValueError('Unrelated bytes changed in '+relative)
  target=root/'staged-files'/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(after)
  staged.append({'active_relative_path':relative,'staged_relative_path':str(target.relative_to(output)).replace('\\','/'),'before_sha256':sha(before),'after_sha256':sha(after),
                 'changed':before!=after,'exact_value_only_reverse':True,'old_values':old})
 write_json(root/'ACTIVATION-CONTRACT.json',{'schema':'dlva-name-profile-staging/1','status':'COMPLETE_VERSIONED_NAMING_PROFILE_ACTIVE_MAIN_UNCHANGED',
  'files':staged,'source_inputs_unchanged':True,'legacy_frozen_naming_validator_modified':False,
  'integration_boundary':'Sole integrator must admit a coordinated successor naming contract and current-build receipts before activating staged labels. The old v1 exact-name gate must not be weakened to bless new bytes.',
  'editor_technical_key_prefixes':'Editor-emitted immutable IDs may still appear; no human display value contains a DLVA prefix or a duplicate composed prefix.',
  'native_runtime_tested':False,'UI_tested':False,'active_files_written':[]})
 write_json(root/'CONSOLIDATION-SUMMARY.json',{'editor_rows':len(editor),'editor_display_changes':sum(r['display_name']!=r['previous_display'] for r in editor),
  'editor_complete_name_exceptions':[r['canonical_id'] for r in editor if r['complete_name_exception']],
  'pool_rows':len(pool_names),'campaign_actor_rows':len(campaign),'new_v2_reference_ids':[r['actor_id'] for r in extensions],
  'shared_display_groups':len(shared),'aliases':len(aliases),'dated_Italian_rows':len(dated),'new_registry_ids_created':0,'entities_merged':0,
  'fallback_complete_pool_names':[r['research_key'] for r in pool_names if r['naming_rule']=='complete_source_name_exception']})
 return root

if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 root=build(args.output);print(json.dumps(load(root/'CONSOLIDATION-SUMMARY.json'),ensure_ascii=True))
