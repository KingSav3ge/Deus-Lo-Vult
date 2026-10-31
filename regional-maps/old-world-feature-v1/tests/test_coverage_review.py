from fractions import Fraction
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import coverage_review as coverage
import route_model as model


class CoverageReviewTests(unittest.TestCase):
    def test_segment_clipping_is_exact_at_both_frame_edges(self):
        self.assertEqual(coverage.clip_segment((-1, 0), (3, 2), (0, 0, 2, 2)),
                         ((Fraction(0), Fraction(1, 2)), (Fraction(2), Fraction(3, 2))))
        self.assertIsNone(coverage.clip_segment((-2, 0), (-1, 2), (0, 0, 2, 2)))

    def test_separate_reference_segments_have_no_invented_connector_samples(self):
        units = 1000000
        segments = np.array([[[0, 0], [units, 0]], [[3*units, 0], [4*units, 0]]])
        points = coverage.bounded_reference_samples(segments, [0, 0, 5, 1], units, 50000)
        self.assertNotIn((2*units, 0), points)
        self.assertTrue(all(x <= units or x >= 3*units for x, _ in points))

    def test_exact_curve_coverage_detects_a_shortcut_with_better_one_way_distance(self):
        # Both path endpoints are on the reference; their shortcut omits its bend.
        units = 1000000
        reference = np.array([[0, 0], [units, 0], [units, units], [2*units, units], [2*units, 0]])
        points = coverage.bounded_reference_samples(reference, [0, 0, 3, 2], units, 50000)
        old = [(0, 0), (1, 0), (1, 1), (2, 1), (2, 0)]
        shortcut = [(0, 0), (1, 0), (2, 0)]
        result = coverage.compare(points, old, shortcut, units, 1)
        self.assertFalse(result['exact_pointwise_nonworsening'])
        self.assertFalse(result['exact_maximum_nonworsening'])
        self.assertGreater(result['regressed_samples'], 0)

    def test_sampling_policy_cannot_silently_be_coarsened(self):
        with self.assertRaisesRegex(ValueError, 'fixed'):
            coverage.bounded_reference_samples(np.array([[0, 0], [1, 0]]), [0, 0, 1, 1], 1000000, 100000)

    def test_router_retains_a_real_bend_despite_a_shorter_cheaper_shortcut(self):
        path = [(1, 1), (1, 2), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (5, 2), (5, 1)]
        features = np.zeros((5, 7, 3), dtype='uint8')
        for x, y in path:
            features[y, x] = model.BLUE
        features[1, 1] = model.WHITE; features[1, 5] = (0, 255, 255)
        regions = np.full(features.shape, (90, 110, 80), dtype='uint8')
        cost = np.ones((5, 7), dtype='int64'); within = np.ones((5, 7), bool)
        shortcut, _ = model.reroute(features, regions, path, [0, 0, 7, 5], cost, within)
        self.assertFalse(np.array_equal(shortcut, features))
        after, _, receipt = model.reroute_with_coverage(features, regions, path, [0, 0, 7, 5], cost,
            within, np.asarray(path)*1000000, 1000000)
        np.testing.assert_array_equal(after, features)
        self.assertTrue(receipt['exact_pointwise_nonworsening'])
        self.assertTrue(receipt['retained_original_edges'])

    def test_existing_blue_retention_never_allows_new_blue_outside_reference_cap(self):
        path = [(1, 1), (1, 2), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (5, 2), (5, 1)]
        features = np.zeros((5, 7, 3), dtype='uint8')
        for x, y in path:
            features[y, x] = model.BLUE
        features[1, 1] = model.WHITE; features[1, 5] = (0, 255, 255)
        regions = np.full(features.shape, (90, 110, 80), dtype='uint8')
        after, _ = model.reroute(features, regions, path, [0, 0, 7, 5], np.ones((5, 7), dtype='int64'),
                                 np.zeros((5, 7), bool), preserve_original_blue=True)
        np.testing.assert_array_equal(after, features)

    def test_second_reference_prevents_a_primary_only_shortcut(self):
        path = [(1, 1), (1, 2), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3), (5, 2), (5, 1)]
        features = np.zeros((5, 7, 3), dtype='uint8')
        for x, y in path:
            features[y, x] = model.BLUE
        features[1, 1] = model.WHITE; features[1, 5] = (0, 255, 255)
        regions = np.full(features.shape, (90, 110, 80), dtype='uint8')
        primary = np.array([[1, 1], [5, 1]])*1000000
        secondary = np.asarray(path)*1000000
        cost = np.ones((5, 7), dtype='int64'); within = np.ones((5, 7), bool)
        shortcut, _, _ = model.reroute_with_coverage(features, regions, path, [0, 0, 7, 5], cost,
            within, primary, 1000000)
        self.assertFalse(np.array_equal(shortcut, features))
        after, _, receipt = model.reroute_with_coverage(features, regions, path, [0, 0, 7, 5], cost,
            within, primary, 1000000, [secondary])
        np.testing.assert_array_equal(after, features)
        self.assertEqual(receipt['separate_reference_sample_counts'], [81, 161])
        self.assertTrue(receipt['exact_pointwise_nonworsening'])
