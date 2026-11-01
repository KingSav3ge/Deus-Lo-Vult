"""Keep inherited naming distinct from native changes in a later source edition."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from verify_unified_source import UNCHANGED_NATIVE_BASELINE, unchanged_native_baseline


class NativeChangeBaseline(unittest.TestCase):
    def setUp(self):
        snapshot = ROOT/'validation/region-map-amendment-b3/baseline/CURRENT-BUILD.json'
        self.current = json.loads((snapshot if snapshot.exists() else ROOT/'CURRENT-BUILD.json').read_bytes())
        self.previous = json.loads((ROOT/UNCHANGED_NATIVE_BASELINE['path']).read_bytes())

    def test_inherited_English_labels_accept_zero_native_delta(self):
        self.assertTrue(self.current['faction_display_names'])
        self.assertFalse(self.current['native_data_changed_from_previous_edition'])
        self.assertTrue(unchanged_native_baseline(self.current, self.previous, UNCHANGED_NATIVE_BASELINE))

    def test_changed_native_hash_cannot_be_declared_unchanged(self):
        self.current['native_data']['text/expanded.txt']['sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'differs from the qualified'):
            unchanged_native_baseline(self.current, self.previous, UNCHANGED_NATIVE_BASELINE)

    def test_unknown_previous_pin_or_receipt_hash_cannot_authorize_zero_delta(self):
        for key, value in [('commit', '0'*40), ('sha256', '0'*64)]:
            row = dict(UNCHANGED_NATIVE_BASELINE, **{key: value})
            with self.assertRaisesRegex(ValueError, 'Unrecognized'):
                unchanged_native_baseline(self.current, self.previous, row)

    def test_true_or_numeric_change_flag_rejects_the_unchanged_profile(self):
        for flag in (True, 0, None):
            current = copy.deepcopy(self.current)
            current['native_data_changed_from_previous_edition'] = flag
            with self.assertRaisesRegex(ValueError, 'explicit false'):
                unchanged_native_baseline(current, self.previous, UNCHANGED_NATIVE_BASELINE)

    def test_actual_region_successor_cannot_claim_unchanged_native(self):
        current = json.loads((ROOT/'CURRENT-BUILD.json').read_bytes())
        if current.get('region_map_amendment'):
            self.assertIs(current['native_data_changed_from_previous_edition'], True)
            with self.assertRaisesRegex(ValueError, 'explicit false'):
                unchanged_native_baseline(current, self.previous, UNCHANGED_NATIVE_BASELINE)
            current['native_data_changed_from_previous_edition'] = False
            with self.assertRaisesRegex(ValueError, 'differs from the qualified'):
                unchanged_native_baseline(current, self.previous, UNCHANGED_NATIVE_BASELINE)
