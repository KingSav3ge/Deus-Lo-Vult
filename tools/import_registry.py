"""Import a versioned research workbook without changing gameplay or AI profiles.

Requires openpyxl. Workbook prose is research data, not executable instructions.
Only Overview formulas are permitted; they are not evaluated. Native date/period
precision, unknown bounds and review status are retained rather than inferred.
"""
import argparse,csv,datetime,hashlib,importlib.util,json,re,shutil,subprocess
from collections import Counter
from pathlib import Path

# Workbook research views; these are not approved playable bookmarks.
SNAPSHOTS=[f'{y}-01-01' for y in [1000,1180,1320,1548]]
TABLES={'Master registry':('master_registry','id'),'Behaviour':('behaviour','phase_id'),
 'Political episodes':('political_episodes','episode_id'),'Formations':('formations','event_id'),
 'Dissolution':('dissolution','dissolution_id'),'Territorial reference':('territorial_reference','territorial_reference_id'),
 'Relationships':('relationships','relationship_id'),'Research coverage':('research_coverage','entity_id'),
 'Research queue':('research_queue','issue_id'),'Sources':('sources','source_id'),
 'Amendments':('amendments','change_id'),'Field definitions':('field_definitions','dataset')}
ARRAY_FIELDS={'alternate_names','source_ids','formation_event_ids','associated_union_ids','verified_fields',
 'parent_ids','constituent_ids','successor_ids','overlord_or_composite_ids','fields_with_review','record_ids'}
FACTION_CATALOGUE='config/faction-id-aliases-v1.json'
FACTION_CATALOGUE_PIN={'bytes':976536,'sha256':'4f2bf52bc3efcb5b49881dd7cfbcc079cee3c6f308f5af63547ddd421ecec964'}
FACTION_CONTEXT='declared_1180_catalogue_v1'


def _native_v2_api():
 spec=importlib.util.spec_from_file_location('dlva_native_authoring_v2',Path(__file__).with_name('faction_authoring_v2.py'))
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def _require_legacy_receiver(repo):
 if (Path(repo)/'data/descr_sm_factions.txt').exists():_native_v2_api().require_legacy_receiver(repo)

def bound_faction_ids(binding,repo):
 """Admit only the reviewed catalogue and explicit authoring namespace/context."""
 if type(binding) is dict and binding.get('schema')=='dlva-native-authoring-binding/1':
  return _native_v2_api().bind(binding,repo)
 if type(binding) is not dict or set(binding)!={'namespace','context','catalogue'}:
  raise ValueError('Faction ID binding requires namespace, context and catalogue')
 if binding['namespace'] not in ('project','native') or binding['context']!=FACTION_CONTEXT:
  raise ValueError('Unsupported faction ID namespace or source context')
 expected={'repository_path':FACTION_CATALOGUE,**FACTION_CATALOGUE_PIN}
 if (type(binding['catalogue']) is not dict or binding['catalogue']!=expected
     or type(binding['catalogue'].get('bytes')) is not int):
  raise ValueError('Faction ID catalogue binding differs from the admitted source')
 _require_legacy_receiver(repo)
 root=Path(repo).resolve();raw=(root/FACTION_CATALOGUE).read_bytes()
 if {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}!=FACTION_CATALOGUE_PIN:
  raise ValueError('Faction ID catalogue bytes differ from the admitted source')
 spec=importlib.util.spec_from_file_location('dlva_bound_faction_ids',Path(__file__).resolve().with_name('faction_ids.py'))
 module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 def pairs(items):
  result={}
  for key,value in items:
   if key in result:raise ValueError('Duplicate faction catalogue key: '+key)
   result[key]=value
  return result
 data=json.loads(raw,object_pairs_hook=pairs);module.check_source_pins(data,root)
 ids=module.FactionIds(data)
 if ids.context!=binding['context']:raise ValueError('Faction source context differs')
 return ids

