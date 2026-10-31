import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sequence as s


class TerrainParentKindTests(unittest.TestCase):
    def test_unknown_wrapper_cannot_hide_an_explicit_source_exclusion(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root/'source'; parent = root/'parent'
            source.mkdir(); parent.mkdir(); (source/'CURRENT-BUILD.json').write_text('{}')
            (parent/'CANDIDATE.json').write_text(json.dumps({'kind': 'FUTURE_TERRAIN_REVIEW',
                'source_quality_exclusions': [{'native_positive_support_nodes': [[6278, 1228]]}]}))
            spec = root/'sources.json'; spec.write_text(json.dumps({
                'baseline_build_sha256': s.c.sha(source/'CURRENT-BUILD.json'),
                'parent_candidate_manifest_sha256': s.c.sha(parent/'CANDIDATE.json')}))
            with patch.object(s.c, 'metadata', return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, 'exclusion-aware'):
                    s.load(source, parent, spec)

    def test_combined_quality_feature_control_also_requires_an_exclusion_aware_successor(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root/'source'; parent = root/'parent'
            source.mkdir(); parent.mkdir(); (source/'CURRENT-BUILD.json').write_text('{}')
            (parent/'CANDIDATE.json').write_text(json.dumps({'kind': 'COMBINED_SOURCE_QUALITY_FEATURE_CANDIDATE'}))
            spec = root/'sources.json'; spec.write_text(json.dumps({
                'baseline_build_sha256': s.c.sha(source/'CURRENT-BUILD.json'),
                'parent_candidate_manifest_sha256': s.c.sha(parent/'CANDIDATE.json')}))
            with patch.object(s.c, 'metadata', return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, 'exclusion-aware'):
                    s.load(source, parent, spec)

    def test_source_quality_control_requires_an_exclusion_aware_successor(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root/'source'; parent = root/'parent'
            source.mkdir(); parent.mkdir(); (source/'CURRENT-BUILD.json').write_text('{}')
            (parent/'CANDIDATE.json').write_text(json.dumps({'kind': 'SOURCE_QUALITY_WITHHOLD_CANDIDATE'}))
            spec = root/'sources.json'; spec.write_text(json.dumps({
                'baseline_build_sha256': s.c.sha(source/'CURRENT-BUILD.json'),
                'parent_candidate_manifest_sha256': s.c.sha(parent/'CANDIDATE.json')}))
            with patch.object(s.c, 'metadata', return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, 'exclusion-aware'):
                    s.load(source, parent, spec)

    def test_cumulative_feature_overlay_cannot_be_stacked_as_a_terrain_parent(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); source = root/'source'; parent = root/'parent'
            source.mkdir(); parent.mkdir(); (source/'CURRENT-BUILD.json').write_text('{}')
            (parent/'CANDIDATE.json').write_text(json.dumps({'kind': 'FEATURE_OVERLAY_SOURCE_CANDIDATE'}))
            spec = root/'sources.json'; spec.write_text(json.dumps({
                'baseline_build_sha256': s.c.sha(source/'CURRENT-BUILD.json'),
                'parent_candidate_manifest_sha256': s.c.sha(parent/'CANDIDATE.json')}))
            with patch.object(s.c, 'metadata', return_value=({}, {})):
                with self.assertRaisesRegex(ValueError, 'not terrain-sequence parents'):
                    s.load(source, parent, spec)


if __name__ == '__main__':
    unittest.main()
