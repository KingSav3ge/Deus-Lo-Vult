import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'tools'))
import build_base_mod_systems as base

_INPUTS_ENV = os.environ.get('DLVA_BASE_SYSTEM_INPUTS')
_INPUTS_PATH = Path(_INPUTS_ENV) if _INPUTS_ENV else None
INPUTS = json.loads(_INPUTS_PATH.read_text()) if _INPUTS_PATH is not None and _INPUTS_PATH.is_file() else None
_CORE_ENV = os.environ.get('DLVA_BASE_CORE_BUILDER')
_REQUESTED_CORE = Path(_CORE_ENV) if _CORE_ENV else None
CORE_PATH = _REQUESTED_CORE if _REQUESTED_CORE is not None and _REQUESTED_CORE.is_file() else HERE / 'tools/build_mod_feature_policy.py'
CONFIG = {'schema': 'dlva-mod-features/1', 'optional_features': {}}
CORE = base.load_core(CORE_PATH)
ROOT = Path(INPUTS['source_root']) if isinstance(INPUTS, dict) and isinstance(INPUTS.get('source_root'), str) else HERE / '.missing-base-source'


def _input_files_available(inputs):
    if type(inputs) is not dict or any(type(inputs.get(key)) is not str or not inputs[key]
                                       for key in CORE.INPUT_PATHS):
        return False
    paths = {key: Path(inputs[key]) for key in CORE.INPUT_PATHS}
    files = [paths['prior_builder'], paths['ku_builder'], paths['roc_builder'],
        paths['source_root'] / 'data/export_descr_character_traits.txt',
        paths['source_root'] / 'data/export_descr_buildings.txt',
        paths['source_root'] / 'data/text/export_VnVs.txt',
        paths['bundle_root'] / 'campaign-donors.json', paths['bundle_root'] / 'character-dependencies.json',
        paths['ku_root'] / 'data/export_descr_character_traits.txt',
        paths['roc_root'] / 'data/export_descr_character_traits.txt',
        paths['source_root'] / 'data/export_descr_ancillaries.txt',
        paths['source_root'] / 'data/text/export_ancillaries.txt',
    ]
    files += [paths['component_tools'] / (name + '.py') for name in (
        'absorb_campaign_features', 'audit_native_trait_closure', 'restore_dlv_native_features',
        'stage_other_mod_features', 'dlva_treasury_inflation')]
    return all(path.is_file() for path in files)


_FIXTURES_AVAILABLE = bool(_INPUTS_ENV and _CORE_ENV and _REQUESTED_CORE is not None
    and _REQUESTED_CORE.is_file() and _input_files_available(INPUTS))
_FIXTURE_SKIP = 'Explicit DLVA_BASE_SYSTEM_INPUTS and DLVA_BASE_CORE_BUILDER with all named source/component fixture files are required'


class PureRequiredDLVSystemsTests(unittest.TestCase):
    def test_neither_system_can_be_disabled_or_selected_by_player(self):
        for name in base.REQUIRED:
            for value in (False, True):
                with self.assertRaisesRegex(ValueError, 'required, not a player choice'):
                    base.normalize({'schema': 'dlva-mod-features/1', 'optional_features': {name: value}}, CORE)


