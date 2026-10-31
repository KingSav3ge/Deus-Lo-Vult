import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sequence as s


class CoastalGuardHoldTests(unittest.TestCase):
    def test_held_shore_guard_recipe_is_rejected_before_candidate_construction(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); spec = root/'sources.json'
            spec.write_text(json.dumps({'coverage_recipe': {'fixed_land_node_bands': 1}}))
            with patch.object(s.c, 'metadata', return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, 'preserve the two fixed shore-land bands'):
                    s.load(root/'source', root/'parent', spec)

    def test_held_shore_guard_parent_cannot_be_inherited_by_a_standard_window(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root/'source'; parent = root/'parent'
            source.mkdir(); parent.mkdir(); (source/'CURRENT-BUILD.json').write_text('{}')
            (parent/'CANDIDATE.json').write_text(json.dumps({'refinement_chain': [{'coverage_recipe': {'fixed_land_node_bands': 1}}]}))
            spec = root/'sources.json'; spec.write_text(json.dumps({
                'baseline_build_sha256': s.c.sha(source/'CURRENT-BUILD.json'),
                'parent_candidate_manifest_sha256': s.c.sha(parent/'CANDIDATE.json')}))
            with patch.object(s.c, 'metadata', return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, 'Held coastal exception cannot be inherited'):
                    s.load(source, parent, spec)


if __name__ == '__main__':
    unittest.main()
