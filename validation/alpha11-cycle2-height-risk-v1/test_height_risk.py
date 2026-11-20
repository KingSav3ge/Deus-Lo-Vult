"""Synthetic rasters only. No playable files are read by these tests."""

import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

import height_risk as m


def tga(width, height, colors):
    return (b'\0\0\x02' + b'\0' * 9 + struct.pack('<HHBB', width, height, 24, 0)
            + b''.join(bytes(pixel) for pixel in colors))


def hgt(width, height, values):
    return struct.pack('<II', width, height) + struct.pack(f'<{width * height}f', *values)


def fixture():
    land = (69, 218, 135)  # BGR, ordinary authored land
    regions = tga(3, 2, [m.WATER_BGR, m.BLACK, land, land, land, m.WHITE])
    features = tga(3, 2, [m.BLACK, m.BLACK, m.BLACK, m.BLACK, (255, 0, 0), m.BLACK])
    a = [20.0] * 35
    a[1 * 7] = -100
    a[1 * 7 + 2] = -10
    r = a.copy()
    for x, y, level in [(0, 1, -50), (2, 1, 40), (4, 2, 420), (5, 3, -180), (1, 3, 30)]:
        r[y * 7 + x] = level
    return hgt(7, 5, a), hgt(7, 5, r), regions, features


class RiskTests(unittest.TestCase):
    def test_terrain_partitions_and_sign_changes(self):
        report = m.diagnose(*fixture(), 3, 2, 5)
        buckets = report['buckets']
        self.assertEqual(report['changed_nodes'], 5)
        self.assertEqual([buckets[k]['changed_nodes'] for k in m.TERRAIN], [1, 3, 1])
        self.assertEqual([buckets[k]['sign_changed_nodes'] for k in m.TERRAIN], [1, 1, 0])
        coast = buckets['mixed_coast']['shortlist'][0]
        self.assertEqual(coast['incident_tiles_bottom_xy'], [[0, 0], [1, 0]])
        self.assertEqual((coast['raw_bottom_xy'], coast['top_origin_xy']), ([2, 1], [2, 3]))

    def test_marker_support_and_feature_contact(self):
        buckets = m.diagnose(*fixture(), 3, 2, 8)['buckets']
        deep = buckets['port_support']['shortlist'][0]
        self.assertEqual(deep['raw_bottom_xy'], [5, 3])
        edge = next(row for row in buckets['port_support']['shortlist'] if row['raw_bottom_xy'] == [4, 2])
        self.assertTrue(edge['town_support'] and edge['port_support'] and edge['feature_incident'])
        self.assertEqual(buckets['feature_incident']['changed_nodes'], 1)

    def test_gradient_and_global_extrema(self):
        report = m.diagnose(*fixture(), 3, 2, 2)
        rows = report['buckets']['high_gradient']['shortlist']
        self.assertEqual([r['raw_bottom_xy'] for r in rows], [[4, 2], [5, 3]])
        self.assertEqual((rows[0]['edge_step_a'], rows[0]['edge_step_r']), (0, 400))
        self.assertEqual(rows[0]['edge_neighbor_bottom_xy'], [4, 1])
        self.assertEqual(report['largest_rise']['delta'], 400)
        self.assertEqual(report['largest_drop']['delta'], -200)

    def test_deterministic_tie_and_boundary(self):
        r = hgt(3, 3, [30, 20, 20, 20, 20, 20, 20, 20, 30])
        a = hgt(3, 3, [20] * 9)
        land = tga(1, 1, [(69, 218, 135)])
        black = tga(1, 1, [m.BLACK])
        result = m.diagnose(a, r, land, black, 1, 1, 1)
        self.assertEqual(result, m.diagnose(a, r, land, black, 1, 1, 1))
        row, = result['buckets']['wholly_land']['shortlist']
        self.assertEqual((row['raw_bottom_xy'], row['incident_tiles_bottom_xy']), ([0, 0], [[0, 0]]))
        self.assertEqual(result['largest_rise']['raw_bottom_xy'], [0, 0])
        self.assertIsNone(result['largest_drop'])

    def test_no_changes(self):
        a, _, regions, features = fixture()
        report = m.diagnose(a, a, regions, features, 3, 2, 8)
        self.assertEqual(report['changed_nodes'], 0)
        self.assertTrue(all(not v['shortlist'] for v in report['buckets'].values()))
        self.assertIsNone(report['largest_rise'])

    def test_bad_formats_and_nonfinite_refuse(self):
        a, r, regions, features = fixture()
        with self.assertRaisesRegex(ValueError, 'HGT frame'):
            m.diagnose(a[:-4], r, regions, features, 3, 2, 8)
        flipped = regions[:17] + b'\x20' + regions[18:]
        with self.assertRaisesRegex(ValueError, 'bottom-left'):
            m.diagnose(a, r, flipped, features, 3, 2, 8)
        with self.assertRaisesRegex(ValueError, 'nonfinite'):
            m.diagnose(a, r[:-4] + struct.pack('<f', float('nan')), regions, features, 3, 2, 8)

    def test_pins_refuse_synthetic_body_and_do_not_write(self):
        a, *_ = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'map_heights.hgt'
            path.write_bytes(a)
            info = path.stat()
            with self.assertRaisesRegex(ValueError, 'wrong pinned bytes'):
                m.read_pinned(path, m.PINS['a_hgt'])
            self.assertEqual(m.read_pinned(path, hashlib.sha256(a).hexdigest()), a)
            self.assertEqual(path.read_bytes(), a)
            self.assertEqual(path.stat().st_mtime_ns, info.st_mtime_ns)


if __name__ == '__main__':
    unittest.main()
