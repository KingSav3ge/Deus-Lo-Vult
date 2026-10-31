"""Boundary diagnostics use synthetic grids; no natural-seam acceptance threshold."""
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from audit_height_seams import seam_metrics


class HeightSeamTests(unittest.TestCase):
    def test_isolated_step_counts_four_cardinal_edges(self):
        a = np.ones((3, 3));b = a.copy();b[1, 1] = 3
        r = seam_metrics(a, b)
        self.assertEqual(r['land_change_boundary_edges'], 4)
        self.assertEqual(r['before_absolute_step']['maximum'], 0)
        self.assertEqual(r['after_absolute_step']['maximum'], 2)

    def test_adjacent_changed_nodes_do_not_count_internal_edge(self):
        a = np.ones((4, 4));b = a.copy();b[1, 1:3] = [2, 5]
        self.assertEqual(seam_metrics(a, b)['land_change_boundary_edges'], 6)

    def test_water_edges_excluded_and_unchanged_grid_empty(self):
        a = np.ones((3, 3));a[0, 1] = -1;b = a.copy();b[1, 1] = 2
        self.assertEqual(seam_metrics(a, b)['land_change_boundary_edges'], 3)
        r = seam_metrics(a, a)
        self.assertEqual(r['land_change_boundary_edges'], 0)
        self.assertIsNone(r['after_absolute_step'])

    def test_invalid_geography_shape_and_nonfinite_rejected(self):
        a = np.ones((3, 3));b = a.copy();b[1, 1] = -1
        for candidate in [b, a[:2], np.full((3, 3), np.nan)]:
            with self.assertRaises(ValueError):
                seam_metrics(a, candidate)


if __name__ == '__main__':
    unittest.main()