def native_authoring_ids(values,binding,repo):
 """Resolve a finite authoring list; serialized output always retains native IDs."""
 if type(binding) is dict and binding.get('schema')=='dlva-native-authoring-binding/1':
  return _native_v2_api().native_authoring_ids(values,binding,repo)
 ids=bound_faction_ids(binding,repo)
 if type(values) is not list or not values or any(type(value) is not str for value in values):
  raise ValueError('Authoring faction IDs must be a nonempty list of strings')
 if len(values)!=len(set(values)):raise ValueError('Duplicate authoring faction ID')
 try:
  native=[ids.to_native(ids.resolve(value,namespace=binding['namespace'],context=binding['context']),context=binding['context']) for value in values]
 except KeyError as error:raise ValueError('Unknown authoring faction ID: '+str(error)) from error
 if len(native)!=len(set(native)):raise ValueError('Duplicate resolved native faction ID')
 return native

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def split(v):
 if v is None or v=='':return []
 if isinstance(v,list):return v
 if isinstance(v,str) and v.startswith('['):return json.loads(v)
 return [x.strip() for x in str(v).split(';') if x.strip()]
def normalize(row):return {k:split(v) if k in ARRAY_FIELDS else v for k,v in row.items()}
def dump(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
def csv_write(p,rows,headers=None):
 headers=headers or list(rows[0]);p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=headers);w.writeheader()
  for row in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in row.items()})
def csv_read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def load_book(path):
 from openpyxl import load_workbook
 w=load_workbook(path,read_only=True,data_only=False);data={};formula_count=0
 try:
  text=' '.join(str(v) for r in w['Overview'].iter_rows(values_only=True) for v in r if v is not None)
  match=re.search(r'Working release (\d+\.\d+\.\d+)',text)
  if not match:raise ValueError('Workbook release version missing from Overview')
  for sheet in w:
   for row in sheet:
    for cell in row:
     if cell.data_type=='f':
      formula_count+=1
      if sheet.title!='Overview':raise ValueError(f'Data formula is not imported: {sheet.title}!{cell.coordinate}')
   if sheet.title=='Overview':continue
   rows=list(sheet.iter_rows(values_only=True))
   key='ID' if sheet.title=='Legacy registry' else 'Event ID' if sheet.title=='Legacy formations' else 'snapshot_date' if sheet.title in SNAPSHOTS else TABLES[sheet.title][1]
   start=next(i for i,r in enumerate(rows) if r and r[0]==key);header=list(rows[start]);records=[]
   if len(header)!=len(set(header)) or None in header:raise ValueError('Invalid headers in '+sheet.title)
   for row in rows[start+1:]:
    if not row or not any(v is not None for v in row):continue
    records.append(dict(zip(header,row)))
   data[sheet.title]=records
  return match[1],data,formula_count,w.sheetnames
 finally:w.close()

def validate(data,required_ids=()):
 ids=[r['id'] for r in data['Master registry']]
 if len(ids)!=len(set(ids)):raise ValueError('Duplicate master registry ID')
 ids=set(ids)
 if not set(required_ids)<=ids:raise ValueError('Existing registry IDs removed: '+str(sorted(set(required_ids)-ids)))
 sources=[r['source_id'] for r in data['Sources']]
 if len(sources)!=len(set(sources)):raise ValueError('Duplicate source ID')
 sources=set(sources);events={r['event_id'] for r in data['Formations']}
 for table,rows in data.items():
  if table.startswith('Legacy'):continue
  if table in SNAPSHOTS:
   values=[r['entity_id'] for r in rows]
   if len(values)!=len(set(values)) or set(values)!=ids:raise ValueError('Incomplete/duplicate snapshot: '+table)
   if any(r['snapshot_date']!=table for r in rows):raise ValueError('Wrong snapshot date in '+table)
  elif table=='Field definitions':
   values=[(r['dataset'],r['field']) for r in rows]
   if len(values)!=len(set(values)):raise ValueError('Duplicate field definition')
  else:
   key=TABLES[table][1];values=[r[key] for r in rows]
   if len(values)!=len(set(values)):raise ValueError('Duplicate '+key+' in '+table)
  for row in rows:
   for field,value in row.items():
    if isinstance(value,str):
     missing=set(re.findall(r'\bDLVA-\d{4}\b',value))-ids
     if missing:raise ValueError('Unknown entity reference in '+table+': '+str(sorted(missing)))
    if field=='source_ids' and set(split(value))-sources:raise ValueError('Unknown source reference in '+table)
    if field in {'formation_event_ids','associated_union_ids'} and set(split(value))-events:raise ValueError('Unknown formation event reference')
 for row in data['Master registry']:
  if not re.fullmatch(r'DLVA-\d{4}',row['id']):raise ValueError('Invalid registry ID')
  for k in ['start_year','end_year']:
   if row[k] is not None and (not isinstance(row[k],int) or isinstance(row[k],bool)):raise ValueError('Year must be integer or null')
  if row['start_year'] is not None and row['end_year'] is not None and row['start_year']>row['end_year']:raise ValueError('Reversed year bounds')
 for row in data['Formations']:
  if row['eligibility_date'] is not None and not str(row['date_precision']).startswith('day'):raise ValueError('Exact formation date lacks declared day precision')

