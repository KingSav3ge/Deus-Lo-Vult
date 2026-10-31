import copy
import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('feature_geometry_measurements', HERE/'candidate.py')
candidate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)


class GeometryMeasurementTests(unittest.TestCase):
    def setUp(self):
        self.report = {'nodes': 29, 'mean_reference_distance_projected_metres': 1960.1060215577668,
                       'maximum_reference_distance_projected_metres': 6021.671978603306}

    def test_geometry_schema_accepts_exact_and_last_bit_scalar_variation(self):
        self.assertTrue(candidate.geometry_measurements_agree(self.report, copy.deepcopy(self.report)))
        other = dict(self.report); other['mean_reference_distance_projected_metres'] += 1e-12
        self.assertTrue(candidate.geometry_measurements_agree(self.report, other))

    def test_material_geometry_mismatch_and_nonfinite_measurements_are_rejected(self):
        for delta in [1e-5, 1.]:
            other = dict(self.report); other['mean_reference_distance_projected_metres'] += delta
            self.assertFalse(candidate.geometry_measurements_agree(self.report, other))
        for value in [float('nan'), float('inf'), True, '1960.1060215577668']:
            other = dict(self.report); other['mean_reference_distance_projected_metres'] = value
            self.assertFalse(candidate.geometry_measurements_agree(self.report, other))

    def test_counts_and_schema_cannot_be_softened_by_scalar_tolerance(self):
        for nodes in [28, 29., True]:
            other = dict(self.report); other['nodes'] = nodes
            self.assertFalse(candidate.geometry_measurements_agree(self.report, other))
        other = dict(self.report); other['path_image_xy'] = [[1, 2]]
        self.assertFalse(candidate.geometry_measurements_agree(self.report, other))


if __name__ == '__main__':
    unittest.main()
