"""Regression checks for unsafe research-to-actor and identity conversions."""
import copy,importlib.util,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('life_gate',ROOT/'tools/verify_1180_genealogy_life.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
class LifeGateTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.original=gate.read_bundle(ROOT)
 def setUp(self):self.args=copy.deepcopy(self.original);self.data=self.args[0]
 def person(self,pid):return next(p for p in self.data['LIFE-STATUS.json']['people'] if p['person_id']==pid)
 def reject(self):
  with self.assertRaises(gate.ValidationError):gate.validate(*self.args)
 def test_current_six_cases_five_contexts_no_native_emission(self):
  r=gate.validate(*self.args);self.assertEqual((r['cases'],r['people'],r['parent_edges'],r['deceased_ancestors']),(6,27,26,17));self.assertEqual(r['command_contexts'],['brittany','england','france','hre','ireland']);self.assertEqual(r['native_characters_generated'],0)
 def test_Aenor_hold_is_retained(self):self.assertEqual(gate.validate(*self.args)['unresolved_life_status'],['aenor_chatellerault'])
 def test_reject_dead_actor_activation(self):self.person('william_x_aquitaine')['native_actor_materialization']=True;self.reject()
 def test_reject_living_actor_activation(self):self.person('henry_ii')['native_actor_materialization']=True;self.reject()
 def test_reject_unknown_actor_activation(self):self.person('aenor_chatellerault')['native_actor_materialization']=True;self.reject()
 def test_reject_guessed_native_age(self):self.person('john_henry_son')['native_age']=35;self.reject()
 def test_reject_guessed_research_vitals(self):self.data['FAMILIES.json']['people'][0]['vital_dates']={'birth':1133};self.reject()
 def test_reject_ID_rename_context(self):self.data['FAMILIES.json']['families'][4]['native_actor_refs']=['kingdom_of_ireland'];self.reject()
 def test_reject_display_label_as_command_ID(self):self.data['FAMILIES.json']['families'][0]['native_actor_refs']=['England - Kingdom of England'];self.reject()
 def test_reject_duplicate_historical_John(self):self.data['FAMILIES.json']['people'].append(copy.deepcopy(next(p for p in self.data['FAMILIES.json']['people'] if p['id']=='john_henry_son')));self.reject()
 def test_reject_duplicate_case(self):self.data['FAMILIES.json']['families'].append(copy.deepcopy(self.data['FAMILIES.json']['families'][0]));self.reject()
 def test_reject_qualified_parent(self):self.data['FAMILIES.json']['families'][0]['ancestor_positions']['father']['status']='qualified_access';self.reject()
 def test_reject_missing_parent(self):self.data['FAMILIES.json']['families'][0]['ancestor_positions']['mother']['person_id']=None;self.reject()
 def test_reject_death_without_source(self):self.person('william_x_aquitaine')['source_ids']=[];self.reject()
 def test_reject_unread_death_evidence(self):self.data['LIFE-STATUS.json']['extra_sources'][-1]['access']='not_read';self.reject()
 def test_reject_postopening_death_bound(self):self.data['CLASSIFICATION-ADMISSION.json']['death_not_after_year']=1181;self.reject()
 def test_reject_unknown_defaulted_alive(self):self.person('aenor_chatellerault')['opening_life_status']='LIVING';self.reject()
 def test_reject_retired_start_retiming(self):self.data['FAMILIES.json']['families'][0]['campaign_year']=1185;self.reject()
 def test_reject_role_as_engine_leader(self):self.data['FAMILIES.json']['families'][0]['ruler']['native_leader_selected']=True;self.reject()
 def test_reject_1181_marriage_in_1180(self):self.data['FAMILIES.json']['relationships'].append({'type':'marriage','a':'geoffrey_henry_son','b':'constance_brittany'});self.reject()
 def test_reject_wrong_profile_binding(self):self.args[2]['england']='france';self.reject()
 def test_reject_missing_profile(self):self.args[3].pop('ireland');self.reject()
 def test_reject_parent_self_edge(self):self.data['PARENTAGE-EDGES.json'][0]['parent_id']=self.data['PARENTAGE-EDGES.json'][0]['child_id'];self.reject()
 def test_reject_duplicate_display_binding(self):self.args[1]['items'].append(copy.deepcopy(self.args[1]['items'][0]));self.reject()
 def test_reject_parent_edge_without_citations(self):
  self.data['PARENTAGE-EDGES.json'][0]['source_ids']=[]
  with self.assertRaisesRegex(gate.ValidationError,'parent edge requires nonempty citation IDs'):gate.validate(*self.args)
 def test_reject_unread_edge_only_citation(self):
  # A separate edge-only source reaches the edge guard; ancestry-case sources remain admitted.
  self.data['SOURCES.json']['sources'].append({'id':'REGRESSION_UNREAD_EDGE_ONLY','access':'not_read'})
  self.data['PARENTAGE-EDGES.json'][0]['source_ids']=['REGRESSION_UNREAD_EDGE_ONLY']
  with self.assertRaisesRegex(gate.ValidationError,'unsupported parent edge source access'):gate.validate(*self.args)
if __name__=='__main__':unittest.main()
