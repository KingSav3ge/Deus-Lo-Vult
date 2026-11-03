import os
from pathlib import Path
import re
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
_SOURCE_ENV = os.environ.get('DLVA_OTHER_SOURCE')
_BUNDLES_ENV = os.environ.get('DLVA_OTHER_BUNDLES')
_PRIOR_ENV = os.environ.get('DLVA_PRIOR_TRAIT_CANDIDATE')
SOURCE = Path(_SOURCE_ENV) if _SOURCE_ENV else HERE
BUNDLES = Path(_BUNDLES_ENV) if _BUNDLES_ENV else None
PRIOR = Path(_PRIOR_ENV) if _PRIOR_ENV else None
_FIXTURES_AVAILABLE = bool(_SOURCE_ENV and _BUNDLES_ENV and _PRIOR_ENV and all(path.is_file() for path in (
    PRIOR, BUNDLES / 'character-dependencies.json', BUNDLES / 'gr-script-sources.json',
    SOURCE / 'data/export_descr_character_traits.txt', SOURCE / 'data/export_descr_buildings.txt',
    SOURCE / 'data/text/export_VnVs.txt',
)))
_FIXTURE_SKIP = ('Explicit DLVA_OTHER_SOURCE, DLVA_OTHER_BUNDLES and DLVA_PRIOR_TRAIT_CANDIDATE '
                 'with the named native/donor fixture files are required')
