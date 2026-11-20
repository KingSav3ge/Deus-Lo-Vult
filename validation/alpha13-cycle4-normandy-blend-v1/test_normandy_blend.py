"""Synthetic-window tests for the one-word fallback."""

import copy
import json
import struct
import unittest

import normandy_blend as m


def word(value):
    return struct.pack('<f', value).hex()


def window(neighbors=(8, 20, 32, 27, 30, 35, 40, 50)):
    heights = [word(h) for h in neighbors]
    heights.insert(4, m.BEFORE)
    return {
        'schema': m.EPOCH, 'evidence': 'synthetic', 'node_bottom_xy': list(m.NODE),
        'high_window_bottom_left': [4662, 2181], 'tile_halo_bottom_left': [2330, 1089],
        'r_at_node_hex': m.FULL_R,
        'a_heights_hex': [heights[i:i + 3] for i in (0, 3, 6)],
        'regions_rgb': [[[135, 218, 69] for _ in range(3)] for _ in range(4)],
        'features_rgb': [[[0, 0, 0] for _ in range(3)] for _ in range(4)],
    }


class BlendTests(unittest.TestCase):
    def test_clipped_candidate_prevents_each_new_steep_edge(self):
        case = window()
        saved = copy.deepcopy(case)
        result = m.local_blend(case)
        self.assertEqual(result['status'], 'LOCAL_MATH_PASS')
        self.assertEqual(result['candidate'], 28.244140625)
        self.assertEqual((result['largest_step_a'], result['largest_step_candidate']),
                         (62.244141578674316, 21.755859375))
        self.assertTrue(result['remaining_difference_to_unmodified_tga'])
        self.assertEqual(case, saved)
        self.assertEqual(json.dumps(result), json.dumps(m.local_blend(case)))
        vals = [m.decode_word(sample) for row in case['a_heights_hex'] for sample in row]
        av = vals.pop(4)
        self.assertGreater(abs(8 - result['r']), abs(8 - av))
        self.assertTrue(all(abs(h - result['candidate']) <= abs(h - av) for h in vals))

    def test_exact_R_allowed_within_range(self):
        result = m.local_blend(window((25, 30, 32, 27, 38, 36, 44, 50)))
        self.assertEqual(result['status'], 'LOCAL_MATH_PASS')
        self.assertEqual(result['operations'][0]['after_hex'], m.FULL_R)
        self.assertFalse(result['remaining_difference_to_unmodified_tga'])

    def test_exact_one_word_forward_inverse(self):
        result = m.local_blend(window())
        forward, = result['operations']
        inverse, = result['inverse_operations']
        # Only the centre in a serialized nine-word synthetic local grid is replaced.
        original = bytes.fromhex(''.join(sample for row in window()['a_heights_hex'] for sample in row))
        candidate = original[:16] + bytes.fromhex(forward['after_hex']) + original[20:]
        self.assertEqual(candidate[16:20].hex(), inverse['before_hex'])
        self.assertEqual(candidate[:16] + bytes.fromhex(inverse['after_hex']) + candidate[20:], original)
        self.assertEqual(forward['source_offset'], 8 + 4 * (2182 * 6801 + 4663))
        self.assertEqual(forward['source_offset'], inverse['source_offset'])

    def test_mixed_shore_and_authored_marker_halo_keep_A(self):
        for color in (m.SEA, m.WHITE, m.BLACK):
            with self.subTest(color=color):
                case = window()
                case['regions_rgb'][0][2] = list(color)
                result = m.local_blend(case)
                self.assertEqual(result['status'], 'KEEP_A')
                self.assertEqual(result['operations'], [])
                self.assertEqual(result['inverse_operations'], [])

    def test_feature_and_region_boundary_keep_A(self):
        case = window()
        case['regions_rgb'][2][1] = [1, 2, 3]
        self.assertEqual(m.local_blend(case)['status'], 'KEEP_A')
        case = window()
        case['features_rgb'][2][1] = [0, 0, 255]
        self.assertEqual(m.local_blend(case)['status'], 'KEEP_A')

    def test_nonpositive_support_and_no_admissible_convex_blend_keep_A(self):
        for heights in [(0, 40, 40, 40, 40, 40, 40, 40), (50,) * 8]:
            with self.subTest(heights=heights):
                self.assertEqual(m.local_blend(window(heights))['status'], 'KEEP_A')

    def test_wrong_binding_old_words_and_nonfinite_refuse(self):
        mutations = (
            ('node_bottom_xy', [4663, 2183], 'scope'),
            ('high_window_bottom_left', [4662, 2180], 'origin'),
            ('r_at_node_hex', word(20), 'R at the Normandy'),
            ('a_heights_hex', [[word(1)] * 3] * 3, 'A at the Normandy'),
        )
        for key, value, message in mutations:
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, message):
                case = window()
                case[key] = value
                m.local_blend(case)
        case = window()
        case['a_heights_hex'][0][0] = word(float('nan'))
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            m.local_blend(case)

    def test_staged_metadata_required_for_readback(self):
        case = window()
        case['evidence'] = 'staged_a_readback'
        with self.assertRaisesRegex(ValueError, 'pins differ'):
            m.local_blend(case)
        case['input_sha256'] = dict(m.PINS)
        self.assertEqual(m.local_blend(case)['status'], 'LOCAL_MATH_PASS')


if __name__ == '__main__':
    unittest.main()
