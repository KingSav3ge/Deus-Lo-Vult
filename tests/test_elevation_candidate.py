"""Elevation evidence regressions; small synthetic grids, no native game tests."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from audit_elevation_candidate import height_delta, roughness_delta, marker_platform_delta


class HeightDeltaTests(unittest.TestCase):
    def setUp(self):
        self.before = np.full((5, 7, 3), 10, dtype=np.uint8)
        self.before[0, 0] = [0, 0, 100]
        self.after = self.before.copy()
        self.after[2, 3] = 20
        self.bounds = [2, 1, 4, 3]

    def values(self):
        a = self.after
        land = np.all(a == a[..., :1], axis=2) & (a[..., 0] > 0)
        return np.where(land, a[..., 0].astype('float64') * (100 / 255),
                        -100 * (255 - a[..., 2].astype('float64')) / 255).astype('float32')

    def delta(self, values=None):
        return height_delta(self.before, self.after, self.values() if values is None else values,
                            -100, 100, self.bounds)

    def test_local_height_change(self):
        d = self.delta()
        self.assertEqual(d['changed_height_nodes'], 1)
        self.assertEqual(d['changed_node_bbox_inclusive'], [3, 2, 3, 2])
        self.assertEqual(d['HGT_decode_mismatches'], 0)
        self.assertEqual(d['outside_approved_node_bounds'], 0)

    def test_outside_node_change(self):
        self.after[4, 6] = 30
        self.assertEqual(self.delta()['outside_approved_node_bounds'], 1)

    def test_water_edit_and_land_conversion(self):
        self.after[0, 0] = [0, 0, 90]
        self.assertEqual(self.delta()['changed_existing_water_nodes'], 1)
        self.after[0, 0] = 30
        self.assertEqual(self.delta()['land_water_sign_changes'], 1)

    def test_corrupt_or_wrong_orientation_HGT(self):
        self.assertGreater(self.delta(self.values()[::-1])['HGT_decode_mismatches'], 0)
        values = self.values()
        values[1, 1] = np.nan
        self.assertEqual(self.delta(values)['nonfinite_HGT_values'], 1)

    def test_no_change_report(self):
        self.after = self.before.copy()
        d = self.delta()
        self.assertEqual(d['changed_height_nodes'], 0)
        self.assertIsNone(d['changed_node_bbox_inclusive'])

    def test_union_rejects_edits_in_gap_between_windows(self):
        self.bounds = [[0, 0, 1, 4], [5, 0, 6, 4]]
        self.assertEqual(self.delta()['outside_approved_node_bounds'], 1)
        self.bounds.append([3, 2, 3, 2])
        self.assertEqual(self.delta()['outside_approved_node_bounds'], 0)

    def test_roughness_scope_and_palette(self):
        before = np.zeros((5, 7, 3), dtype=np.uint8)
        after = before.copy()
        after[2, 3] = 20
        d = roughness_delta(before, after, [[2, 1, 4, 3]])
        self.assertEqual(d['outside_approved_bounds'], 0)
        self.assertEqual(d['changed_pixels_with_invalid_palette'], 0)
        after[4, 6] = [48, 0, 0]
        d = roughness_delta(before, after, [[2, 1, 4, 3]])
        self.assertEqual(d['outside_approved_bounds'], 1)
        self.assertEqual(d['changed_pixels_with_invalid_palette'], 1)

    def test_marker_platform_boundary_and_last_node(self):
        regions = np.full((2, 3, 3), 10, dtype=np.uint8)
        regions[1, 2] = 0
        before = np.full((5, 7, 3), 10, dtype=np.uint8)
        after = before.copy()
        after[4, 6] = 20
        d = marker_platform_delta(regions, before, after)
        self.assertEqual(d['changed_platform_nodes'], 1)
        self.assertEqual(d['first_changed_node_coordinates'], [[6, 4]])
        with self.assertRaises(ValueError):
            marker_platform_delta(regions, before[:4], after[:4])

    def test_invalid_shape_and_bounds(self):
        with self.assertRaises(ValueError):
            self.delta(np.zeros((3, 4)))
        self.bounds = [0, 0, 7, 5]
        with self.assertRaises(ValueError):
            self.delta()


if __name__ == '__main__':
    unittest.main()
