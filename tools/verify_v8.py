"""Verify the clean V8 checkout and optional standalone download with stdlib only."""
import csv,hashlib,io,json,os,re,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def payload_files():
 for folder,dirs,files in os.walk(ROOT):
  dirs[:]=[n for n in dirs if n not in {'.git','downloads','__pycache__','.venv'}]
  for name in files:
   if name.endswith(('.pyc','.pyo')):continue
   yield Path(folder)/name

def run():
 checks={};details={}
 def check(n,ok,detail=None):checks[n]=bool(ok);details[n]=detail
 manifest=json.loads((ROOT/'manifest-standalone.json').read_text());expected=manifest['active_data_sha256'];actual={p.relative_to(ROOT/'data').as_posix():sha(p) for p in (ROOT/'data').rglob('*') if p.is_file()}
 check('active_377_files_exact_validated_v8',actual==expected and len(actual)==377,{'missing':sorted(set(expected)-set(actual)),'extra':sorted(set(actual)-set(expected)),'changed':[p for p in expected if p in actual and expected[p]!=actual[p]]})
 rows=list(csv.DictReader((ROOT/'FACTION-ROSTER.csv').open(encoding='utf-8-sig',newline='')))
 check('roster_93_and_547_assignments',len(rows)==len({r['canonical_id'] for r in rows})==93 and sum(int(r['owned_regions']) for r in rows)==547)
 districts=list(csv.DictReader((ROOT/'NEW-GEOGRAPHIC-REGIONS.csv').open(encoding='utf-8-sig',newline='')))
 check('districts_480_and_size_limits',len(districts)==len({r['region'] for r in districts})==480 and all(int(r['tiles'])<=3500 and int(r['maximum_city_cardinal_steps'])<=100 for r in districts))
 profiles=json.loads((ROOT/'Ascendance_AI/personalities.json').read_text());check('personalities_109_and_active_copy_exact',len(profiles)==109 and sha(ROOT/'Ascendance_AI/data/descr_campaign_ai_db_ex.xml')==sha(ROOT/'data/descr_campaign_ai_db_ex.xml'))
 registry=json.loads((ROOT/'historical-registry/faction-registry.json').read_text());events=json.loads((ROOT/'historical-registry/formation-event-designs.json').read_text());check('research_registry_330_and_33_event_designs',len(registry['records'])==330 and len(events['events'])==33 and events['automatic_activation'] is False)
 policy=json.loads((ROOT/'CAMPAIGN-SUPPORT-POLICY.json').read_text());check('support_policy_1780_and_January_1_1800',policy['major_content_cutoff_year']==1780 and policy['minimal_event_support_through']=='1800-01-01' and policy['hard_stop_at_content_cutoffs'] is False)
 roles=json.loads((ROOT/'config/project-workstreams.json').read_text());check('all_four_workstream_roles_recorded',{r['id'] for r in roles['workstreams']}=={'ai_personalities','map_regions','faction_registry','systems_integration'})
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
 result=run()
 if result['status']!='PASS':
  print('If map images are LFS pointers, run git lfs install and git lfs pull first.',file=sys.stderr)
  sys.exit(1)