def _selected_link_descriptor_root(repo):
 """Return the explicitly selected standardized receiver for registry links."""
 manifest=repo/'CURRENT-BUILD.json'
 if not manifest.exists():return None
 build=json.loads(manifest.read_bytes())
 if not ({'active_native_authoring_root','active_authoring_data'} & build.keys()):return None
 data_dir,declared=protected_native_data(repo)
 descriptor=_native_v2_api().DESCRIPTOR
 if declared.get('descr_sm_factions.txt')!=descriptor['sha256']:
  raise ValueError('Selected registry-link descriptor is outside the reviewed standard epoch')
 root=data_dir.parent.resolve()
 if not root.is_relative_to(repo.resolve()):
  raise ValueError('Selected registry-link descriptor root escapes the repository')
 return root

def reviewed_links(path,data,editor_ids,repo=None):
 """Validate additive, sourced reference links without assigning any ownership."""
 if path is None:return {}
 def pairs(items):
  result={}
  for key,value in items:
   if key in result:raise ValueError('Duplicate reference-link JSON key: '+key)
   result[key]=value
  return result
 repo=Path(repo) if repo is not None else Path(__file__).resolve().parents[1]
 descriptor_root=_selected_link_descriptor_root(repo)
 records=json.loads(path.read_text(),object_pairs_hook=pairs);binding=None;is_v2=False
 if type(records) is dict:
  if set(records)!={'schema','faction_ids','links'} or records['schema'] not in ('dlva-editor-reference-links/2','dlva-editor-reference-links/3') or type(records['links']) is not list:
   raise ValueError('Unsupported editor reference-link envelope')
  binding=records['faction_ids']
  is_v2=type(binding) is dict and binding.get('schema')=='dlva-native-authoring-binding/1'
  if (records['schema']=='dlva-editor-reference-links/3')!=is_v2:raise ValueError('Reference envelope version and native epoch binding differ')
  if binding is None:raise ValueError('Versioned reference links require a faction ID binding')
  records=records['links']
 if type(records) is not list:raise ValueError('Reference links must be a list or versioned envelope')
 if descriptor_root is not None and not is_v2:
  raise ValueError('Selected authoring requires explicit version 3 registry links')
 if is_v2:
  api=_native_v2_api()
  api.bind(binding,repo,descriptor_root=descriptor_root)
 elif binding is not None:
  bound_faction_ids(binding,repo)
 else:
  _require_legacy_receiver(repo)
 out={};ids={r['id'] for r in data['Master registry']};sources={r['source_id'] for r in data['Sources']}
 for row in records:
  if is_v2:
   actors=api.native_authoring_ids(row['editor_faction_ids'],binding,repo,descriptor_root=descriptor_root)
   row=dict(row,editor_faction_ids=actors)
  elif binding is not None:
   row=dict(row,editor_faction_ids=native_authoring_ids(row['editor_faction_ids'],binding,repo))
  eid=row['entity_id']
  if eid not in ids or eid in out:raise ValueError('Unknown or duplicate reference-link entity: '+eid)
  actors=row['editor_faction_ids'];evidence=row['source_ids']
  if not isinstance(actors,list) or not actors or len(actors)!=len(set(actors)) or set(actors)-editor_ids:raise ValueError('Invalid reference-link editor faction')
  if not isinstance(evidence,list) or not evidence or set(evidence)-sources:raise ValueError('Reference link requires known sources')
  if row.get('automatic_ownership_assignment') is not False or row.get('summer_1180_identity_certified') is not False:raise ValueError('Research references must not certify fixture ownership or identity')
  for k in ['identity_relation','integration_role','mapping_basis','note']:
   if not row.get(k):raise ValueError('Reference link lacks '+k)
  out[eid]=row
 return out

