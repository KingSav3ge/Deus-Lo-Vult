import copy
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / 'tools'))
import build_feature_options as feature

_SOURCE_ENV = os.environ.get('DLVA_OPTION_SOURCE')
_COMPONENTS_ENV = os.environ.get('DLVA_OPTION_COMPONENTS')
_BUNDLES_ENV = os.environ.get('DLVA_OPTION_BUNDLES')
SOURCE = Path(_SOURCE_ENV) if _SOURCE_ENV else HERE
_REQUESTED_COMPONENTS = Path(_COMPONENTS_ENV) if _COMPONENTS_ENV else None
_COMPONENTS_AVAILABLE = bool(_COMPONENTS_ENV and all(
    (_REQUESTED_COMPONENTS / (name + '.py')).is_file() for name in feature.PINS))
# Pure import/cache checks use the admitted authored tools when private fixtures
# are absent. Donor-backed tests still require all explicit fixture variables.
COMPONENTS = _REQUESTED_COMPONENTS if _COMPONENTS_AVAILABLE else HERE / 'tools'
BUNDLES = Path(_BUNDLES_ENV) if _BUNDLES_ENV else HERE / '.missing-DLVA_OPTION_BUNDLES'
_FIXTURES_AVAILABLE = bool(_SOURCE_ENV and _COMPONENTS_ENV and _BUNDLES_ENV and _COMPONENTS_AVAILABLE
    and all(path.is_file() for path in (
        SOURCE / 'data/export_descr_character_traits.txt', SOURCE / 'data/export_descr_buildings.txt',
        SOURCE / 'data/text/export_VnVs.txt', BUNDLES / 'campaign-donors.json',
        BUNDLES / 'character-dependencies.json', BUNDLES / 'gr-script-sources.json',
    )))
_FIXTURE_SKIP = ('Explicit DLVA_OPTION_SOURCE, DLVA_OPTION_COMPONENTS and DLVA_OPTION_BUNDLES '
                 'with the named native/donor fixture files are required')
requires_option_fixtures = unittest.skipUnless(_FIXTURES_AVAILABLE, _FIXTURE_SKIP)
INVENTORY = {'schema': 'dlva-feature-writers/1',
             'base_trait_sha256': feature.BASE_PINS['data/export_descr_character_traits.txt'], 'writers': []}


def profile(**features):
    return {'schema': 'dlva-feature-options/1', 'features': features}