@unittest.skipUnless(_FIXTURES_AVAILABLE, _FIXTURE_SKIP)
class RequiredDLVSystemsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload, cls.receipt = base.compose(CONFIG, INPUTS, CORE_PATH)
        cls.eda = (ROOT / 'data/export_descr_ancillaries.txt').read_bytes()
        cls.loc = (ROOT / 'data/text/export_ancillaries.txt').read_bytes()
        cls.trait_text = (ROOT / 'data/text/export_VnVs.txt').read_bytes()
        cls.buildings = (ROOT / 'data/export_descr_buildings.txt').read_bytes()

    def tools(self):
        prior = CORE.load_component(Path(INPUTS['ku_builder']), 'ku_builder').load_prior(Path(INPUTS['prior_builder']))
        return prior.verified_tools(Path(INPUTS['component_tools']), {key: False for key in prior.FEATURES})

    def test_titles_and_education_are_required_alongside_previous_core(self):
        self.assertEqual(self.receipt['core_features'], list(CORE.CORE) + list(base.REQUIRED))
        self.assertEqual(len(self.receipt['core_features']), 7)
        self.assertFalse(self.receipt['core_has_player_toggles'])


    def test_native_ancillary_payload_is_exact_accepted_DLV_source(self):
        raw = self.payload['native-candidate/data/export_descr_ancillaries.txt']
        self.assertEqual(raw, self.eda)
        self.assertEqual(base.digest(raw), base.EDA_SHA)

    def test_700_ancillaries_and_all_assignment_program_occurrences_retained(self):
        audit = self.receipt['base_system_audit']
        self.assertEqual(audit['ancillary_definitions'], 700)
        self.assertEqual(audit['ancillary_trigger_occurrences'], 1616)
        self.assertEqual(audit['ancillary_trigger_identities'], 1613)
        self.assertEqual(audit['title_related_definitions'], 370)
        self.assertEqual(audit['title_assignment_occurrences'], 431)

    def test_all_title_display_and_effect_text_keys_resolve(self):
        self.assertEqual(self.receipt['base_system_audit']['title_localization_keys_verified'], 1108)

    def test_education_has_15_selected_native_triggers_and_literal_closure(self):
        audit = self.receipt['base_system_audit']['education']
        self.assertEqual(set(audit['selected_triggers']), set(base.EDUCATION))
        self.assertEqual(len(audit['selected_triggers']), 15)
        self.assertTrue(audit['source_reference_closure_verified'])
        self.assertTrue(audit['building_levels'])

    def test_previous_character_core_postimage_preserved(self):
        self.assertEqual(base.digest(self.payload['native-candidate/data/export_descr_character_traits.txt']),
                         '6fba07776e5e5bc511999849a3d41ebba7fd85467dfd1646b128ac970146dcc7')

    def test_existing_duplicate_trigger_identities_are_recorded_not_silently_deleted(self):
        self.assertEqual(self.receipt['base_system_audit']['duplicate_trigger_identities_preserved'],
                         {'witch_hunter_vnv_trigger': 2, 'slaver_vnv_trigger': 2, 'royal_escort_vnv_trigger': 2})

    def test_missing_education_trigger_blocks_required_system(self):
        with self.tools() as tools:
            decode, encode = tools['absorb_campaign_features'].decode, tools['absorb_campaign_features'].encode
            original = self.payload['native-candidate/data/export_descr_character_traits.txt']
            text, encoding = decode(original)
            changed = encode(text.replace('Trigger Graduation_Day', 'Trigger Missing_Graduation_Day'), encoding)
            self.assertNotEqual(changed, original)
            with self.assertRaisesRegex(ValueError, 'education references'):
                base.audit_retained_systems(changed, self.eda, self.trait_text, self.loc, self.buildings, tools)

    def test_missing_title_localization_blocks_required_system(self):
        with self.tools() as tools:
            decode, encode = tools['absorb_campaign_features'].decode, tools['absorb_campaign_features'].encode
            text, encoding = decode(self.loc)
            changed = encode(text.replace('{crown_england_desc}', '{missing_crown_england_desc}'), encoding)
            self.assertNotEqual(changed, self.loc)
            with self.assertRaisesRegex(ValueError, 'title display/description/effect text'):
                base.audit_retained_systems(self.payload['native-candidate/data/export_descr_character_traits.txt'],
                    self.eda, self.trait_text, changed, self.buildings, tools)

    def test_title_images_are_inventory_requirements_not_false_runtime_passes(self):
        audit = self.receipt['base_system_audit']
        self.assertTrue(audit['title_image_names'])
        self.assertFalse(audit['native_assignment_inheritance_and_effects_observed'])
        self.assertIn('selected final stage', audit['asset_and_campaign_binding'])

    def test_default_emits_three_core_files_and_no_extra_player_option(self):
        self.assertEqual(len(self.payload), 3)
        self.assertEqual(self.receipt['optional_features'], {})
        self.assertFalse(self.receipt['native_activation'])

    def test_existing_output_and_source_output_are_protected(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'existing'; target.mkdir()
            with self.assertRaises(ValueError): base.build(CONFIG, INPUTS, CORE_PATH, target)
            self.assertEqual(list(target.iterdir()), [])
        with self.assertRaises(ValueError): base.build(CONFIG, INPUTS, CORE_PATH, ROOT / 'base-systems-not-created')
        self.assertFalse((ROOT / 'base-systems-not-created').exists())

    def test_staged_receipt_binds_all_three_payload_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'new'; result = base.build(CONFIG, INPUTS, CORE_PATH, target)
            self.assertEqual(len(result['outputs']), 3)
            for name, item in result['outputs'].items():
                self.assertEqual(base.digest((target / name).read_bytes()), item['sha256'])


if __name__ == '__main__': unittest.main()
