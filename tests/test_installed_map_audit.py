"""Reported-inventory fixtures only; no installed Windows control is tested."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from audit_installed_map import compare, inventory_digest, PREFIX


class InstalledMapAuditTests(unittest.TestCase):
    def setUp(self):
        def read(name):
            return json.loads((ROOT / name).read_text())
        self.build = read('CURRENT-BUILD.json')
        self.runtime = read('validation/runtime-map-compatibility/changes.json')
        self.refinement = read('validation/map-refinement-v1/changes.json')
        self.inventory = {'data/' + name: copy.deepcopy(row)
                          for name, row in self.build['native_data'].items()
                          if name.startswith('world/maps/base/')}

    def audit(self):
        capture = {'schema_version': 1, 'installed': {'inventory': self.inventory,
                   'inventory_sha256': inventory_digest(self.inventory)}}
        return compare(capture, self.build, self.runtime, self.refinement)

    def test_current_and_missing_terrain(self):
        result = self.audit()
        self.assertEqual(result['status'], 'MATCH')
        self.assertEqual(result['reported_raster_pair'], 'current_successor')
        del self.inventory[PREFIX + 'map_heights.hgt']
        self.assertEqual(self.audit()['status'], 'DIFFERENCES')

    def test_old_feature_is_predecessor_not_current(self):
        # A runtime predecessor is the exact old raster PAIR, not today's
        # changed region raster combined with its predecessor's feature file.
        self.inventory[PREFIX + 'map_regions.tga']['sha256'] = self.runtime['maps']['map_regions.tga']['current_sha256']
        self.inventory[PREFIX + 'map_features.tga']['sha256'] = self.refinement['maps']['map_features.tga']['predecessor_sha256']
        result = self.audit()
        self.assertEqual(result['reported_raster_pair'], 'runtime_predecessor')
        self.assertEqual(result['status'], 'DIFFERENCES')

    def test_new_regions_with_old_features_are_not_a_qualified_predecessor(self):
        self.assertNotEqual(self.build['native_data']['world/maps/base/map_regions.tga']['sha256'],
                            self.runtime['maps']['map_regions.tga']['current_sha256'])
        self.inventory[PREFIX + 'map_features.tga']['sha256'] = self.refinement['maps']['map_features.tga']['predecessor_sha256']
        result = self.audit()
        self.assertEqual(result['reported_raster_pair'], 'missing_mixed_or_unknown')
        self.assertEqual(result['status'], 'DIFFERENCES')

    def test_sealed_and_mixed_pair(self):
        for name, row in self.runtime['maps'].items():
            self.inventory[PREFIX + name]['sha256'] = row['baseline_sha256']
        self.assertEqual(self.audit()['reported_raster_pair'], 'sealed_v3')
        self.inventory[PREFIX + 'map_features.tga']['sha256'] = self.refinement['maps']['map_features.tga']['current_sha256']
        self.assertEqual(self.audit()['reported_raster_pair'], 'missing_mixed_or_unknown')

    def test_inconsistent_capture_rejected(self):
        capture = {'schema_version': 1, 'installed': {'inventory': self.inventory,
                   'inventory_sha256': '0' * 64}}
        with self.assertRaisesRegex(ValueError, 'digest differs'):
            compare(capture, self.build, self.runtime, self.refinement)


if __name__ == '__main__':
    unittest.main()
