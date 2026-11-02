"""Semantic and adversarial checks for full-source name consolidation."""
import importlib.util,json,shutil,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('standard_names',HERE/'verify_standard_names.py');names=importlib.util.module_from_spec(spec);spec.loader.exec_module(names)

class NamesTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(dir=HERE/'faction-names');self.root=Path(self.temp.name)/'profile';shutil.copytree(names.DEFAULT,self.root)
 def tearDown(self):self.temp.cleanup()
 def change(self,file,fn):
  path=self.root/file;data=names.load(path);fn(data);path.write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
 def failure(self,expected):
  report=names.verify(self.root);self.assertEqual(report['status'],'FAIL',report);self.assertIn(expected,report['error'])
 def test_complete_corpus_and_native_inverse(self):
  report=names.verify(self.root);self.assertEqual(report['status'],'PASS',report);self.assertEqual(report['counts']['combined_name_rows'],983)
 def test_duplicate_identity_cannot_replace_Burgundy_county(self):
  self.change('POOL-NAMES.json',lambda rows:next(r for r in rows if r['research_key']=='DLVA-0057').update(research_key='DLVA-0044'))
  self.failure('Pool identity coverage')
 def test_title_cleanup_cannot_change_source_dates(self):
  self.change('POOL-NAMES.json',lambda rows:rows[0]['source_metadata'].update(historical_start_year=1066))
  self.failure('Source pool dates')
 def test_1428_evidence_cannot_be_relabelled1415(self):
  self.change('CAMPAIGN-ACTOR-NAMES.json',lambda rows:next(r for r in rows if r['actor_id']=='chalco-polities')['source_metadata'].update(first_proposed_year='1415'))
  self.failure('Campaign metadata or1428')
 def test_legacy_alias_loss_rejected(self):
  path=self.root/'ALIASES.csv';rows=names.csv_rows(path);rows=[r for r in rows if not(r['domain']=='editor' and r['source_key']=='england')]
  import csv
  with path.open('w',encoding='utf-8-sig',newline='') as out:
   writer=csv.DictWriter(out,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
  self.failure('Editor legacy alias lost')
 def test_researched1185_name_cannot_be_backdated1180(self):
  self.change('DATED-NAMES.json',lambda data:data['rows'][0].update(year=1180));self.failure('Dated phase evidence changed')
 def test_dated_name_cannot_allocate_native_actor(self):
  self.change('DATED-NAMES.json',lambda data:data['rows'][0].update(native_binding='milan'));self.failure('Dated proposal activated')
 def test_composed_native_prefix_rejected(self):
  self.change('EDITOR-NAMES.json',lambda rows:rows[0].update(native_primary_value='England - Kingdom of England'));self.failure('Native name fields disagree')
 def test_unrelated_native_text_cannot_be_blessed(self):
  path=self.root/'staged-files/data/text/expanded_geo.txt';raw=path.read_bytes()+b'\x20\x00';path.write_bytes(raw)
  self.change('ACTIVATION-CONTRACT.json',lambda data:next(x for x in data['files'] if x['active_relative_path']=='data/text/expanded_geo.txt').update(after_sha256=names.sha(raw)))
  self.failure('Unrelated native or roster bytes changed')
 def test_diacritics_survive_default_windows_encoding(self):
  rows=names.load(self.root/'EDITOR-NAMES.json');by={r['canonical_id']:r for r in rows}
  self.assertEqual(by['tarascans']['basic_name'],'Purépecha');self.assertEqual(by['dlva_taino']['basic_name'],'Taíno');self.assertEqual(by['zenu']['basic_name'],'Zenú')
  pool={r['research_key']:r for r in names.load(self.root/'POOL-NAMES.json')};self.assertEqual(pool['DLVA-0341']['basic_name'],'Māori')
 def test_same_label_keeps_distinct_Sicilian_scopes(self):
  pool={r['research_key']:r for r in names.load(self.root/'POOL-NAMES.json')}
  self.assertEqual(pool['DLVA-0073']['display_name'],pool['DLVA-0074']['display_name']);self.assertNotEqual(pool['DLVA-0073']['source_metadata'],pool['DLVA-0074']['source_metadata'])

if __name__=='__main__':unittest.main(verbosity=2)
