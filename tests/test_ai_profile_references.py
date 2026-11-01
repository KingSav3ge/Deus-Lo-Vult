"""Prevent silent actor/profile substitution while retaining existing AI behavior."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('ai_reference_builder', ROOT / 'Ascendance_AI/build.py')
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


class ProfileReferenceTests(unittest.TestCase):
    def setUp(self):
        self.profiles = json.loads((ROOT / 'Ascendance_AI/personalities.json').read_text(encoding='utf-8'))

    def test_current_profiles_and_families_resolve(self):
        aliases = BUILDER.validate_profile_references(self.profiles)
        self.assertEqual('england', aliases['england'])
        self.assertEqual('timurids', aliases['timurids'])
        self.assertEqual('dlva_timurid_empire', aliases['dlva_timurid_empire'])

    def test_duplicate_alias_cannot_silently_replace_england_with_france(self):
        self.profiles['france']['aliases'].append('england')
        with self.assertRaisesRegex(ValueError, 'Ambiguous personality alias: england'):
            BUILDER.validate_profile_references(self.profiles)

    def test_duplicate_phase_does_not_select_by_lexical_key(self):
        self.profiles['england_competing'] = copy.deepcopy(self.profiles['england_1450'])
        self.profiles['england_competing']['aliases'] = ['england_competing']
        with self.assertRaisesRegex(ValueError, 'Ambiguous family/year profiles'):
            BUILDER.validate_profile_references(self.profiles)

    def test_missing_family_is_rejected(self):
        self.profiles['england']['family'] = 'missing_realm'
        with self.assertRaisesRegex(ValueError, 'Unknown personality family'):
            BUILDER.validate_profile_references(self.profiles)

    def test_dangling_partner_is_not_silently_ignored(self):
        self.profiles['england']['partners'].append('missing_realm')
        with self.assertRaisesRegex(ValueError, 'Unknown partners family'):
            BUILDER.validate_profile_references(self.profiles)

    def test_era_variant_is_not_a_family_relation(self):
        self.profiles['england']['rivals'].append('france_1450')
        with self.assertRaisesRegex(ValueError, 'must name a family, not an era variant'):
            BUILDER.validate_profile_references(self.profiles)

    def test_ambiguous_profile_input_writes_no_staged_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.profiles['france']['aliases'].append('england')
            (root / 'personalities.json').write_text(json.dumps(self.profiles), encoding='utf-8')
            strat = root / 'scenario.txt'
            raw = b'campaign reference_probe\nstart_date 1180 summer\nfaction england, balanced smith\nai_label default\n'
            strat.write_bytes(raw)
            with patch.object(BUILDER, 'HERE', root):
                with self.assertRaisesRegex(ValueError, 'Ambiguous personality alias'):
                    BUILDER.build(strat, ROOT / 'Ascendance_AI/source/descr_campaign_ai_db_ex.xml', root / 'output')
            self.assertFalse((root / 'output').exists())
            self.assertEqual(raw, strat.read_bytes())

    def test_duplicate_json_keys_do_not_drop_profile_or_override(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'mapping.json'
            path.write_text('{"england":"england","england":"france"}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Duplicate JSON key: england'):
                BUILDER.read_json_object(path, 'Mapping')

    def test_mapping_array_is_not_a_mapping_object(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'mapping.json'
            path.write_text('[]', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Mapping must be a JSON object'):
                BUILDER.read_json_object(path, 'Mapping')

    def test_year_boundaries_and_pre_variant_fallback_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for year, expected in [(1066, 'england'), (1449, 'england'),
                                   (1450, 'england_1450'), (1549, 'england_1450'),
                                   (1550, 'england_1550'), (1780, 'england_1550')]:
                with self.subTest(year=year):
                    strat = root / ('scenario_' + str(year) + '.txt')
                    strat.write_text('campaign reference_probe\nstart_date ' + str(year) + ' summer\n'
                                     'faction england, balanced smith\nai_label default\n'
                                     'faction slave, balanced smith\nai_label slave_faction\n', encoding='ascii')
                    report = BUILDER.build(strat, ROOT / 'Ascendance_AI/source/descr_campaign_ai_db_ex.xml', root / str(year))
                    self.assertEqual('asc_' + expected, report['assignments']['england'])

    def test_unknown_actor_keeps_only_a_resolving_native_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            strat = root / 'scenario.txt'
            strat.write_text('campaign reference_probe\nstart_date 1185 summer\n'
                             'faction new_commune, balanced smith\nai_label default\n', encoding='ascii')
            report = BUILDER.build(strat, ROOT / 'Ascendance_AI/source/descr_campaign_ai_db_ex.xml', root / 'known_fallback')
            self.assertEqual('unchanged', report['assignments']['new_commune'])
            self.assertEqual(['new_commune'], report['unmapped'])
            strat.write_text(strat.read_text().replace('ai_label default', 'ai_label missing_native_label'), encoding='ascii')
            with self.assertRaisesRegex(ValueError, 'undefined label'):
                BUILDER.build(strat, ROOT / 'Ascendance_AI/source/descr_campaign_ai_db_ex.xml', root / 'bad_fallback')
            self.assertFalse((root / 'bad_fallback').exists())


if __name__ == '__main__':
    unittest.main()