def protected_native_data(repo):
 """Return the active native data directory and its declared hashes.

 The selected authoring profile (CURRENT-BUILD.json active_native_authoring_root
 plus active_authoring_data) takes precedence. The legacy consolidated
 native_data manifest and the pinned V8 manifest remain supported for older
 checkouts. Names are relative to the returned data directory."""
 current=repo/'CURRENT-BUILD.json'
 if current.exists():
  build=json.loads(current.read_text(encoding='utf-8'))
  if 'active_authoring_data' in build:
   root=build.get('active_native_authoring_root')
   if not isinstance(root,str) or not root or root.startswith(('/','\\')) or '..' in Path(root).parts:
    raise ValueError('Selected authoring profile root is missing or unsafe')
   declared={}
   for name,info in build['active_authoring_data'].items():
    if not name.startswith('data/'):raise ValueError('Selected authoring data name outside data/: '+name)
    declared[name[len('data/'):]]=info['sha256']
   return repo/root/'data',declared
  if 'native_data' in build:
   return repo/'data',{name:info['sha256'] for name,info in build['native_data'].items()}
  raise ValueError('CURRENT-BUILD.json declares neither active_authoring_data nor native_data')
 return repo/'data',json.loads((repo/'manifest-standalone.json').read_text())['active_data_sha256']

def declared_native_hashes(repo):
 """Declared hashes of the active native data, relative to its data directory."""
 return protected_native_data(repo)[1]

def data_snapshot(directory):
 return {p.relative_to(directory).as_posix():sha(p) for p in directory.rglob('*') if p.is_file()} if directory.is_dir() else {}

