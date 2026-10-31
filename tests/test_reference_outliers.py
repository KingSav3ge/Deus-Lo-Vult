"""An improving average must not conceal changed-node outliers outside interiors."""
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from audit_reference_outliers import outliers


class ReferenceOutlierTests(unittest.TestCase):
    def test_hidden_outlier_and_coordinates(self):
        before = np.full((10, 10), 10.)
        after = np.ones((10, 10));after[0, 0] = 50
        r = outliers(before, after, np.zeros((10, 10)), (100, 200))
        self.assertLess(r['after_mean_absolute_error'], r['before_mean_absolute_error'])
        self.assertEqual(r['nodes_with_larger_absolute_error'], 1)
        self.assertEqual(r['largest_error_increases'][0]['node_xy'], [100, 200])
        self.assertEqual(r['after_maximum_absolute_error'], 50)

    def test_unchanged_reference_disagreement_excluded(self):
        a = np.ones((2, 2));r = outliers(a, a, np.zeros((2, 2)))
        self.assertEqual(r['changed_nodes'], 0)
        self.assertEqual(r['largest_error_increases'], [])

    def test_invalid_shape_or_nonfinite_rejected(self):
        a = np.ones((2, 2))
        for b in [a[:1], np.full((2, 2), np.nan)]:
            with self.assertRaises(ValueError):outliers(a, b, a)


if __name__ == '__main__':unittest.main()
