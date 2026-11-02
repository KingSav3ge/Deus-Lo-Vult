import unittest
import numpy as np
from tools.map_joint_profiles import apply_joint_profiles


class JointProfiles(unittest.TestCase):
    def setUp(self):
        self.land = np.ones((7, 9), dtype=bool)
        self.land[4, 6] = False
        self.field = np.full((7, 9), 37.29910659790039, dtype='f4')
        self.field[4, 6] = -12.244141578674316
        self.cities = [dict(id=285, target_tile_image_xy=[1, 1],
                            retained_or_reviewed_level_metres=74.59821319580078)]
        self.profile = dict(id=285, city_tile_image_xy=[1, 1], port_tile_image_xy=[2, 1],
                            level_metres=74.59821319580078, expected_land_nodes=14,
                            expected_shared_nodes=3, review_reason='Reviewed source city centre')

    def run_profile(self, **changes):
        return apply_joint_profiles(self.field, self.land, self.cities, [self.profile | changes])

    def test_joint_fourteen_nodes_and_exact_water(self):
        out, report = self.run_profile()
        self.assertEqual(int(np.count_nonzero(out != self.field)), 14)
        self.assertEqual(report[0]['shared_nodes'], 3)
        self.assertTrue(np.array_equal(out[~self.land], self.field[~self.land]))
        self.assertEqual(out[4, 6].tobytes(), self.field[4, 6].tobytes())

    def test_foreign_platform_conflict_rejected(self):
        self.cities.append(dict(id=348, target_tile_image_xy=[3, 1],
                                retained_or_reviewed_level_metres=37.29910659790039))
        with self.assertRaisesRegex(ValueError, 'conflicts'):
            self.run_profile()

    def test_wrong_land_count_rejected(self):
        with self.assertRaisesRegex(ValueError, 'count'):
            self.run_profile(expected_land_nodes=15)

    def test_unreviewed_level_rejected(self):
        with self.assertRaisesRegex(ValueError, 'level/city'):
            self.run_profile(level_metres=37.29910659790039)

    def test_duplicate_profile_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            apply_joint_profiles(self.field, self.land, self.cities, [self.profile, self.profile])

    def test_water_centre_rejected(self):
        self.land[3, 5] = False
        self.field[3, 5] = -12.244141578674316
        with self.assertRaisesRegex(ValueError, 'centre is water'):
            self.run_profile()

    def test_zero_water_height_rejected(self):
        self.field[4, 6] = 0
        with self.assertRaisesRegex(ValueError, 'sign/finite'):
            self.run_profile()

    def test_nonfinite_height_rejected(self):
        self.field[0, 0] = float('nan')
        with self.assertRaisesRegex(ValueError, 'sign/finite'):
            self.run_profile()

    def test_disjoint_profiles_rejected(self):
        with self.assertRaisesRegex(ValueError, 'do not share'):
            self.run_profile(port_tile_image_xy=[3, 1])


if __name__ == '__main__':
    unittest.main()
