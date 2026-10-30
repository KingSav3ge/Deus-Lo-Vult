"""Regression checks using the actual successor raster and its frozen predecessor."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from audit_physical_refinement import audit, components
from verify_map_refinement import restore_predecessor, tga_bytes


class MapRefinement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads((ROOT / 'validation/map-refinement-v1/changes.json').read_text())
        cls.image = np.asarray(Image.open(ROOT / 'data/world/maps/base/map_features.tga').convert('RGB'))

    def test_undeclared_pixel_is_rejected(self):
        changed = self.image.copy()
        changed[0, 0] = [0, 0, 255]
        with self.assertRaisesRegex(ValueError, 'exact declared successor'):
            restore_predecessor(changed, self.receipt)

    def test_one_pixel_restores_exact_published_predecessor(self):
        before = restore_predecessor(self.image, self.receipt)
        self.assertEqual(np.argwhere(np.any(before != self.image, axis=2)).tolist(), [[1021, 3478]])
        self.assertEqual(hashlib.sha256(tga_bytes(before)).hexdigest(),
                         '03e93298ab00d7f7322f4e25c21a209c88ad765d1cc5cbc68667964a0bcf3005')

    def test_audit_reproduces_source_regression_without_inventing_passage_defects(self):
        before = restore_predecessor(self.image, self.receipt)
        with tempfile.TemporaryDirectory() as folder:
            candidate = Path(folder) / 'predecessor.tga'
            Image.fromarray(before).save(candidate, compression=None)
            result = audit(ROOT, candidate)
        self.assertEqual([name for name, passed in result['checks'].items() if not passed],
                         ['every_river_component_has_white_source'])
        self.assertEqual([c['tiles'] for c in result['unanchored_river_components']], [42])
        self.assertEqual(result['counts']['resolved_natural_shore_edge_flags'], 32)
        self.assertEqual(result['counts']['bad_water_cut_nodes'], 0)

    def test_cardinal_components_do_not_join_across_row_edges_or_diagonals(self):
        mask = np.array([[False, False, True], [True, True, False]])
        self.assertEqual(sorted(len(group) for group in components(mask)), [1, 2])


if __name__ == '__main__':
    unittest.main()
