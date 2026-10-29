"""Verify the clean V8 checkout and optional standalone download with stdlib only."""
import csv,hashlib,io,json,os,re,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def payload_files(root=ROOT):
 for folder,dirs,files in os.walk(root):
  dirs[:]=[n for n in dirs if n not in {'.git','downloads','__pycache__','.venv'}]
  for name in files:
   if name=='.git' or name.endswith(('.pyc','.pyo')):continue
   yield Path(folder)/name

def lfs_pointer_paths(root=ROOT):
 """Detect unresolved Git LFS objects before parsing map images or ZIP files."""
 paths=list(payload_files(root));package=root/'downloads/ascendance-geography-factions-v8.zip'
 if package.is_file():paths.append(package)
 pointers=[]
 for p in paths:
  with p.open('rb') as f:header=f.read(64)
  if header.startswith(b'version https://git-lfs.github.com/spec/v1'):
   pointers.append(p.relative_to(root).as_posix())
 return sorted(pointers)

def run():
 checks={};details={}
 def check(n,ok,detail=None):checks[n]=bool(ok);details[n]=detail
 pointers=lfs_pointer_paths();check('git_lfs_placeholders_absent',not pointers,pointers)
 if pointers:
  result={'status':'FAIL','checks':checks,'details':details,'root':str(ROOT),'resolution':'Download the editor-ready V8 standalone ZIP, or run git lfs install and git lfs pull in a Git checkout. Source archives with LFS placeholders cannot be opened in the editor.'}
  print(json.dumps(result,indent=2));return result
 manifest=json.loads((ROOT/'manifest-standalone.json').read_text());expected=manifest['active_data_sha256'];actual={p.relative_to(ROOT/'data').as_posix():sha(p) for p in (ROOT/'data').rglob('*') if p.is_file()}
 check('active_377_files_match_current_manifest',actual==expected and len(actual)==377,{'missing':sorted(set(expected)-set(actual)),'extra':sorted(set(actual)-set(expected)),'changed':[p for p in expected if p in actual and expected[p]!=actual[p]]})
 audit=json.loads((ROOT/'validation/workstream-handoffs-integration.json').read_text());revision=manifest['map_revision']
 check('default_ife_benin_map_matches_independent_58_check_audit',audit['status']=='PASS' and len(audit['checks'])==58 and all(audit['checks'].values()) and audit['candidate_active_data_sha256']==actual and revision['id']=='v8-ife-benin-cores-1' and revision['approved_as_default_by_user'] is True and set(revision['active_files_changed'])==set(audit['changed_active_files']) and len(audit['changed_active_files'])==8 and revision['changed_pixels']==audit['changed_pixels']==1358 and manifest['counts']=={'factions':93,'owned_regions':547,'region_definitions':1803,'city_markers':1781,'physical_ports':608,'new_geographic_districts':482,'AI_profiles':109})
 rows=list(csv.DictReader((ROOT/'FACTION-ROSTER.csv').open(encoding='utf-8-sig',newline='')))
 check('roster_93_and_547_assignments',len(rows)==len({r['canonical_id'] for r in rows})==93 and sum(int(r['owned_regions']) for r in rows)==547)
 districts=list(csv.DictReader((ROOT/'NEW-GEOGRAPHIC-REGIONS.csv').open(encoding='utf-8-sig',newline='')))
 check('districts_482_and_size_limits',len(districts)==len({r['region'] for r in districts})==482 and all(int(r['tiles'])<=3500 and int(r['maximum_city_cardinal_steps'])<=100 for r in districts))
 profiles=json.loads((ROOT/'Ascendance_AI/personalities.json').read_text());check('personalities_109_and_active_copy_exact',len(profiles)==109 and sha(ROOT/'Ascendance_AI/data/descr_campaign_ai_db_ex.xml')==sha(ROOT/'data/descr_campaign_ai_db_ex.xml'))
 registry=json.loads((ROOT/'historical-registry/faction-registry.json').read_text());events=json.loads((ROOT/'historical-registry/formation-event-designs.json').read_text());receipt=json.loads((ROOT/'historical-registry/import-receipt.json').read_text());tables=json.loads((ROOT/'historical-registry/registry-datasets.json').read_text())['tables'];ids={r['id'] for r in registry['records']}
 check('research_registry_v020_351_and_33_event_designs',registry['registry_version']=='0.2.0' and len(registry['records'])==len(ids)==351 and {f'DLVA-{i:04d}' for i in range(1,352)}==ids and len(events['events'])==33 and events['automatic_activation'] is False)
 check('source_workbook_preserved_exactly',sha(ROOT/'historical-registry'/receipt['workbook'])==receipt['workbook_sha256']==registry['source_workbook_sha256'] and len(list((ROOT/'historical-registry').glob('*.xlsx')))==1)
 source_ids={r['source_id'] for r in tables['Sources']};references_ok=True
 for table,records in tables.items():
  for row in records:
   for field,value in row.items():
    for text in (value if isinstance(value,list) else [value]):
     if isinstance(text,str) and not set(re.findall(r'\bDLVA-\d{4}\b',text))<=ids:references_ok=False
    if field=='source_ids' and (not isinstance(value,list) or not set(value)<=source_ids):references_ok=False
 check('registry_entity_and_source_references_resolve',references_ok and len(source_ids)==89)
 snapshots_ok=True
 for date in ['1000-01-01','1180-01-01','1320-01-01','1548-01-01']:
  records=tables[date];snapshots_ok=snapshots_ok and len(records)==351 and {r['entity_id'] for r in records}==ids and all(r['snapshot_date']==date for r in records)
 check('all_four_research_snapshots_cover_351_unique_entities',snapshots_ok)
 master={r['id']:r for r in tables['Master registry']};crosswalk=list(csv.DictReader((ROOT/'historical-registry/registry-editor-crosswalk.csv').open(encoding='utf-8-sig')));editor_ids={r['canonical_id'] for r in rows}
 check('research_crosswalk_preserves_valid_engine_links_without_auto_assignment',len(crosswalk)==351 and {r['entity_id'] for r in crosswalk}==ids and all(set(json.loads(r['editor_faction_ids']))<=editor_ids and r['automatic_ownership_assignment']=='False' for r in crosswalk))
 check('field_level_reviews_and_unknown_chronology_not_promoted',all(r['overall_confidence']=='unassessed_as_complete_entry' for r in master.values()) and all(r['full_entry_verified'] is False for r in tables['Research coverage']) and all({k:v for k,v in r.items() if k!='editor_integration'}==master[r['id']] for r in registry['records']))
 check('formation_date_precision_and_conditional_effects_preserved',all(r['earliest_eligible_date']==r['eligibility_date'] and (r['eligibility_date'] is None or r['date_precision'].startswith('day')) and r['date_alone_is_sufficient'] is False and r['force_historical_dissolution'] is False for r in events['events']))
 policy=json.loads((ROOT/'CAMPAIGN-SUPPORT-POLICY.json').read_text());check('support_policy_1780_and_January_1_1800',policy['major_content_cutoff_year']==1780 and policy['minimal_event_support_through']=='1800-01-01' and policy['hard_stop_at_content_cutoffs'] is False)
 bookmarks=json.loads((ROOT/'config/campaign-bookmarks.json').read_text());check('event_bookmarks_remain_provisional_and_snapshots_are_not_fixed_starts',bookmarks['selection_status']=='provisional_no_playable_bookmark_selected' and bookmarks['research_snapshot_dates_are_locked_campaign_starts'] is False and bookmarks['installed_editor_baseline']['approved_as_final_playable_bookmark'] is False and all(r['status']=='user_example_not_selected' and r['exact_start_date'] is None for r in bookmarks['candidates']) and policy['registry_snapshot_dates_are_fixed_campaign_starts'] is False)
 roles=json.loads((ROOT/'config/project-workstreams.json').read_text());check('all_four_workstream_roles_recorded',{r['id'] for r in roles['workstreams']}=={'ai_personalities','map_regions','faction_registry','systems_integration'})
 actors=json.loads((ROOT/'historical-registry/editor-baseline/editor_actor_registry.json').read_text());links=json.loads((ROOT/'historical-registry/editor-baseline/historical_editor_links.json').read_text());missing=json.loads((ROOT/'historical-registry/editor-baseline/unmapped_editor_actors.json').read_text())
 check('editor_baseline_has_93_actors_104_links_and_21_explicit_research_gaps',len(actors)==93 and {r['editor_faction_id'] for r in actors}==editor_ids and sum(r['assigned_region_count'] for r in actors)==547 and len(links)==104 and {(r['editor_faction_id'],r['entity_id']) for r in links}=={(f,r['entity_id']) for r in crosswalk for f in json.loads(r['editor_faction_ids'])} and len(missing)==21 and all(not r['historical_entity_ids'] and r['editor_faction_id']!='slave' for r in missing) and all(r['automatic_gameplay_changes'] is False for r in actors))
 matrix=ROOT/'Ascendance_AI/matrix';matrix_receipt=json.loads((matrix/'SOURCE_RECEIPT.json').read_text());fm=list(csv.DictReader((matrix/'faction_matrix.csv').open(encoding='utf-8-sig')));pv=list(csv.DictReader((matrix/'profile_variants.csv').open(encoding='utf-8-sig')));directed=list(csv.DictReader((matrix/'directed_relations.csv').open(encoding='utf-8-sig')))
 check('personality_matrix_keeps_93_actors_109_profiles_and_8556_directed_relations',len(fm)==93 and {r['canonical_id'] for r in fm}==editor_ids and len(pv)==109 and {r['profile_key'] for r in pv}==set(profiles) and len(directed)==8556 and len({(r['observer_id'],r['target_id']) for r in directed})==8556 and all(r['observer_id'] in editor_ids and r['target_id'] in editor_ids and r['observer_id']!=r['target_id'] for r in directed) and all(sha(ROOT/n)==value for n,value in matrix_receipt['files'].items()))
 handoff=json.loads((ROOT/'reports/workstream-handoff-receipt.json').read_text());changed_received=[str(Path(packet['destination'])/n) for packet in handoff['copied_packets'] for n,digest in packet['received_files'].items() if sha(ROOT/packet['destination']/n)!=digest]
 check('received_reference_packet_bytes_preserved',not changed_received,changed_received)
 contents=json.loads((ROOT/'PACKAGE-CONTENTS.json').read_text())['files'];files={p.relative_to(ROOT).as_posix():p for p in payload_files()};check('current_inventory_complete',set(files)==set(contents)|{'PACKAGE-CONTENTS.json'})
 mismatches=[n for n,row in contents.items() if n not in files or files[n].stat().st_size!=row['bytes'] or sha(files[n])!=row['sha256']];check('all_current_payload_file_hashes_match',not mismatches,mismatches)
 check('old_archive_parts_and_overlay_absent',not (ROOT/'sources/archives').exists() and not (ROOT/'Ascendance_AI_commit_e4142aa_overlay.zip').exists() and not (ROOT/'provenance').exists())
 package=ROOT/'downloads/ascendance-geography-factions-v8.zip'
 if package.exists():
  receipt=json.loads(package.with_suffix('.zip.receipt.json').read_text());check('standalone_archive_sha256',sha(package)==receipt['sha256'])
  with zipfile.ZipFile(package) as z:
   prefix='ascendance-geography-factions-v8/';names=z.namelist();rel=[n.removeprefix(prefix) for n in names];check('standalone_single_safe_root',all(n.startswith(prefix) and '..' not in Path(n).parts for n in names) and len(names)==len(set(n.lower() for n in names)))
   check('standalone_payload_matches_checkout',set(rel)==set(files) and all(hashlib.sha256(z.read(prefix+n)).hexdigest()==sha(p) for n,p in files.items()))
   check('standalone_crc',z.testzip() is None)
 result={'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'details':details,'active_data_files':len(actual),'root':str(ROOT)}
 print(json.dumps(result,indent=2));return result

if __name__=='__main__':
 if (ROOT/'CURRENT-BUILD.json').exists():
  from verify_current import main
  sys.exit(main())
 result=run()
 if result['status']!='PASS':
  print('If map images are LFS pointers, run git lfs install and git lfs pull first.',file=sys.stderr)
  sys.exit(1)
