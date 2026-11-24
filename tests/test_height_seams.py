"""Boundary diagnostics use synthetic grids; no natural-seam acceptance threshold."""
import json
from pathlib import Path
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import numpy as np

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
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


class HeightSeamCLITests(unittest.TestCase):
    def setUp(self):
        working = TemporaryDirectory()
        self.addCleanup(working.cleanup)
        self.before = Path(working.name) / 'before.hgt'
        self.after = Path(working.name) / 'after.hgt'
        self.command = [sys.executable, '-B', str(TOOLS / 'audit_height_seams.py'),
                        '--before', str(self.before), '--after', str(self.after)]
        # Stored row zero is southwest. Only its middle word changes.
        original = (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120)
        self.before.write_bytes(pack('<II12f', 3, 4, *original))
        self.after.write_bytes(pack('<II12f', 3, 4, 10, 26, *original[2:]))

    def test_cli_reports_same_edges_in_both_coordinate_frames(self):
        default = json.loads(subprocess.check_output(self.command))
        both = json.loads(subprocess.check_output([*self.command, '--include-raw-sw-endpoints']))
        frames = default['endpoint_coordinate_frames']
        self.assertEqual(frames, {
            'grid_size_nodes_xy': [3, 4],
            'index_base': 0,
            'legacy_node_xy': {
                'fields': ['start_node_xy', 'end_node_xy'],
                'origin': 'northwest', 'axes_xy': ['east', 'south'],
            },
        })
        self.assertEqual(both['endpoint_coordinate_frames'].pop('raw_sw_node_xy'), {
            'fields': ['start_node_raw_sw_xy', 'end_node_raw_sw_xy'],
            'origin': 'southwest', 'axes_xy': ['east', 'north'],
        })
        edges = default['largest_step_increases']
        self.assertEqual([(e['start_node_xy'], e['end_node_xy'],
                           e['increase_in_absolute_step']) for e in edges], [
            ([0, 3], [1, 3], 6), ([1, 3], [2, 3], -6), ([1, 2], [1, 3], -6),
        ])
        self.assertEqual([(e.pop('start_node_raw_sw_xy'), e.pop('end_node_raw_sw_xy'))
                          for e in both['largest_step_increases']], [
            ([0, 0], [1, 0]), ([1, 0], [2, 0]), ([1, 1], [1, 0]),
        ])
        self.assertEqual(both, default)

    def test_cli_rejects_truncated_or_invalid_hgt_inputs(self):
        for content, error in [
            (b'\x03\x00', b'unpack requires a buffer of 8 bytes'),
            (pack('<IIf', 3, 4, 10), b'Invalid HGT dimensions/length'),
            (pack('<II12f', 4, 3, *range(1, 13)), b'same two-dimensional shape'),
        ]:
            with self.subTest(error=error):
                self.after.write_bytes(content)
                run = subprocess.run([*self.command, '--include-raw-sw-endpoints'],
                                     capture_output=True, check=False)
                self.assertNotEqual(run.returncode, 0)
                self.assertEqual(run.stdout, b'')
                self.assertIn(error, run.stderr)


if __name__ == '__main__':
    unittest.main()
