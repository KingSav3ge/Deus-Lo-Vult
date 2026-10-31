import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('river_feature_candidate', HERE/'candidate.py')
candidate = importlib.util.module_from_spec(spec); spec.loader.exec_module(candidate)


class FeatureCandidateGuardTests(unittest.TestCase):
    def test_existing_output_is_preserved_without_reading_or_mutating_source(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); out = root/'existing'; out.mkdir()
            sentinel = out/'keep'; sentinel.write_text('keep')
            with self.assertRaisesRegex(ValueError, 'new external output'):
                candidate.build(root/'source', root/'parent', root/'spec', out, root/'evidence')
            self.assertEqual(sentinel.read_text(), 'keep')

    def test_first_overlay_rejects_a_different_or_unidentified_terrain_packet(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root/'source'; parent = root/'parent'; source.mkdir(); parent.mkdir()
            (source/'CURRENT-BUILD.json').write_text('{}'); (parent/'CANDIDATE.json').write_text('{}')
            data = json.loads((HERE/'inputs/sources.json').read_text())
            data['baseline_build_sha256'] = candidate.c.sha(source/'CURRENT-BUILD.json')
            specpath = root/'sources.json'; specpath.write_text(json.dumps(data))
            with patch.object(candidate.c, 'metadata', return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, 'requires exact candidate06'):
                    candidate.load(source, parent, specpath)

    def test_reversal_rejects_delta_paths_outside_the_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); base = root/candidate.BASE; base.mkdir(parents=True)
            Image.new('RGB', (2, 2)).save(base/'map_features.tga')
            for name in ('/tmp/unrelated.npz', '../unrelated.npz'):
                with self.assertRaisesRegex(ValueError, 'within repository'):
                    candidate.reverse_features(root, root, {'feature_refinement_chain': [{'delta_path': name}]})


if __name__ == '__main__':
    unittest.main()
