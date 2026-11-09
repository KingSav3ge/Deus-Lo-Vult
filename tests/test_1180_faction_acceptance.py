"""Acceptance boundaries: unknown political classes and technical coverage never certify beta."""
import copy,importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('fp_acceptance',ROOT/'tools/review_1180_faction_acceptance.py');gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
BASELINE='7f7dc875c4df86cda4ca98503b1c45b46491d011'
class AcceptanceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.original,cls.api=gate.load(ROOT)
 def setUp(self):self.raw=copy.deepcopy(self.original)
 def j(self,path):return json.loads(self.raw[path])
 def replace_json(self,path,value):self.raw[path]=(json.dumps(value)+'\n').encode()
 def report(self,owner=None):return gate.review(self.raw,self.api,BASELINE,owner)
 def reject(self):
  with self.assertRaises((ValueError,KeyError)):self.report()
 def test_current_source_counts(self):
  c=self.report()['counts'];self.assertEqual((c['native_slots'],c['current_playable'],c['unlockable'],c['nonplayable'],c['settlements']),(93,65,0,28,1677))
 def test_regular_gap_is_not_bodyguard_coverage(self):
  c=self.report()['counts'];self.assertEqual((c['ordinary_definition_absence_all_slots'],c['ordinary_definition_absence_selectable']),(62,41))
 def test_unknown_classes_do_not_inherit_playability(self):
  r=self.report();self.assertEqual(r['selection_review']['status'],'blocked_unknown_selectable_classes');self.assertEqual(len(r['selection_review']['unknown_selectable']),65);self.assertTrue(all(x['owner_class'] is None for x in r['rows']))
 def test_current_data_does_not_certify_any_beta_faction(self):
  r=self.report();self.assertFalse(any(x['beta_qualified'] for x in r['rows']));self.assertEqual(r['native_tests'],'UNRUN');self.assertEqual(r['native_or_UI_or_profile_or_library_writes'],[])
 def test_template_matches_campaign_contract_but_stays_blocked(self):
  r=self.report();t=r['classification_template'];again=self.report(t);self.assertFalse(again['selection_review']['can_render_exclusions']);self.assertFalse(again['classification_template_is_authority'])
 def test_caller_classes_do_not_create_beta_qualification(self):
  t=self.report()['classification_template'];t['classes']={k:('major' if k in self.report()['current_playable_factions'] else None) for k in t['classes']};r=self.report(t);self.assertTrue(r['selection_review']['can_render_exclusions']);self.assertFalse(any(x['beta_qualified'] for x in r['rows']))
 def test_minor_policy_is_retained(self):
  t=self.report()['classification_template'];t['classes']={k:'major' for k in t['classes']};t['classes']['england']='minor';r=self.report(t);self.assertIn('england',r['selection_review']['minor_selectable']);self.assertIn('minor_excluded_by_campaign_policy',next(x for x in r['rows'] if x['native_id']=='england')['restrictions'])
 def test_shetland_owner_and_actor_followup_reported(self):
  issue=self.report()['ownership_issues'][0];self.assertEqual((issue['observed_owner'],issue['supported_gameplay_command']),('scotland','norway'));self.assertFalse(issue['owner_matches_supported_command']);self.assertTrue(issue['actor_host_followup']);self.assertIn('scotland',{c['command'] for c in issue['characters_at_marker']})
 def test_scottish_ruler_proposal_does_not_replace_native_actor(self):
  r=next(x for x in self.report()['rows'] if x['native_id']=='scotland');self.assertEqual(r['historical_authority_proposals'][0]['person_id'],'william_i_scotland');self.assertFalse(r['historical_authority_proposals'][0]['native_selected']);self.assertTrue(any('Amlaib' in c['header'] for c in r['native_characters']))
 def test_reject_ancestry_role_promoted_to_native_leader(self):
  d=self.j(gate.FAMILIES);d['families'][0]['ruler']['native_leader_selected']=True;self.replace_json(gate.FAMILIES,d);self.reject()
 def test_stale_EDU_evidence_is_rejected(self):self.raw['runtime-overlay/files/data/export_descr_unit.txt']+=b'\n';self.reject()
 def test_stale_EDB_evidence_is_rejected(self):self.raw['data/export_descr_buildings.txt']+=b'\n';self.reject()
 def test_reject_bodyguard_as_ordinary(self):
  d=self.j(gate.ASSETS);a=d['actors'][0];a['ordinary_regular_land_units'].append(a['bodyguard_units'][0]);a['ordinary_regular_land_count']+=1;self.replace_json(gate.ASSETS,d);self.reject()
 def test_reject_asset_actor_omission(self):
  d=self.j(gate.ASSETS);d['actors'].pop();self.replace_json(gate.ASSETS,d);self.reject()
 def test_reject_AI_mapping_omission(self):
  p='Ascendance_AI/canonical_mapping.json';d=self.j(p);d.pop('england');self.replace_json(p,d);self.reject()
 def test_reject_wrong_AI_profile_binding(self):
  p='Ascendance_AI/canonical_mapping.json';d=self.j(p);d['england']='france';self.replace_json(p,d);self.reject()
 def test_reject_unknown_AI_label(self):self.raw[gate.SCENE]=self.raw[gate.SCENE].replace(b'asc_england',b'asc_england_typo',1);self.reject()
 def test_reject_renamed_Ireland_display_binding(self):
  p='development/faction-readable-display-v1/EDITOR-DISPLAY-BINDINGS.json';d=self.j(p);next(x for x in d['items'] if x['value']=='ireland')['value']='kingdom_of_ireland';self.replace_json(p,d);self.reject()
 def test_reject_duplicate_crosswalk_ID(self):
  d=self.j(gate.CW);d[1]['index']=d[0]['index'];self.replace_json(gate.CW,d);self.reject()
 def test_reject_inactive_owned_region(self):
  d=self.j(gate.CW);next(x for x in d if x['region']=='Shetland_Province')['active']=False;self.replace_json(gate.CW,d);self.reject()
 def test_reject_duplicate_settlement(self):self.raw[gate.SCENE]=self.raw[gate.SCENE].replace(b'region Agder_Province',b'region Shetland_Province',1);self.reject()
 def test_reject_landed_dead_faction(self):self.raw[gate.SCENE]=self.raw[gate.SCENE].replace(b'faction england,',b'faction england,',1).replace(b'asc_england',b'asc_england\ndead_until_resurrected',1);self.reject()
 def test_reject_starting_unit_not_owned_in_evidence(self):self.raw[gate.SCENE]=self.raw[gate.SCENE].replace(b'NE Bodyguard',b'Nonexistent Unit',1);self.reject()
 def test_reject_retired_date(self):self.raw[gate.SCENE]=self.raw[gate.SCENE].replace(b'1180 summer',b'1185 summer',1);self.reject()
 def test_reject_source_restriction_without_citation(self):
  d=self.j(gate.RESTRICTIONS);d['restrictions'][0]['source_ids']=[];self.replace_json(gate.RESTRICTIONS,d);self.reject()
 def test_reject_owner_envelope_partial_coverage(self):
  t=self.report()['classification_template'];t['classes'].pop('ireland')
  with self.assertRaises(ValueError):self.report(t)
 def test_reject_owner_envelope_wrong_baseline(self):
  t=self.report()['classification_template'];t['source_commit']='0'*40
  with self.assertRaises(ValueError):self.report(t)
 def test_report_write_preserves_existing_output(self):
  with tempfile.TemporaryDirectory() as folder:
   p=Path(folder)/'report.json';p.write_bytes(b'preserved')
   with self.assertRaises(FileExistsError):gate.write_new(p,b'changed')
   self.assertEqual(p.read_bytes(),b'preserved')
if __name__=='__main__':unittest.main()