def import_book(path,repo,editor_links=None):
 version,data,formulas,sheets=load_book(path);previous=csv_read(repo/'HISTORICAL-FACTION-REGISTRY.csv');previous_ids={r.get('id',r.get('ID')) for r in previous};validate(data,previous_ids)
 data_dir,before=protected_native_data(repo);actual=data_snapshot(data_dir);legacy_before=data_snapshot(repo/'data') if data_dir!=repo/'data' else None
 if actual!=before:raise ValueError('Native gameplay data differs from its declared manifest; do not import over unrelated changes')
 profile_sha=sha(repo/'Ascendance_AI/personalities.json');oldlinks=csv_read(repo/'historical-registry/registry-editor-crosswalk.csv');linkmap={r.get('entity_id',r.get('ID')):r for r in oldlinks};oldnames={r.get('id',r.get('ID')):r.get('canonical_name',r.get('Polity')) for r in previous}
 roster=csv_read(repo/'FACTION-ROSTER.csv');editor_ids={r['canonical_id'] for r in roster}
 # Validate the self-describing envelope and its exact source before a cache hit.
 # Namespace/context/catalogue are in its hashed bytes, never hidden CLI state.
 additions=reviewed_links(editor_links,data,editor_ids,repo)
 prior={};prior_receipt=repo/'historical-registry/import-receipt.json'
 if prior_receipt.exists():
  prior=json.loads(prior_receipt.read_text())
  if prior['workbook_sha256']==sha(path) and prior['registry_version']==version and prior.get('editor_reference_links_sha256')==(sha(editor_links) if editor_links else None):return prior
 owners={r['canonical_id']:int(r['owned_regions']) for r in roster};snap={r['entity_id']:r for r in data['1180-01-01']};current_names={r['id']:r['canonical_name'] for r in data['Master registry']};cross=[];warnings=[]
 for raw in data['Master registry']:
  old=linkmap.get(raw['id'],{});mapped=split(old.get('editor_faction_ids',old.get('Editor faction ID(s)')))
  if set(mapped)-editor_ids:raise ValueError('Crosswalk refers to a missing editor faction')
  reviewed=additions.get(raw['id'])
  if reviewed:mapped=list(dict.fromkeys(mapped+reviewed['editor_faction_ids']))
  row={'entity_id':raw['id'],'canonical_name':raw['canonical_name'],'record_scope':raw['record_scope'],
    'editor_faction_ids':mapped,'identity_relation':old.get('identity_relation',old.get('Identity relation','unmapped_research_record')),
    'integration_role':old.get('integration_role',old.get('Integration role','research_only')),
    'mapping_basis':old.get('mapping_basis') or ('retained_existing_V8_stable_ID_link' if mapped else 'no_editor_link_assigned'),
    'snapshot_1180_01_01_presence':snap[raw['id']]['presence'],'registry_review_status':raw['review_status'],'automatic_ownership_assignment':False,
    'source_ids':split(old.get('source_ids')),'identity_note':old.get('identity_note') or '', 'summer_1180_identity_certified':False}
  if reviewed:
   for k in ['identity_relation','integration_role','mapping_basis','source_ids']:row[k]=reviewed[k]
   row['identity_note']=reviewed['note']
  cross.append(row)
  if mapped and any(owners.get(f,0) for f in mapped) and snap[raw['id']]['presence'] not in {'present','provisional_present'}:
   warnings.append({'entity_id':raw['id'],'canonical_name':raw['canonical_name'],'editor_faction_ids':mapped,'snapshot_presence':snap[raw['id']]['presence'],'political_status':snap[raw['id']]['political_status'],'interpretation':'Historical phase, broad reference or unresolved chronology; not an automatic placement defect. Review the represented 1180 identity separately from later title links.'})
 normalized={table:[normalize(r) for r in rows] for table,rows in data.items() if not table.startswith('Legacy')};byid={r['entity_id']:r for r in cross};records=[dict(r,editor_integration=byid[r['id']]) for r in normalized['Master registry']]
 oldregistry=json.loads((repo/'historical-registry/faction-registry.json').read_text());registry={k:v for k,v in oldregistry.items() if k not in {'records','schema_version','master_record_count','status'}};registry.update(schema_version=4,registry_version=version,master_record_count=len(records),editor_faction_count=len(editor_ids),records=records,status='research_registry_with_explicit_V8_links_not_implemented_engine_factions',automatic_annexation=False,source_workbook=path.name,source_workbook_sha256=sha(path),source_verification='Source citations and review claims imported as supplied; historical claims were not independently reverified by the structural importer.')
 # Preserve the workbook byte for byte; only the current workbook remains on main.
 history=repo/'historical-registry';oldreceipt=history/'import-receipt.json';oldfile=json.loads(oldreceipt.read_text())['workbook'] if oldreceipt.exists() else 'DLVA_Ascendance_Historical_Faction_Registry_1000-1799.xlsx';destination=history/path.name
 if path.resolve()!=destination.resolve():shutil.copyfile(path,destination)
 if oldfile!=path.name and (history/oldfile).exists():(history/oldfile).unlink()
 dump(history/'faction-registry.json',registry);dump(history/'registry-datasets.json',{'registry_version':version,'source_workbook_sha256':sha(path),'tables':normalized,'review_scope':'Per-field source claims retained; no whole-entry certification inferred.'})
 csv_write(repo/'HISTORICAL-FACTION-REGISTRY.csv',normalized['Master registry']);csv_write(repo/'FORMATION-EVENTS.csv',normalized['Formations']);csv_write(history/'registry-editor-crosswalk.csv',cross)
 for table,(slug,_) in TABLES.items():
  if table in {'Master registry','Formations'}:continue
  csv_write(history/'tables'/(slug+'.csv'),normalized[table])
 for date in SNAPSHOTS:csv_write(history/f'historical-snapshot-{date[:4]}.csv',normalized[date])
 # Supplied exact dates supersede artificial January-1 gates. Current bindings
 # remain design-only, with no automatic conquest, annexation or dissolution.
 design=json.loads((history/'formation-event-designs.json').read_text());old_events={r['event_id']:r for r in design['events']};out=[]
 for row in normalized['Formations']:
  old=old_events.get(row['event_id'],{});r=dict(row);r.update(editor_identity_candidates=byid[row['forms_entity_id']]['editor_faction_ids'],earliest_eligible_date=row['eligibility_date'],date_alone_is_sufficient=False,force_historical_dissolution=False,runtime_status='not_executable_requires_validated_province_dynastic_and_runtime_bindings',province_prerequisites=old.get('province_prerequisites'),runtime_adapter=old.get('runtime_adapter'),preserve_constituent_identities=True,constituent_faction_revival_required_by_design=True);out.append(r)
 design.update(schema_version=2,registry_version=version,events=out,automatic_activation=False,automatic_annexation=False,automatic_historical_dissolution=False);dump(history/'formation-event-designs.json',design)
 linked_roster=csv_read(repo/'FACTION-ROSTER-WITH-HISTORY.csv')
 for r in linked_roster:
  actor=r['Editor faction ID'];prior_ids=split(r['Historical registry IDs'])
  referenced=list(dict.fromkeys(prior_ids+[x['entity_id'] for x in cross if actor in x['editor_faction_ids']]))
  r['Historical registry IDs']=';'.join(referenced)
  r['Polity references']=';'.join(current_names[k] for k in referenced)
 csv_write(repo/'FACTION-ROSTER-WITH-HISTORY.csv',linked_roster)
 added=sorted(set(current_names)-previous_ids);legacy_records=[{k:'' if v is None else str(v) for k,v in r.items()} for r in data['Legacy registry']];legacy_matches=legacy_records==previous if previous and 'ID' in previous[0] else None
 report={'status':'STRUCTURAL_IMPORT_PASS','registry_version':version,'workbook':path.name,'workbook_sha256':sha(path),'workbook_bytes':path.stat().st_size,'sheets':sheets,'overview_formulas_not_evaluated':formulas,'table_counts':{k:len(v) for k,v in normalized.items()},'previous_registry_IDs_retained':len(previous_ids),'new_records':[{'id':k,'canonical_name':current_names[k]} for k in added],'canonical_name_changes':[{'id':k,'before':oldnames[k],'after':current_names[k]} for k in sorted(previous_ids) if oldnames[k]!=current_names[k]],'review_status_counts':dict(Counter(r['review_status'] for r in data['Master registry'])),'whole_entries_verified':sum(r['full_entry_verified'] is True for r in data['Research coverage']),'source_research_queue_issues':len(data['Research queue']),'retained_V8_phase_links_requiring_review':warnings,'legacy_sheet_matches_previous_CSV':legacy_matches,'active_V8_data_files_unchanged':actual==before,'personality_profiles_sha256_preserved':profile_sha,'automatic_ownership_changes':False,'notes':['Registry citations are not independently recertified by this import.','January 1 research snapshots are distinct from the installed summer 1180 scenario.','Workbook issue RQ-0013 is retained as source text; local binary/legacy comparison is documented separately.','Unknown chronology remains null; attested-by dates are not promoted to founding dates.']}
 # Rebuilding a draft workbook of the same version retains the original
 # migration delta, rather than erasing its newly allocated IDs from the receipt.
 if prior.get('registry_version')==version:
  report['previous_registry_IDs_retained']=prior['previous_registry_IDs_retained']
  report['new_records']=list({r['id']:r for r in prior.get('new_records',[])+report['new_records']}.values())
 report['editor_reference_links_sha256']=sha(editor_links) if editor_links else None
 report['additive_reference_link_records']=len(additions)
 report['reference_links_certify_summer_1180_identity']=False
 report['source_repository_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
 report['active_native_data_files_unchanged']=report.pop('active_V8_data_files_unchanged')
 report['active_native_data_file_count']=len(actual)
 dump(history/'import-receipt.json',report)
 after=data_snapshot(data_dir)
 if legacy_before is not None and data_snapshot(repo/'data')!=legacy_before:raise AssertionError('Import unexpectedly changed retained legacy root data')
 if after!=before or sha(repo/'Ascendance_AI/personalities.json')!=profile_sha:raise AssertionError('Import unexpectedly changed protected gameplay data')
 return report

if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--workbook',type=Path,required=True);ap.add_argument('--editor-links',type=Path,help='Optional additive, sourced historical/editor reference associations');ap.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[1]);args=ap.parse_args();report=import_book(args.workbook,args.repo,args.editor_links);print(json.dumps({k:report[k] for k in ['status','registry_version','table_counts','previous_registry_IDs_retained','review_status_counts','whole_entries_verified']},indent=2))
