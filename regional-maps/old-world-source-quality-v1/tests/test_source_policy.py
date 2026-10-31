from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from policy import flagged_pixel_evidence
from scan_source_pixel import bilinear_pixel_weight


class SourcePolicyTests(unittest.TestCase):
    def tile(self):
        tile = np.zeros((256, 256, 3), dtype='uint8')
        tile[:] = [128, 231, 0]
        tile[89, 214] = [142, 220, 0]
        return tile

    def test_manual_flag_requires_isolated_raw_source_evidence(self):
        result = flagged_pixel_evidence(self.tile(), [214, 89], [142, 220, 0], 3000, 100)
        self.assertEqual(result['raw_pixel_height_metres'], 3804)
        self.assertEqual(result['eight_neighbour_maximum_metres'], 231)

    def test_a_real_high_terrain_neighbour_prevents_automatic_replacement(self):
        tile = self.tile(); tile[88, 214] = [142, 200, 0]
        with self.assertRaisesRegex(ValueError, 'do not smooth'):
            flagged_pixel_evidence(tile, [214, 89], [142, 220, 0], 3000, 100)

    def test_a_different_raw_pixel_is_not_silently_treated_as_the_old_flag(self):
        tile = self.tile(); tile[89, 214] = [142, 219, 0]
        with self.assertRaisesRegex(ValueError, 'identity'):
            flagged_pixel_evidence(tile, [214, 89], [142, 220, 0], 3000, 100)

    def test_bilinear_positive_support_stays_within_the_exact_two_pixel_square(self):
        n = 256*2**7; pixel = (18134, 11097)
        world = np.array([[18134, 11097], [18134.5, 11097.5], [18136, 11097]], dtype='float64')
        longitude = (world[:, 0]+.5)/n*360-180
        latitude = np.degrees(np.arctan(np.sinh(np.pi*(1-2*(world[:, 1]+.5)/n))))
        values = bilinear_pixel_weight(longitude, latitude, 7, pixel)
        self.assertAlmostEqual(values[0], 1, places=10)
        self.assertAlmostEqual(values[1], .25, places=10)
        self.assertEqual(values[2], 0)

    def test_nonfinite_inverse_projection_does_not_create_source_support(self):
        values = bilinear_pixel_weight(np.array([np.inf, np.nan]), np.array([np.inf, np.nan]), 7, (18134, 11097))
        np.testing.assert_array_equal(values, [0, 0])
