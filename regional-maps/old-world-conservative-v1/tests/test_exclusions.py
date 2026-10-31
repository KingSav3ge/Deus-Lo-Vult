from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from policy import excluded_nodes_mask, retain_exclusions


class ConservativeExclusionTests(unittest.TestCase):
    def exclusion(self):
        return [{'source_zoom': 7, 'world_pixel_xy': [18134, 11097],
            'native_positive_support_nodes': [[6278, 1228]],
            'replacement': 'retain-exact-qualified-published-baseline-native-height',
            'raw_tile_sha256': 'b43679dafae2861877ec81afb9eb50452863e5f86f23666d465e873711276965'}]

    def test_new_full_coverage_cannot_reintroduce_the_flagged_fine_sample(self):
        previous = np.full((4, 4), .5, dtype='float32'); new = np.ones((4, 4), dtype='float32')
        a, b, mask = retain_exclusions(previous, new, [6276, 1226, 6280, 1230], self.exclusion())
        self.assertEqual(int(mask.sum()), 1); self.assertTrue(mask[2, 2])
        self.assertEqual(a[2, 2], 0); self.assertEqual(b[2, 2], 0)
        self.assertTrue(np.all(a[~mask] == .5)); self.assertTrue(np.all(b[~mask] == 1))
        self.assertTrue(np.all(previous == .5)); self.assertTrue(np.all(new == 1))

    def test_half_open_right_or_bottom_edge_does_not_affect_an_unrelated_window(self):
        self.assertFalse(excluded_nodes_mask([6276, 1226, 6278, 1228], self.exclusion()).any())

    def test_unknown_or_odd_centre_exclusion_is_rejected_instead_of_skipping_roughness_policy(self):
        item = self.exclusion(); item[0]['native_positive_support_nodes'] = [[6279, 1229]]
        with self.assertRaisesRegex(ValueError, 'reviewed one-node'):
            excluded_nodes_mask([6276, 1226, 6280, 1230], item)

    def test_missing_exclusion_cannot_be_silently_dropped(self):
        with self.assertRaisesRegex(ValueError, 'reviewed one-node'):
            excluded_nodes_mask([6276, 1226, 6280, 1230], [])
