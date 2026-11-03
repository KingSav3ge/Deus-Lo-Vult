import copy
import json
import os
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'tools'))
import build_mod_feature_policy as policy

_INPUTS_ENV = os.environ.get('DLVA_MOD_POLICY_INPUTS')
_INPUTS_PATH = Path(_INPUTS_ENV) if _INPUTS_ENV else None
INPUTS = json.loads(_INPUTS_PATH.read_text()) if _INPUTS_PATH is not None and _INPUTS_PATH.is_file() else None
CONFIG = {'schema': 'dlva-mod-features/1', 'optional_features': {}}


def _input_files_available(inputs):
    if type(inputs) is not dict or any(type(inputs.get(key)) is not str or not inputs[key]
                                       for key in policy.INPUT_PATHS):
        return False
    paths = {key: Path(inputs[key]) for key in policy.INPUT_PATHS}
    files = [paths['prior_builder'], paths['ku_builder'], paths['roc_builder'],
        paths['source_root'] / 'data/export_descr_character_traits.txt',
        paths['source_root'] / 'data/export_descr_buildings.txt',
        paths['source_root'] / 'data/text/export_VnVs.txt',
        paths['bundle_root'] / 'campaign-donors.json', paths['bundle_root'] / 'character-dependencies.json',
        paths['ku_root'] / 'data/export_descr_character_traits.txt',
        paths['roc_root'] / 'data/export_descr_character_traits.txt',
    ]
    files += [paths['component_tools'] / (name + '.py') for name in (
        'absorb_campaign_features', 'audit_native_trait_closure', 'restore_dlv_native_features',
        'stage_other_mod_features', 'dlva_treasury_inflation')]
    return all(path.is_file() for path in files)


_FIXTURES_AVAILABLE = bool(_INPUTS_ENV and _input_files_available(INPUTS))
_FIXTURE_SKIP = 'Explicit DLVA_MOD_POLICY_INPUTS with all named source/component fixture files is required'


