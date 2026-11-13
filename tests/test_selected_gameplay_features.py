"""Real selected-source closure tests and separate in-memory negative cases."""
import copy
import importlib.util
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import verify_selected_gameplay_features as check


class SelectedFeaturesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not all(os.environ.get(k) for k in ('DLVA_GAMEPLAY_PLAN','DLVA_GAMEPLAY_PROVIDER','DLVA_GAMEPLAY_SOURCE')):
            raise unittest.SkipTest('Explicit verified gameplay plan/provider/source fixtures required; source closure not run')
        cls.result,cls.data=check.verify(Path(os.environ['DLVA_GAMEPLAY_PLAN']),[
            Path(os.environ['DLVA_GAMEPLAY_PROVIDER']),Path(os.environ['DLVA_GAMEPLAY_SOURCE'])])

    def changed(self,relative,old,new):
        data=dict(self.data);self.assertIn(old,data[relative]);data[relative]=data[relative].replace(old,new,1);return data

    def test_all_59_selected_native_programs_resolve(self):
        self.assertEqual(self.result['selected_program_count'],59)
        self.assertEqual(self.result['trait_definitions'],672)
        self.assertTrue(self.result['literal_dependencies']['source_reference_closure_verified'])
        self.assertFalse(self.result['runtime_tested'])

    def test_selected_title_programs_and_education_retained(self):
        a=self.result['retained_titles_and_education']
        self.assertEqual(a['ancillary_definitions'],700)
        self.assertEqual(a['title_related_definitions'],370)
        self.assertEqual(a['title_assignment_occurrences'],428)
        self.assertEqual(a['title_localization_keys_verified'],1108)
        self.assertFalse(a['native_assignment_inheritance_and_effects_observed'])

    def test_missing_cleanup_does_not_silently_ship(self):
        data=self.changed(check.PATHS[0],b'Trigger cleanup_the_king6',b'Trigger missing_cleanup')
        with self.assertRaisesRegex(ValueError,'required gameplay dependency missing'):check.audit_payload(data)

    def test_wrong_sabotage_event_rejected(self):
        data=self.changed(check.PATHS[0],b'WhenToTest SabotageMission',b'WhenToTest CharacterTurnEnd')
        with self.assertRaisesRegex(ValueError,'gameplay event changed'):check.audit_payload(data)

    def test_duplicate_trigger_is_not_two_copies_of_a_feature(self):
        data=dict(self.data);data[check.PATHS[0]]+=b'\r\nTrigger agent63\r\nWhenToTest CharacterTurnEnd\r\n'
        with self.assertRaisesRegex(ValueError,'Duplicate Trigger'):check.audit_payload(data)

    def test_missing_sabotage_trait_reference_rejected(self):
        data=self.changed(check.PATHS[0],b'Affects GoodSaboteur 1 Chance 100',b'Affects MissingSaboteur 1 Chance 100')
        with self.assertRaisesRegex(ValueError,'required gameplay dependency missing'):check.audit_payload(data)

    def test_missing_english_localization_rejected(self):
        relative='data/text/english/export_VnVs.txt';data=dict(self.data)
        text,enc=check.source.decode(data[relative]);old='{Successful_Saboteur_desc}'
        self.assertIn(old,text);data[relative]=check.source.encode(text.replace(old,'{Missing_Saboteur_desc}',1),enc)
        with self.assertRaisesRegex(ValueError,'english required gameplay dependency missing'):check.audit_payload(data)

    def test_missing_education_trigger_rejected(self):
        data=self.changed(check.PATHS[0],b'Trigger Graduation_Day',b'Trigger Missing_Graduation_Day')
        with self.assertRaisesRegex(ValueError,'required gameplay dependency missing'):check.audit_payload(data)

    def test_old_context_fragment_cannot_replace_lifecycle_bridge(self):
        data=dict(self.data);data[check.PATHS[3]]=b'script\r\nwait_monitors\r\nend_script\r\n'
        with self.assertRaisesRegex(ValueError,'building-context bridge'):check.audit_payload(data)

    def test_duplicated_player_bridge_rejected(self):
        data=dict(self.data);data[check.PATHS[3]]+=b'\r\nmonitor_event PreFactionTurnStart FactionIsLocal\r\nset_event_counter is_the_ai 0\r\nend_monitor\r\n'
        with self.assertRaisesRegex(ValueError,'building-context bridge'):check.audit_payload(data)

    def test_changed_building_consumer_set_rejected(self):
        data=self.changed(check.PATHS[2],b'event_counter is_the_ai',b'event_counter missing_context')
        with self.assertRaisesRegex(ValueError,'building consumer set changed'):check.audit_payload(data)

    def test_missing_fortification_building_rejected(self):
        data=dict(self.data);data[check.PATHS[2]]=data[check.PATHS[2]].replace(b'large_stone_wall',b'missing_wall')
        with self.assertRaisesRegex(ValueError,'fortification building dependency'):check.audit_payload(data)

    def test_case_sensitive_royal_trait_reference_rejected(self):
        data=self.changed(check.PATHS[0],b'FatherTrait WifeisArmenian',b'FatherTrait WifeIsArmenian')
        with self.assertRaisesRegex(ValueError,'required gameplay dependency missing|royal reference repair'):check.audit_payload(data)

    def test_module_absence_is_scoped_to_mod_source(self):
        self.assertEqual(self.result['selected_mod_squirrel_modules'],[])
        self.assertIn('outer engine',self.result['module_scope'])

    def test_exact_unchanged_providers_required(self):
        with self.assertRaisesRegex(ValueError,'Missing exact unchanged feature provider'):
            check.verify(Path(os.environ['DLVA_GAMEPLAY_PLAN']),[])


if __name__=='__main__':unittest.main()
