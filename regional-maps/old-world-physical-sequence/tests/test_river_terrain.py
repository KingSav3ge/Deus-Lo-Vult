from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_river_terrain import profile_statistics, tree_profile


class RiverTerrainTests(unittest.TestCase):
    def test_unique_water_terminal_profile_excludes_an_unoriented_branch(self):
        width = height = 5
        path = [6, 7, 8, 13, 18]
        group = set(path+[2]); water = np.zeros((height, width), bool); water[3, 4] = True
        result = tree_profile(group, path[0], water, width, height)
        self.assertEqual(result['path'], path)
        self.assertEqual(result['excluded_branch_nodes'], 1)

    def test_two_water_terminals_do_not_get_an_invented_flow_direction(self):
        group = {6, 7, 8, 13, 18, 2}; water = np.zeros((5, 5), bool)
        water[3, 4] = water[0, 1] = True
        result = tree_profile(group, 6, water, 5, 5)
        self.assertEqual(result['disposition'], 'no_unique_water_terminal')
        self.assertEqual(result['water_terminals'], 2)
        self.assertNotIn('path', result)

    def test_cycle_is_not_misrepresented_as_a_unique_tree_profile(self):
        result = tree_profile({6, 7, 11, 12}, 6, np.zeros((5, 5), bool), 5, 5)
        self.assertEqual(result['disposition'], 'non_tree')
        self.assertNotIn('path', result)

    def test_two_quanta_float32_roundoff_does_not_become_a_material_rise(self):
        values = (np.array([10, 12, 15])*9511.272/255).astype('float32')
        result = profile_statistics(values)
        self.assertEqual(result['rising_steps'], 2)
        self.assertEqual(result['rising_steps_over_two_land_quanta'], 1)


if __name__ == '__main__':
    unittest.main()
