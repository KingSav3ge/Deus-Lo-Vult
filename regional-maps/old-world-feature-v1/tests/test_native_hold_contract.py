import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('feature_native_hold_contract', HERE/'candidate.py')
candidate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)


class NativeHoldContractTests(unittest.TestCase):
    def test_exact_Chur_and_river_hold_is_retained_without_native_claim(self):
        self.assertTrue(candidate.native_hold_retained({
            'native_access_hold': candidate.NATIVE_REVIEW_HOLD, 'native_runtime_tested': False}))

    def test_placeholder_missing_hold_or_runtime_flag_cannot_close_the_gate(self):
        for value in ['', 'review later', candidate.NATIVE_REVIEW_HOLD.replace('Chur', 'Settlement')]:
            self.assertFalse(candidate.native_hold_retained({'native_access_hold': value, 'native_runtime_tested': False}))
        for value in [True, 0, None]:
            self.assertFalse(candidate.native_hold_retained({'native_access_hold': candidate.NATIVE_REVIEW_HOLD, 'native_runtime_tested': value}))


if __name__ == '__main__':
    unittest.main()
