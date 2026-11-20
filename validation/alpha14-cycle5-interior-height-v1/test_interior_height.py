import copy
from fractions import Fraction
import json
from pathlib import Path
import struct
import unittest

from interior_height import EPOCH, PINS, evaluate, inward_float32


def word(value):
    return struct.pack('<f', value).hex()


def synthetic(a=16, r=37.29910659790039, neighbors=(22, 30, 33, 40, 49, 51, 58, 69)):
    heights = [word(value) for value in neighbors[:4] + (a,) + neighbors[4:]]
    a_grid = [heights[i:i + 3] for i in (0, 3, 6)]
    r_grid = copy.deepcopy(a_grid)
    r_grid[1][1] = word(r)
    return {
        'schema': EPOCH,
        'evidence': 'synthetic',
        'node_bottom_xy': [3001, 1801],
        'high_window_bottom_left': [3000, 1800],
        'tile_halo_bottom_left': [1498, 898],
        'ordinary_region_verified': True,
        'a_heights_hex': a_grid,
        'r_heights_hex': r_grid,
        'regions_rgb': [[[102, 48, 116] for _ in range(5)] for _ in range(5)],
        'features_rgb': [[[0, 0, 0] for _ in range(5)] for _ in range(5)],
    }


class InteriorHeightTests(unittest.TestCase):
    def test_measured_readback_and_exact_inverse(self):
        data = json.loads(Path(__file__).with_name('interior-witness.json').read_text(encoding='utf-8'))
        original = copy.deepcopy(data)
        result = evaluate(data)
        expected = {'offset': 59079896, 'before_hex': '008c0244', 'after_hex': 'b671f243'}
        inverse = {'offset': 59079896, 'before_hex': 'b671f243', 'after_hex': '008c0244'}
        self.assertEqual(data['input_sha256'], PINS)
        self.assertEqual(result['status'], 'PROPOSE_ONE_WORD')
        self.assertEqual(result['node_top_xy'], [5001, 909])
        self.assertEqual(result['tile_halo_bottom_xy_inclusive'], [2498, 1083, 2502, 1087])
        self.assertEqual(result['edge_steps_a'], [37.29913330078125] * 8)
        self.assertEqual(result['edge_steps_proposed'], [0.0] * 8)
        self.assertEqual(result['r_neighbors_equal_a'], 8)
        self.assertEqual(result['operations'], [expected])
        self.assertEqual(result['inverse_operations'], [inverse])
        self.assertFalse(result['native_qualified'])
        self.assertEqual(data, original)
        self.assertEqual(evaluate(data), result)

        before = b''.join(bytes.fromhex(value) for row in data['a_heights_hex'] for value in row)
        self.assertEqual(before[16:20].hex(), expected['before_hex'])
        after = before[:16] + bytes.fromhex(expected['after_hex']) + before[20:]
        self.assertEqual(after[16:20].hex(), inverse['before_hex'])
        self.assertEqual(after[:16] + bytes.fromhex(inverse['after_hex']) + after[20:], before)

    def test_nontrivial_upslope_blend_clips_to_all_edges(self):
        result = evaluate(synthetic())
        self.assertEqual(result['proposed_hex'], word(28))
        self.assertEqual(max(result['edge_steps_a']), 53)
        self.assertEqual(max(result['edge_steps_proposed']), 41)
        self.assertTrue(all(after <= before for before, after in
                            zip(result['edge_steps_a'], result['edge_steps_proposed'])))

    def test_downslope_blend_clips_symmetrically(self):
        result = evaluate(synthetic(80, neighbors=(60, 55, 50, 45, 40, 38, 42, 49)))
        self.assertEqual(result['proposed_hex'], word(40))

    def test_diagonal_with_opposite_step_forces_keep_a(self):
        result = evaluate(synthetic(neighbors=(15, 30, 33, 40, 49, 51, 58, 69)))
        self.assertEqual(result['status'], 'KEEP_A')
        self.assertFalse(result['operations'] or result['inverse_operations'])

    def test_water_markers_and_second_region_at_halo_edge(self):
        for color in ([41, 140, 233], [0, 0, 0], [255, 255, 255], [102, 48, 117]):
            with self.subTest(color=color):
                data = synthetic()
                data['regions_rgb'][0][0] = color
                self.assertEqual(evaluate(data)['status'], 'KEEP_A')

    def test_feature_or_missing_region_class_forces_keep_a(self):
        data = synthetic()
        data['features_rgb'][4][4] = [0, 0, 255]
        self.assertEqual(evaluate(data)['status'], 'KEEP_A')
        data = synthetic()
        del data['ordinary_region_verified']
        self.assertEqual(evaluate(data)['status'], 'KEEP_A')

    def test_nonpositive_a_or_target_forces_keep_a(self):
        for a, r in ((-16, 37), (16, -37), (16, 0)):
            with self.subTest(a=a, r=r):
                self.assertEqual(evaluate(synthetic(a, r))['status'], 'KEEP_A')
        data = synthetic()
        data['a_heights_hex'][0][0] = word(0)
        self.assertEqual(evaluate(data)['status'], 'KEEP_A')

    def test_normandy_is_explicitly_excluded(self):
        data = synthetic()
        data['node_bottom_xy'] = [4663, 2182]
        data['high_window_bottom_left'] = [4662, 2181]
        data['tile_halo_bottom_left'] = [2329, 1089]
        for key in ('regions_rgb', 'features_rgb'):
            data[key].pop()
        result = evaluate(data)
        self.assertEqual(result['status'], 'KEEP_A')
        self.assertIn('Normandy', result['reason'])

    def test_same_target_forces_keep_a(self):
        self.assertEqual(evaluate(synthetic(r=16))['status'], 'KEEP_A')

    def test_nonfinite_wrong_origin_or_incomplete_grid_rejected(self):
        for case, value in (
            ('a_heights_hex', [[word(1)] * 3, [word(1), '0000807f', word(1)], [word(1)] * 3]),
            ('tile_halo_bottom_left', [1499, 899]),
            ('node_bottom_xy', [1, 1]),
            ('regions_rgb', []),
        ):
            with self.subTest(case=case):
                data = synthetic()
                data[case] = value
                with self.assertRaises(ValueError):
                    evaluate(data)

    def test_wrong_pin_rejected(self):
        data = synthetic()
        data['evidence'] = 'staged_a_readback'
        data['input_sha256'] = {**PINS, 'a_hgt': '0' * 64}
        with self.assertRaisesRegex(ValueError, 'input pins differ'):
            evaluate(data)

    def test_rounding_never_steps_over_nonrepresentable_bound(self):
        self.assertEqual(inward_float32(1 - Fraction(1, 2**27), upper=True), 'ffff7f3f')
        self.assertEqual(inward_float32(1 + Fraction(1, 2**26), upper=False), '0100803f')


if __name__ == '__main__':
    unittest.main()