class FeatureOptionTests(unittest.TestCase):
    def compose(self, selected, inventory=INVENTORY):
        return feature.compose(selected, SOURCE, COMPONENTS, BUNDLES, inventory)

    def test_saved_defaults_disable_every_option(self):
        saved = json.loads((HERE / 'config/dlva-feature-options.json').read_text())
        self.assertEqual(set(saved['features']), set(feature.FEATURES))
        self.assertFalse(any(feature.options(saved).values()))

    def test_default_noop_needs_no_donor_or_component_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            result = feature.build(profile(), root / 'missing-source', root / 'missing-tools',
                                   root / 'missing-bundles', None, root / 'new-output')
            self.assertEqual(result['outputs'], {})
            self.assertFalse(result['native_activation'])
            self.assertEqual([p.name for p in (root / 'new-output').iterdir()], ['FEATURE-RECEIPT.json'])

    @requires_option_fixtures
    def test_all_16_option_combinations_compose_without_duplicate_behaviors(self):
        for bits in itertools.product((False, True), repeat=4):
            selected = dict(zip(feature.FEATURES, bits))
            with self.subTest(selected=selected):
                payload, info = self.compose(profile(**selected))
                self.assertFalse(info['native_activation']); self.assertFalse(info['native_loader_binding_created'])
                trait = 'native-candidate/data/export_descr_character_traits.txt'
                self.assertEqual(trait in payload, selected['dlv_royal_references'] or selected['bb_player_bonus_cleanup'])
                self.assertEqual('native-fragments/player-ai-context.native-candidate.txt' in payload, selected['dlv_player_ai_context'])
                self.assertEqual('calculation/gr-inflation-policy.json' in payload, selected['gr_inflation_core'])
                if trait in payload:
                    with feature.verified_tools(COMPONENTS, feature.options(profile(**selected))) as tools:
                        parsed = tools['audit_native_trait_closure'].blocks(tools['absorb_campaign_features'].decode(payload[trait])[0])
                    self.assertEqual(len(parsed['Trait']), 670)
                    self.assertEqual(len(parsed['Trigger']), 2100 if selected['bb_player_bonus_cleanup'] else 2098)

    @requires_option_fixtures
    def test_combined_trait_bytes_match_prior_composed_candidate(self):
        payload, _ = self.compose(profile(dlv_royal_references=True, bb_player_bonus_cleanup=True))
        raw = payload['native-candidate/data/export_descr_character_traits.txt']
        self.assertEqual(feature.digest(raw), '3cd8cae119f94be14e957e0a383054fa2ca2a6d3b1a88b1b62449802ebacb787')

    @requires_option_fixtures
    def test_disabling_cleanup_rebuilds_reference_only_from_clean_base(self):
        on, _ = self.compose(profile(dlv_royal_references=True, bb_player_bonus_cleanup=True))
        off, _ = self.compose(profile(dlv_royal_references=True, bb_player_bonus_cleanup=False))
        name = 'native-candidate/data/export_descr_character_traits.txt'
        self.assertNotEqual(on[name], off[name])
        self.assertEqual(feature.digest(off[name]), '44c574867fef0627223787bece3ff0bfb9e89b1c4b87da8521b7c8265b7034c1')
        self.assertEqual(feature.digest((SOURCE / 'data/export_descr_character_traits.txt').read_bytes()), feature.BASE_PINS['data/export_descr_character_traits.txt'])

    def test_missing_writer_inventory_blocks_native_selection(self):
        with self.assertRaisesRegex(ValueError, 'inventory'):
            self.compose(profile(bb_player_bonus_cleanup=True), None)

    def test_wrong_baseline_inventory_blocks(self):
        inventory = dict(INVENTORY, base_trait_sha256='other')
        with self.assertRaises(ValueError): self.compose(profile(dlv_royal_references=True), inventory)

    def test_existing_player_ai_context_producer_conflicts(self):
        inventory = dict(INVENTORY, writers=[{'resource': 'event-counter:is_the_ai', 'owner': 'existing-script'}])
        with self.assertRaisesRegex(ValueError, 'Competing producer'):
            self.compose(profile(dlv_player_ai_context=True), inventory)

    def test_existing_cleanup_owner_also_blocks_duplicate_registration(self):
        inventory = dict(INVENTORY, writers=[{'resource': feature.RESOURCES['bb_player_bonus_cleanup'][0], 'owner': 'bb_player_bonus_cleanup'}])
        with self.assertRaisesRegex(ValueError, 'Competing producer'):
            self.compose(profile(bb_player_bonus_cleanup=True), inventory)

    @requires_option_fixtures
    def test_unrelated_writer_is_compatible(self):
        inventory = dict(INVENTORY, writers=[{'resource': 'event-counter:unrelated', 'owner': 'other'}])
        payload, _ = self.compose(profile(dlv_player_ai_context=True), inventory)
        self.assertEqual(len(payload), 1)

    def test_duplicate_and_malformed_writer_records_rejected(self):
        record = {'resource': 'other', 'owner': 'other'}
        for writers in ([record, record], [{}], [dict(record, extra=True)]):
            with self.assertRaises(ValueError):
                self.compose(profile(dlv_royal_references=True), dict(INVENTORY, writers=writers))

    def test_unknown_profile_settings_and_nonbooleans_fail_closed(self):
        for selected in (profile(made_up=True), profile(bb_player_bonus_cleanup=1),
                         {'schema': 'future', 'features': {}}, {'schema': 'dlva-feature-options/1', 'features': {}, 'extra': True}):
            with self.assertRaises(ValueError): feature.options(selected)

    def test_incomplete_runtime_and_legacy_calendar_options_rejected(self):
        for held in feature.HELD:
            with self.subTest(held=held):
                with self.assertRaisesRegex(ValueError, feature.HELD[held]): feature.options(profile(**{held: True}))

    @requires_option_fixtures
    def test_core_only_does_not_require_native_data_or_writer_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            payload, info = feature.compose(profile(gr_inflation_core=True), Path(temp) / 'no-data', COMPONENTS, BUNDLES)
            self.assertEqual(set(payload), {'calculation/gr-inflation-core.native-fragment.nut.txt', 'calculation/gr-inflation-policy.json'})
            self.assertFalse(info['native_activation'])
            policy = json.loads(payload['calculation/gr-inflation-policy.json'])
            self.assertIsNone(policy['host_adapter']); self.assertFalse(policy['native_price_writes'])

    def test_changed_component_rejected_before_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'absorb_campaign_features.py').write_text('raise RuntimeError("MUST NOT EXECUTE")')
            with self.assertRaisesRegex(ValueError, 'component changed'):
                feature.compose(profile(gr_inflation_core=True), SOURCE, root, BUNDLES)

    def test_preloaded_module_cache_cannot_override_verified_bytes_and_is_restored(self):
        sentinel = types.ModuleType('absorb_campaign_features')
        previous = sys.modules.get('absorb_campaign_features')
        sys.modules['absorb_campaign_features'] = sentinel
        try:
            with feature.verified_tools(COMPONENTS, feature.options(profile(dlv_royal_references=True))) as tools:
                self.assertIsNot(tools['absorb_campaign_features'], sentinel)
                self.assertTrue(callable(tools['absorb_campaign_features'].decode))
            self.assertIs(sys.modules['absorb_campaign_features'], sentinel)
        finally:
            if previous is None: sys.modules.pop('absorb_campaign_features', None)
            else: sys.modules['absorb_campaign_features'] = previous

    @requires_option_fixtures
    def test_input_profile_and_inventory_preserved(self):
        selected = profile(dlv_player_ai_context=True); inventory = copy.deepcopy(INVENTORY)
        before = copy.deepcopy((selected, inventory)); self.compose(selected, inventory)
        self.assertEqual((selected, inventory), before)

    def test_existing_output_and_source_output_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            existing = Path(temp) / 'existing'; existing.mkdir()
            for target in (existing, SOURCE / 'feature-output-not-created'):
                with self.assertRaises(ValueError):
                    feature.build(profile(), SOURCE, COMPONENTS, BUNDLES, None, target)
            self.assertEqual(list(existing.iterdir()), [])
        self.assertFalse((SOURCE / 'feature-output-not-created').exists())

    def test_competing_writer_leaves_no_partial_output(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'new'
            inventory = dict(INVENTORY, writers=[{'resource': 'event-counter:is_the_ai', 'owner': 'other'}])
            with self.assertRaises(ValueError):
                feature.build(profile(dlv_player_ai_context=True), SOURCE, COMPONENTS, BUNDLES, inventory, target)
            self.assertFalse(target.exists())

    def test_previous_output_cannot_be_used_as_clean_baseline_even_for_all_off(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); (root / 'FEATURE-RECEIPT.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'previous feature output'):
                feature.compose(profile(), root, COMPONENTS, BUNDLES)


class FeatureFixturePortabilityTests(unittest.TestCase):
    """Ordinary discovery must keep pure cases runnable without private fixtures."""

    def probe_discovery(self, missing_paths=False):
        fixture_variables = (
            'DLVA_RESTORATION_SOURCE', 'DLVA_RESTORATION_DONOR', 'DLVA_OTHER_SOURCE',
            'DLVA_OTHER_BUNDLES', 'DLVA_PRIOR_TRAIT_CANDIDATE', 'DLVA_OPTION_SOURCE',
            'DLVA_OPTION_COMPONENTS', 'DLVA_OPTION_BUNDLES',
        )
        environment = os.environ.copy()
        for variable in fixture_variables:
            environment.pop(variable, None)
        probe = r'''
import io
import json
from pathlib import Path
import sys
import unittest
root = Path.cwd()
sys.path.insert(0, str(root / 'tools'))
def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        elif test.__class__.__name__ != 'FeatureFixturePortabilityTests':
            yield test
suite = unittest.TestSuite()
for pattern in ('test_dlv_native_restoration.py', 'test_other_mod_features.py', 'test_feature_options.py'):
    discovered = unittest.defaultTestLoader.discover(str(root / 'tests'), pattern=pattern)
    suite.addTests(cases(discovered))
class Result(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.success_ids = []
    def addSuccess(self, test):
        super().addSuccess(test)
        self.success_ids.append(test.id())
log = io.StringIO()
result = unittest.TextTestRunner(stream=log, resultclass=Result).run(suite)
print(json.dumps({'tests_run': result.testsRun, 'success_ids': result.success_ids,
                  'skips': [(test.id(), reason) for test, reason in result.skipped],
                  'failures': len(result.failures), 'errors': len(result.errors), 'log': log.getvalue()}))
sys.exit(0 if result.wasSuccessful() else 1)
'''
        with tempfile.TemporaryDirectory(prefix='dlva-portability-') as temporary:
            if missing_paths:
                for variable in fixture_variables:
                    environment[variable] = str(Path(temporary) / variable)
            process = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', probe],
                                     cwd=HERE, env=environment, capture_output=True,
                                     text=True, timeout=60, check=False)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(result['errors'], 0)
        self.assertEqual(result['failures'], 0)
        self.assertEqual(result['tests_run'], 63)
        self.assertEqual(len(result['success_ids']), 39)
        self.assertEqual(len(result['skips']), 24)
        for name in (
            'test_dlv_native_restoration.ReferenceRepairTests.test_utf16_round_trip_preserved',
            'test_other_mod_features.InflationCoreTests.test_each_treasury_boundary',
            'test_other_mod_features.SourceParserTests.test_duplicate_donor_inventory_does_not_silently_deduplicate',
            'test_feature_options.FeatureOptionTests.test_saved_defaults_disable_every_option',
            'test_feature_options.FeatureOptionTests.test_default_noop_needs_no_donor_or_component_files',
        ):
            self.assertIn(name, result['success_ids'])
        self.assertTrue(all('Explicit DLVA_' in reason for _, reason in result['skips']))

    def test_normal_discovery_without_fixture_environment_runs_pure_cases(self):
        self.probe_discovery()

    def test_normal_discovery_with_missing_fixture_paths_skips_only_fixture_cases(self):
        self.probe_discovery(missing_paths=True)


if __name__ == '__main__':
    unittest.main()
