"""Regression gates for withheld terrain passes and independent river tracing."""
import copy
import importlib.util
from pathlib import Path
import unittest
import numpy as np

HERE = Path(__file__).resolve().parents[1]
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module
producer = load('j04_producer_for_tests', HERE/'candidate.py')
consumer = load('j04_consumer_for_tests', HERE/'verify_delivery.py')

class ProfileGates(unittest.TestCase):
    def report(self):
        return {'status':'PASS', 'counts':{'components':519,'unique_tree_profiles':158},
                'components':[{'baseline':{'maximum_rising_step_metres':149.19644165039062},
                    'candidate':{'maximum_rising_step_metres':149.19644165039062}} for _ in range(158)]}
    def test_equal_baseline_and_decreases_are_allowed(self):
        report=self.report();report['components'][0]['candidate']['maximum_rising_step_metres']=0
        self.assertTrue(producer.profile_gate(report))
    def test_real_Iberian_regression_is_rejected(self):
        report=self.report();report['components'][76]['candidate']['maximum_rising_step_metres']=447.58935546875
        self.assertFalse(producer.profile_gate(report))
    def test_missing_profile_or_failed_audit_cannot_pass(self):
        report=self.report();report['components'].pop();self.assertFalse(producer.profile_gate(report))
        report=self.report();report['status']='FAIL';self.assertFalse(producer.profile_gate(report))
    def test_independent_tree_trace_measures_regression_without_changing_geometry(self):
        features=np.zeros((5,6,3),dtype='uint8');features[2,1]=255;features[2,2:4]=[0,0,255]
        regions=np.full_like(features,70);regions[2,4]=[41,140,233]
        before=np.zeros((11,13),dtype='<f4');after=before.copy()
        before[5,[3,5,7]]=[100,80,50];after[5,[3,5,7]]=[100,180,50]
        result=consumer.independent_profiles(features,regions,before.view('<u4'),after.view('<u4'))
        self.assertEqual(result['components'],1);self.assertEqual(result['ambiguous_exit_components'],0)
        self.assertEqual(result['profiles'][0]['anchor_image_xy'],[1,2])
        self.assertEqual(result['profiles'][0]['baseline_maximum_positive_step_metres'],0)
        self.assertEqual(result['profiles'][0]['candidate_maximum_positive_step_metres'],80)
    def test_ambiguous_exit_does_not_invent_flow_direction(self):
        features=np.zeros((5,6,3),dtype='uint8');features[2,2]=255
        features[2,1]=features[2,3]=[0,0,255]
        regions=np.full_like(features,70);regions[2,0]=regions[2,4]=[41,140,233]
        heights=np.zeros((11,13),dtype='<u4')
        result=consumer.independent_profiles(features,regions,heights,heights)
        self.assertEqual(result['ambiguous_exit_components'],1);self.assertEqual(result['profiles'],[])

if __name__=='__main__':unittest.main()