class PureModPolicyTests(unittest.TestCase):
    def test_product_config_has_no_core_switches(self):
        saved = json.loads((HERE / 'config/dlva-mod-features.json').read_text())
        self.assertEqual(saved, CONFIG)
        self.assertEqual(set(saved), {'schema', 'optional_features'})

    def test_every_core_feature_rejects_both_player_values(self):
        for key in policy.CORE:
            for enabled in (False, True):
                with self.subTest(feature=key, value=enabled):
                    with self.assertRaisesRegex(ValueError, 'not a player choice'):
                        policy.normalize({'schema': 'dlva-mod-features/1', 'optional_features': {key: enabled}})

    def test_old_review_profiles_are_not_product_configuration(self):
        with self.assertRaisesRegex(ValueError, 'core is mandatory'):
            policy.normalize({'schema': 'dlva-feature-options-ku/1', 'features': {'ku_diplomat_language_practice': False}})

    def test_incomplete_optional_systems_cannot_be_enabled(self):
        for key in policy.HELD_OPTIONAL:
            with self.subTest(feature=key):
                with self.assertRaisesRegex(ValueError, 'unavailable'):
                    policy.normalize({'schema': 'dlva-mod-features/1', 'optional_features': {key: True}})

    def test_unknown_settings_and_nonbooleans_rejected(self):
        for optional in ({'unknown': False}, {'treasury_inflation': 0}, {'treasury_inflation': 'false'}):
            with self.assertRaises(ValueError): policy.normalize({'schema': 'dlva-mod-features/1', 'optional_features': optional})

    def test_tampered_core_component_cannot_execute(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'bad.py'; path.write_text('raise RuntimeError("MUST NOT EXECUTE")')
            with self.assertRaisesRegex(ValueError, 'Core component changed'):
                policy.load_component(path, 'ku_builder')

    def test_invalid_optional_selection_leaves_no_partial_core(self):
        selected = {'schema': 'dlva-mod-features/1', 'optional_features': {'wotn_battle_ai': True}}
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'out'
            with self.assertRaises(ValueError): policy.build(selected, INPUTS, target)
            self.assertFalse(target.exists())


@unittest.skipUnless(_FIXTURES_AVAILABLE, _FIXTURE_SKIP)
class ModPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload, cls.receipt = policy.compose(CONFIG, INPUTS)


    def test_all_five_core_mechanics_are_unconditional(self):
        self.assertEqual(self.receipt['core_features'], list(policy.CORE))
        self.assertEqual(len(self.receipt['core_features']), 5)
        self.assertFalse(self.receipt['core_has_player_toggles'])

    def test_default_build_contains_real_core_files(self):
        self.assertEqual(set(self.payload), {'native-candidate/data/export_descr_character_traits.txt',
                                           'native-fragments/player-ai-context.native-candidate.txt'})
        self.assertEqual(policy.digest(self.payload['native-candidate/data/export_descr_character_traits.txt']),
                         '6fba07776e5e5bc511999849a3d41ebba7fd85467dfd1646b128ac970146dcc7')
        self.assertEqual(self.receipt['native_counts'], {'Trait': 670, 'Trigger': 2101})



    def test_internal_calculator_is_not_advertised_as_gameplay_option(self):
        for value in (False, True):
            with self.assertRaisesRegex(ValueError, 'internal capability'):
                policy.normalize({'schema': 'dlva-mod-features/1', 'optional_features': {'gr_inflation_core': value}})
        self.assertFalse(any(name.startswith('calculation/') for name in self.payload))
        self.assertEqual(self.receipt['available_optional_features'], [])


    def test_disabled_optional_system_does_not_remove_any_core(self):
        selected = {'schema': 'dlva-mod-features/1', 'optional_features': {'treasury_inflation': False}}
        payload, receipt = policy.compose(selected, INPUTS)
        self.assertEqual(payload, self.payload)
        self.assertEqual(receipt['core_features'], self.receipt['core_features'])


    def test_missing_core_component_blocks_entire_build(self):
        changed = copy.deepcopy(INPUTS)
        changed['ku_builder'] = str(HERE / 'missing-core-component.py')
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'out'
            with self.assertRaises(OSError): policy.build(CONFIG, changed, target)
            self.assertFalse(target.exists())


    def test_conflicting_mandatory_policy_cannot_be_skipped(self):
        changed = copy.deepcopy(INPUTS)
        changed['writer_inventory']['writers'] = [{'resource': 'trait-policy:fortification-loyalty', 'owner': 'other'}]
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'out'
            with self.assertRaisesRegex(ValueError, 'Competing mandatory'):
                policy.build(CONFIG, changed, target)
            self.assertFalse(target.exists())


    def test_native_activation_is_still_an_integrator_gate(self):
        self.assertFalse(self.receipt['native_activation'])
        self.assertFalse(self.receipt['native_loader_binding_created'])
        self.assertEqual(self.receipt['runtime_receipts'], [])

    def test_input_config_and_writer_assertions_are_preserved(self):
        selected, inputs = copy.deepcopy(CONFIG), copy.deepcopy(INPUTS)
        before = copy.deepcopy((selected, inputs)); policy.compose(selected, inputs)
        self.assertEqual((selected, inputs), before)
        self.assertEqual(self.receipt['writer_inventory'], INPUTS['writer_inventory'])

    def test_build_hashes_every_emitted_core_payload(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'out'; receipt = policy.build(CONFIG, INPUTS, target)
            self.assertEqual(len(receipt['outputs']), 2)
            for relative, item in receipt['outputs'].items():
                self.assertEqual(policy.digest((target / relative).read_bytes()), item['sha256'])

    def test_existing_output_and_source_root_are_protected(self):
        with tempfile.TemporaryDirectory() as temp:
            existing = Path(temp) / 'existing'; existing.mkdir()
            for target in (existing, Path(INPUTS['source_root']) / 'core-output-not-created'):
                with self.assertRaises(ValueError): policy.build(CONFIG, INPUTS, target)
            self.assertEqual(list(existing.iterdir()), [])

    def test_invalid_path_types_fail_before_output(self):
        changed = copy.deepcopy(INPUTS); changed['ku_root'] = None
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'out'
            with self.assertRaisesRegex(ValueError, 'explicit strings'): policy.build(CONFIG, changed, target)
            self.assertFalse(target.exists())


class BasePolicyPortabilityTests(unittest.TestCase):
    def probe_discovery(self, missing_paths=False):
        environment = os.environ.copy()
        variables = ('DLVA_MOD_POLICY_INPUTS', 'DLVA_BASE_SYSTEM_INPUTS', 'DLVA_BASE_CORE_BUILDER')
        for name in variables:
            environment.pop(name, None)
        probe = r"""
import io
import json
from pathlib import Path
import sys
import unittest
root = Path.cwd()
sys.path.insert(0, str(root / 'tools'))
def cases(suite):
    for case in suite:
        if isinstance(case, unittest.TestSuite):
            yield from cases(case)
        elif case.__class__.__name__ != 'BasePolicyPortabilityTests':
            yield case
suite = unittest.TestSuite()
for pattern in ('test_mod_feature_policy.py', 'test_base_mod_systems.py'):
    suite.addTests(cases(unittest.defaultTestLoader.discover(str(root / 'tests'), pattern=pattern)))
class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.success_ids = []
    def addSuccess(self, test):
        super().addSuccess(test)
        self.success_ids.append(test.id())
stream = io.StringIO()
result = unittest.TextTestRunner(stream=stream, resultclass=Result).run(suite)
print(json.dumps({'tests_run': result.testsRun, 'success_ids': result.success_ids,
                  'skips': [(test.id(), reason) for test, reason in result.skipped],
                  'errors': len(result.errors), 'failures': len(result.failures), 'log': stream.getvalue()}))
sys.exit(0 if result.wasSuccessful() else 1)
"""
        with tempfile.TemporaryDirectory(prefix='dlva-base-portability-') as temporary:
            if missing_paths:
                for name in variables:
                    environment[name] = str(Path(temporary) / name)
            result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', probe], cwd=HERE,
                                    env=environment, capture_output=True, text=True, timeout=60, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['errors'], 0)
        self.assertEqual(report['failures'], 0)
        self.assertEqual(report['tests_run'], 32)
        self.assertEqual(len(report['success_ids']), 8)
        self.assertEqual(len(report['skips']), 24)
        self.assertIn('test_mod_feature_policy.PureModPolicyTests.test_product_config_has_no_core_switches', report['success_ids'])
        self.assertIn('test_base_mod_systems.PureRequiredDLVSystemsTests.test_neither_system_can_be_disabled_or_selected_by_player', report['success_ids'])
        self.assertTrue(all('Explicit DLVA_' in reason for _, reason in report['skips']))

    def test_unset_environment_discovery_runs_pure_policy_and_base_checks(self):
        self.probe_discovery()

    def test_missing_explicit_fixture_paths_skip_native_cases_without_import_error(self):
        self.probe_discovery(missing_paths=True)


if __name__ == '__main__': unittest.main()
