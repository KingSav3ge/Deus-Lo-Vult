from fractions import Fraction
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import route_model as model


class GeometryRoutingTests(unittest.TestCase):
    def test_exact_interior_and_endpoint_segment_distances(self):
        line = np.array([[0, 0], [10, 0]], dtype='int64')
        self.assertEqual(model.squared_distance((5, 3), line), Fraction(9))
        self.assertEqual(model.squared_distance((-2, 3), line), Fraction(13))
        self.assertEqual(model.squared_distance((12, 3), line), Fraction(13))

    def test_large_fixedpoint_coordinates_do_not_overflow_int64_products(self):
        origin = 3000000000
        line = np.array([[origin, origin], [origin+20000000, origin+20000000]], dtype='int64')
        self.assertEqual(model.squared_distance((origin, origin+20000000), line), Fraction(200000000000000))

    def test_disjoint_reference_segments_do_not_invent_a_connector(self):
        segments = np.array([[[0, 0], [1, 0]], [[3, 0], [4, 0]]], dtype='int64')
        self.assertEqual(model.squared_distance((2, 0), segments), Fraction(1))

    def test_exact_three_quarter_tile_bound_is_inclusive(self):
        reference = np.array([[0, 3], [8, 3]], dtype='int64')
        _, within, _ = model.distance_field(reference, [0, 0, 2, 1], 4, 1000000, 4, Fraction(3, 4))
        self.assertTrue(within.all())
        reference[:, 1] = 4
        _, outside, _ = model.distance_field(reference, [0, 0, 2, 1], 4, 1000000, 4, Fraction(3, 4))
        self.assertFalse(outside.any())

    def test_integer_tie_break_does_not_depend_on_neighbor_enumeration_order(self):
        allowed = np.ones((5, 5), bool); allowed[:, 2] = False; allowed[1, 2] = True
        cost = np.ones((5, 5), dtype='int64')
        expected = model.shortest_path((0, 2), (4, 2), allowed, cost, [0, 0, 5, 5])
        original = model.neighbors
        with patch.object(model, 'neighbors', side_effect=lambda *args: original(*args)[::-1]):
            repeated = model.shortest_path((0, 2), (4, 2), allowed, cost, [0, 0, 5, 5])
        self.assertEqual(repeated, expected)
        self.assertEqual(len(expected), 7)

    def test_unreachable_route_has_no_constraint_weakening_fallback(self):
        allowed = np.ones((5, 5), bool); allowed[:, 2] = False
        with self.assertRaisesRegex(ValueError, 'unchanged land/marker/feature/reference constraints'):
            model.shortest_path((0, 2), (4, 2), allowed, np.ones((5, 5), dtype='int64'), [0, 0, 5, 5])

    def test_old_blue_on_a_port_is_a_fixed_anchor_and_cannot_be_removed(self):
        features = np.zeros((7, 7, 3), dtype='uint8')
        features[3, 1] = model.WHITE; features[3, 2:5] = model.BLUE; features[3, 5] = (0, 255, 255)
        regions = np.full(features.shape, (90, 110, 80), dtype='uint8'); regions[3, 3] = 255
        path = model.component_path(features, [1, 3])
        cost = np.full((7, 7), 100, dtype='int64'); cost[1] = 1
        after, _ = model.reroute(features, regions, path, [0, 0, 7, 7], cost, np.ones((7, 7), bool))
        np.testing.assert_array_equal(after[3, 3], model.BLUE)
        protected = np.zeros((7, 7), bool); protected[2:5, 2:5] = True
        new = np.any(after != features, axis=2) & np.all(after == model.BLUE, axis=2)
        self.assertFalse((new & protected).any())


if __name__ == '__main__':
    unittest.main()