sys.path.insert(0, str(SOURCE / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from absorb_campaign_features import decode, read_bundle
from audit_native_trait_closure import blocks
import stage_other_mod_features as stage
from dlva_treasury_inflation import TurnQuote, band_percent, scale_cost


class InflationCoreTests(unittest.TestCase):
    def test_each_treasury_boundary(self):
        for threshold in range(10000, 60001, 10000):
            with self.subTest(threshold=threshold):
                self.assertEqual(band_percent(threshold - 1), (threshold // 10000 - 1) * 5)
                self.assertEqual(band_percent(threshold), threshold // 10000 * 5)

    def test_debt_zero_and_high_treasury(self):
        self.assertEqual([band_percent(x) for x in (-100000, 0, 9999, 900000)], [0, 0, 0, 30])

    def test_unknown_or_boolean_treasury_is_rejected(self):
        for value in (None, True, 10000.0, '10000'):
            with self.assertRaises(ValueError): band_percent(value)

    def test_source_round_half_up(self):
        self.assertEqual(scale_cost(10, 5), 11)
        self.assertEqual(scale_cost(30, 5), 32)
        self.assertEqual(scale_cost(100, 30), 130)

    def test_all_bands_match_bounded_donor_float_rule(self):
        for base in (1, 2, 9, 10, 19, 99, 100, 999, 10000, 1000000):
            for pct in (0, 5, 10, 15, 20, 25, 30):
                self.assertEqual(scale_cost(base, pct), int(base * (100 + pct) / 100.0 + 0.5))

    def test_null_zero_and_negative_costs_are_preserved(self):
        self.assertIsNone(scale_cost(None, 30))
        self.assertEqual(scale_cost(0, 30), 0)
        self.assertEqual(scale_cost(-1, 30), -1)

    def test_zero_band_is_identity(self):
        self.assertEqual(scale_cost(2147483647, 0), 2147483647)

    def test_unsupported_cost_and_overflow_block(self):
        for cost in (True, 1.5, '100', 2**31):
            with self.assertRaises(ValueError): scale_cost(cost, 5)
        with self.assertRaises(ValueError): scale_cost(2147483647, 30)

    def test_unknown_percent_blocks(self):
        for pct in (-5, 1, 35, True, None):
            with self.assertRaises(ValueError): scale_cost(100, pct)

    def test_turn_snapshot_keeps_initial_band_despite_spending(self):
        treasury = 60000
        quote = TurnQuote.capture(treasury)
        treasury = 0
        self.assertEqual(quote.prices({'unit': 100}), {'unit': 130})
        self.assertEqual(quote.treasury_at_start, 60000)

    def test_requoting_original_baselines_does_not_compound(self):
        quote = TurnQuote.capture(50000); baseline = {'building': 200, 'unit': 100}
        first = quote.prices(baseline)
        self.assertEqual(quote.prices(baseline), first)
        self.assertEqual(baseline, {'building': 200, 'unit': 100})

    def test_restore_values_preserve_exact_baselines(self):
        quote = TurnQuote.capture(60000); baseline = {'building': 101, 'unknown': None}
        self.assertEqual(quote.restore_values(baseline), baseline)
        self.assertIsNot(quote.restore_values(baseline), baseline)

    def test_snapshot_band_cannot_be_forged(self):
        with self.assertRaises(ValueError): TurnQuote(60000, 0)

    def test_prices_require_explicit_identity_map(self):
        quote = TurnQuote.capture(10000)
        for value in (None, [], {'': 10}, {1: 10}):
            with self.assertRaises(ValueError): quote.prices(value)


class SourceParserTests(unittest.TestCase):
    def test_duplicate_donor_inventory_does_not_silently_deduplicate(self):
        groups = stage.donor_blocks(b'Trigger X\nWhenToTest A\nTrigger X\nWhenToTest B\n')
        self.assertEqual(len(groups['Trigger']['X']), 2)


@unittest.skipUnless(_FIXTURES_AVAILABLE, _FIXTURE_SKIP)
class SourceImplementationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bb = read_bundle(BUNDLES / 'character-dependencies.json')['bb436-export-descr-character-traits']
        cls.gr = read_bundle(BUNDLES / 'gr-script-sources.json')['gr-source-017']
        cls.native = (SOURCE / 'data/export_descr_character_traits.txt').read_bytes()

    def test_bb_cleanup_adds_only_two_unique_triggers(self):
        result, duplicates = stage.add_bb_cleanup(self.native, self.bb)
        old, new = blocks(decode(self.native)[0]), blocks(decode(result)[0])
        self.assertEqual(new['Trait'], old['Trait'])
        self.assertEqual(set(new['Trigger']) - set(old['Trigger']), set(stage.CLEANUP))
        for key in old['Trigger']:
            self.assertEqual(new['Trigger'][key]['code'].strip(), old['Trigger'][key]['code'].strip())
        self.assertGreater(len(duplicates), 0)
        self.assertNotIn('Usage501', set(new['Trigger']) - set(old['Trigger']))

    def test_cleanup_preserves_previous_27_byte_reference_repair(self):
        raw = PRIOR.read_bytes(); result, _ = stage.add_bb_cleanup(raw, self.bb)
        before, after = blocks(decode(raw)[0]), blocks(decode(result)[0])
        for name in ('Royal_Relation_English_CharacterComesOfAge_Father', 'princess_mom_was_bitch_1'):
            self.assertEqual(before['Trigger'][name]['code'], after['Trigger'][name]['code'])

    def test_cleanup_is_local_only_and_reduces_one_point(self):
        result, _ = stage.add_bb_cleanup(self.native, self.bb)
        parsed = blocks(decode(result)[0])
        for name, trait in stage.CLEANUP.items():
            code = parsed['Trigger'][name]['code']
            self.assertIn('CharacterIsLocal', code)
            self.assertIn('Trait ' + trait + ' > 0', code)
            self.assertIn('Affects ' + trait + ' -1 Chance 100', code)
            self.assertNotIn('not CharacterIsLocal', code)

    def test_repeated_or_modified_native_input_rejected(self):
        result, _ = stage.add_bb_cleanup(self.native, self.bb)
        for raw in (result, self.native + b';changed'):
            with self.assertRaises(ValueError): stage.add_bb_cleanup(raw, self.bb)

    def test_modified_donor_rejected(self):
        with self.assertRaises(ValueError): stage.add_bb_cleanup(self.native, self.bb + b';changed')
        with self.assertRaises(ValueError): stage.gr_calculation_fragment(self.gr + b'//changed')

    def test_gr_fragment_contains_pure_source_calculations_only(self):
        raw = stage.gr_calculation_fragment(self.gr)
        self.assertIn(b'DLVA_GR_InflationCore.bandPct <- function', raw)
        self.assertIn(b'DLVA_GR_InflationCore.scaleCost <- function', raw)
        for token in (b'::game', b'events.on', b'persistent', b'require('):
            self.assertNotIn(token, raw)
        self.assertIn(b'if (money >= 60000) return 30', raw)
        self.assertIn(b'(scaledValue + 0.5).tointeger()', raw)

    def test_stage_composes_previous_native_candidate_and_closes_references(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'new'
            result = stage.stage(SOURCE, PRIOR, BUNDLES, target)
            self.assertTrue(result['bb_selected_reference_audit']['source_reference_closure_verified'])
            self.assertEqual(len(list(target.rglob('export_descr_character_traits.txt'))), 1)
            self.assertFalse(result['native_activation'])
            self.assertFalse(result['native_runtime_observed'])

    def test_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'existing'; target.mkdir()
            with self.assertRaises(ValueError): stage.stage(SOURCE, PRIOR, BUNDLES, target)
            self.assertEqual(list(target.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
