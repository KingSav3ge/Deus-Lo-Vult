"""Reject malformed AI authoring controls before generating native XML."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('ai_authoring_builder', ROOT / 'Ascendance_AI/build.py')
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


class AuthoringFieldTests(unittest.TestCase):
    def setUp(self):
        self.profiles = json.loads((ROOT / 'Ascendance_AI/personalities.json').read_text(encoding='utf-8'))

    def rejected(self, field, value, message):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profiles = copy.deepcopy(self.profiles)
            profiles['england'][field] = value
            (root / 'personalities.json').write_text(json.dumps(profiles), encoding='utf-8')
            strat = root / 'scenario.txt'
            raw = b'campaign authoring_probe\nstart_date 1180 summer\nfaction england, balanced smith\nai_label default\n'
            strat.write_bytes(raw)
            with patch.object(BUILDER, 'HERE', root):
                with self.assertRaisesRegex(ValueError, message):
                    BUILDER.build(strat, ROOT / 'Ascendance_AI/source/descr_campaign_ai_db_ex.xml', root / 'output')
            self.assertFalse((root / 'output').exists())
            self.assertEqual(raw, strat.read_bytes())

    def test_all_current_controls_validate(self):
        BUILDER.validate_profile_references(self.profiles)

    def test_authoring_archetypes_are_not_eight_native_templates(self):
        self.assertEqual({'default', 'papal_faction'}, set(BUILDER.STYLE_TEMPLATES.values()))
        self.assertEqual('papal_faction', BUILDER.STYLE_TEMPLATES['papal'])
        self.assertEqual('default', BUILDER.STYLE_TEMPLATES['commercial'])

    def test_misspelled_papal_style_is_rejected(self):
        self.rejected('style', 'papla', 'Unknown authoring style: england / papla')

    def test_native_invasion_enum_is_not_an_authoring_style(self):
        self.rejected('style', 'invade_buildup', 'Unknown authoring style')

    def test_non_string_style_is_rejected(self):
        for value in (None, True, ['papal']):
            with self.subTest(value=value):
                self.rejected('style', value, 'Unknown authoring style')

    def test_nonfinite_ratio_values_never_reach_xml(self):
        for field in BUILDER.RATIO_FIELDS:
            for value in (float('nan'), float('inf'), float('-inf')):
                with self.subTest(field=field, value=value):
                    self.rejected(field, value, field + ' must be a finite number')

    def test_ratio_controls_reject_boolean_string_and_null(self):
        for field in BUILDER.RATIO_FIELDS:
            for value in (True, False, '1.5', None):
                with self.subTest(field=field, value=value):
                    self.rejected(field, value, field + ' must be a finite number')

    def test_integer_controls_reject_boolean_fraction_string_and_null(self):
        for field in BUILDER.INTEGER_FIELDS:
            for value in (True, 1.5, '8', None):
                with self.subTest(field=field, value=value):
                    self.rejected(field, value, field + ' must be an integer')

    def test_missing_control_fails_before_output(self):
        del self.profiles['england']['truce_turns']
        with self.assertRaisesRegex(ValueError, 'truce_turns must be an integer: england'):
            BUILDER.validate_profile_references(self.profiles)

    def test_descriptive_metadata_remains_metadata(self):
        self.profiles['england']['adaptive_behaviour'] = 'Attributed design inference, not an engine field.'
        self.profiles['england']['research_extension'] = {'confidence': 'unassessed'}
        BUILDER.validate_profile_references(self.profiles)


if __name__ == '__main__':
    unittest.main()
