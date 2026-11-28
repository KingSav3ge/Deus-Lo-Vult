"""Data-safety checks for registry migration; no engine or gameplay emulation."""
import copy,csv,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from import_registry import SNAPSHOTS,validate,normalize,csv_write,load_book,reviewed_links,declared_native_hashes,protected_native_data,sha

def fixture():
 entity={'id':'DLVA-0001','canonical_name':'Example polity','start_year':None,'end_year':None,'source_ids':'S001','formation_event_ids':None,'associated_union_ids':None}
 data={'Master registry':[entity],'Sources':[{'source_id':'S001'}],'Formations':[{'event_id':'UN-EXAMPLE','forms_entity_id':'DLVA-0001','eligibility_date':None,'date_precision':'year_inherited_unverified'}]}
 data.update({date:[{'snapshot_date':date,'entity_id':'DLVA-0001','presence':'uncertain'}] for date in SNAPSHOTS});return data

class RegistrySafety(unittest.TestCase):
 def test_existing_id_cannot_disappear(self):
  with self.assertRaisesRegex(ValueError,'Existing registry IDs removed'):validate(fixture(),{'DLVA-0001','DLVA-0002'})
 def test_duplicate_entity_cannot_silently_replace_another(self):
  data=fixture();data['Master registry'].append(copy.deepcopy(data['Master registry'][0]))
  with self.assertRaisesRegex(ValueError,'Duplicate master'):validate(data)
 def test_broken_source_reference_is_rejected(self):
  data=fixture();data['Master registry'][0]['source_ids']='S999'
  with self.assertRaisesRegex(ValueError,'Unknown source'):validate(data)
 def test_broken_relationship_reference_is_rejected(self):
  data=fixture();data['Relationships']=[{'relationship_id':'RL-0001','subject_id':'DLVA-0001','object_id':'DLVA-9999'}]
  with self.assertRaisesRegex(ValueError,'Unknown entity'):validate(data)
 def test_snapshot_cannot_omit_a_record(self):
  data=fixture();data[SNAPSHOTS[0]]=[]
  with self.assertRaisesRegex(ValueError,'Incomplete/duplicate snapshot'):validate(data)
 def test_year_only_gate_cannot_gain_a_january_first_date(self):
  data=fixture();data['Formations'][0]['eligibility_date']='1707-01-01'
  with self.assertRaisesRegex(ValueError,'Exact formation date lacks'):validate(data)
 def test_unknowns_and_source_arrays_survive_export(self):
  validate(fixture());row=normalize({'id':'DLVA-0001','start_year':None,'source_ids':'S001; S002','parent_ids':None});self.assertIsNone(row['start_year']);self.assertEqual(row['parent_ids'],[])
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)/'out.csv';csv_write(p,[row])
   with p.open(encoding='utf-8-sig',newline='') as f:out=next(csv.DictReader(f))
   self.assertEqual(json.loads(out['source_ids']),['S001','S002']);self.assertEqual(out['start_year'],'')
 def test_workbook_data_formula_is_not_executed_or_imported(self):
  from openpyxl import Workbook
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)/'input.xlsx';w=Workbook();w.active.title='Overview';w.active['A1']='Working release 0.2.0';s=w.create_sheet('Master registry');s.append(['id','start_year']);s.append(['DLVA-0001','=1+1']);w.save(p)
   with self.assertRaisesRegex(ValueError,'Data formula is not imported'):load_book(p)
 def test_reference_link_rejects_unsourced_or_unknown_actor(self):
  row={'entity_id':'DLVA-0001','editor_faction_ids':['example'],'source_ids':['S001'],
       'identity_relation':'community_reference','integration_role':'research','mapping_basis':'reviewed',
       'note':'Not a sovereign owner mapping.','automatic_ownership_assignment':False,'summer_1180_identity_certified':False}
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)/'links.json';p.write_text(json.dumps([row]))
   self.assertEqual(set(reviewed_links(p,fixture(),{'example'},Path(temp))),{'DLVA-0001'})
   row['source_ids']=[];p.write_text(json.dumps([row]))
   with self.assertRaisesRegex(ValueError,'requires known sources'):reviewed_links(p,fixture(),{'example'},Path(temp))
   row['source_ids']=['S001'];row['editor_faction_ids']=['unknown'];p.write_text(json.dumps([row]))
   with self.assertRaisesRegex(ValueError,'Invalid reference-link editor'):reviewed_links(p,fixture(),{'example'},Path(temp))
 def test_reference_link_cannot_silently_certify_fixture(self):
  row={'entity_id':'DLVA-0001','editor_faction_ids':['example'],'source_ids':['S001'],
       'automatic_ownership_assignment':False,'summer_1180_identity_certified':True}
  with tempfile.TemporaryDirectory() as temp:
   p=Path(temp)/'links.json';p.write_text(json.dumps([row]))
   with self.assertRaisesRegex(ValueError,'must not certify'):reviewed_links(p,fixture(),{'example'},Path(temp))
 def test_consolidated_native_manifest_takes_precedence_over_legacy_V8(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp)
   (root/'CURRENT-BUILD.json').write_text(json.dumps({'native_data':{'map.tga':{'sha256':'current','bytes':10}}}))
   (root/'manifest-standalone.json').write_text(json.dumps({'active_data_sha256':{'map.tga':'old'}}))
   self.assertEqual(declared_native_hashes(root),{'map.tga':'current'})

 def test_selected_authoring_profile_takes_precedence_over_legacy_native_data(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp)
   (root/'CURRENT-BUILD.json').write_text(json.dumps({'active_native_authoring_root':'authoring/current-x',
    'active_authoring_data':{'data/text/a.txt':{'sha256':'selected','bytes':1}},'native_data':{'a.txt':{'sha256':'legacy','bytes':1}}}))
   data_dir,declared=protected_native_data(root)
   self.assertEqual(data_dir,root/'authoring/current-x/data')
   self.assertEqual(declared,{'text/a.txt':'selected'})
   self.assertEqual(declared_native_hashes(root),{'text/a.txt':'selected'})
 def test_selected_authoring_profile_root_must_be_safe(self):
  for bad in ['', '../outside', '/abs']:
   with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    (root/'CURRENT-BUILD.json').write_text(json.dumps({'active_native_authoring_root':bad,'active_authoring_data':{}}))
    with self.assertRaisesRegex(ValueError,'missing or unsafe'):protected_native_data(root)
 def test_manifest_without_any_native_declaration_is_refused(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'CURRENT-BUILD.json').write_text('{}')
   with self.assertRaisesRegex(ValueError,'declares neither'):protected_native_data(root)
 def test_repository_manifest_resolves_to_existing_selected_bodies(self):
  repo=Path(__file__).resolve().parents[1]
  data_dir,declared=protected_native_data(repo)
  self.assertEqual(len(declared),412)
  sample=sorted(declared)[:5]
  for name in sample:
   p=data_dir/name
   if p.read_bytes()[:40].startswith(b'version https://git-lfs'):self.skipTest('Git LFS source assets not hydrated')
   self.assertEqual(sha(p),declared[name],name)

if __name__=='__main__':unittest.main()
