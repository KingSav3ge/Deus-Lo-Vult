import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('commander_scope', HERE / 'review_1180_commander_scope.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class Parser:
    """Structured source cases isolate policy decisions from the already pinned parser."""
    sites = []
    actors = []

    @classmethod
    def faction_blocks(cls, scene):
        return {'england': {'raw': scene, 'start': 0}}

    @classmethod
    def settlements(cls, raw):
        return copy.deepcopy(cls.sites)

    @classmethod
    def character_records(cls, raw, start):
        return copy.deepcopy(cls.actors)


def case(kind='city', level='village', actor_type='general', hold=True):
    Parser.sites = [{'region': 'Test_Province', 'kind': kind, 'level': level}]
    Parser.actors = ([] if actor_type is None else [{
        'name': 'Source actor', 'type': actor_type, 'xy': [12, 34],
        'has_army_keyword': True, 'unit_records': ['Peasants exp 0 armour 0 weapon_lvl 0']}])
    ledger = [{'region': 'Test_Province', 'owner': 'england', 'xy': [12, 34],
               'persistent_commander_hold_retained': hold}]
    return ledger


class CommanderScopeTests(unittest.TestCase):
    def test_civil_village_waives_hold_and_keeps_units(self):
        rows = review.scope_rows(Parser, b'scene', case())
        self.assertFalse(rows[0]['commander_required'])
        self.assertTrue(rows[0]['previous_hold_waived_for_village'])
        self.assertTrue(rows[0]['military_source_present'])
        self.assertFalse(rows[0]['optional_higher_quality_unit_selected'])

    def test_every_non_village_city_level_requires_commander(self):
        for level in sorted(review.CITY_LEVELS - {'village'}):
            with self.subTest(level=level):
                row = review.scope_rows(Parser, b's', case(level=level))[0]
                self.assertTrue(row['commander_required'])
                self.assertEqual(row['commander_status'], 'REQUIRED_UNRESOLVED')

    def test_every_castle_level_including_native_village_requires_commander(self):
        for level in sorted(review.CASTLE_LEVELS):
            with self.subTest(level=level):
                row = review.scope_rows(Parser, b's', case(kind='castle', level=level))[0]
                self.assertTrue(row['commander_required'])

    def test_named_source_character_is_not_native_or_history_qualification(self):
        row = review.scope_rows(Parser, b's', case(level='town', actor_type='named character', hold=False))[0]
        self.assertEqual(row['commander_status'], 'SOURCE_NAMED_CHARACTER_PRESENT_UNQUALIFIED')
        self.assertFalse(row['historical_identity_qualified'])
        self.assertFalse(row['native_persistence_or_TWME_conversion_qualified'])

    def test_existing_named_village_actor_is_observed_not_deleted(self):
        row = review.scope_rows(Parser, b's', case(actor_type='named character', hold=False))[0]
        self.assertFalse(row['commander_required'])
        self.assertTrue(row['source_named_character_present'])
        self.assertEqual(row['source_residents'][0]['name'], 'Source actor')
        self.assertFalse(row['native_mutation'])

    def test_generic_army_does_not_satisfy_non_village_commander(self):
        row = review.scope_rows(Parser, b's', case(level='city'))[0]
        self.assertEqual(row['commander_status'], 'REQUIRED_UNRESOLVED')

    def test_promoted_village_reenters_requirement(self):
        ledger = case()
        before = review.scope_rows(Parser, b's', ledger)[0]
        Parser.sites[0]['level'] = 'town'
        after = review.scope_rows(Parser, b's', ledger)[0]
        self.assertFalse(before['commander_required'])
        self.assertTrue(after['commander_required'])

    def test_absent_units_remain_visible_under_village_exception(self):
        row = review.scope_rows(Parser, b's', case(actor_type=None))[0]
        self.assertFalse(row['military_source_present'])
        self.assertFalse(row['commander_required'])

    def test_offsite_actor_does_not_satisfy_site(self):
        ledger = case(level='town', actor_type='named character')
        Parser.actors[0]['xy'] = [13, 34]
        row = review.scope_rows(Parser, b's', ledger)[0]
        self.assertEqual(row['commander_status'], 'REQUIRED_UNRESOLVED')

    def test_agent_does_not_satisfy_military_commander(self):
        ledger = case(level='town', actor_type='merchant')
        row = review.scope_rows(Parser, b's', ledger)[0]
        self.assertEqual(row['commander_status'], 'REQUIRED_UNRESOLVED')

    def test_unknown_or_contradictory_tier_fails_closed(self):
        for kind, level in [('city', 'metropolis'), ('castle', 'huge_city'), ('', 'village')]:
            with self.subTest(kind=kind, level=level), self.assertRaises(ValueError):
                review.scope_rows(Parser, b's', case(kind=kind, level=level))

    def test_bad_ledger_join_rejected(self):
        for mutation in ['owner', 'extra', 'duplicate', 'missing', 'coordinate', 'hold']:
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                ledger = case()
                if mutation == 'owner': ledger[0]['owner'] = 'france'
                if mutation == 'extra': ledger.append({**ledger[0], 'region': 'Extra_Province'})
                if mutation == 'duplicate': ledger.append(dict(ledger[0]))
                if mutation == 'missing': ledger = []
                if mutation == 'coordinate': ledger[0]['xy'] = [True, 34]
                if mutation == 'hold': ledger[0]['persistent_commander_hold_retained'] = 'false'
                review.scope_rows(Parser, b's', ledger)

    def test_input_objects_are_unchanged_and_output_reproducible(self):
        ledger = case()
        before = copy.deepcopy(ledger)
        first = review.scope_rows(Parser, b's', ledger)
        self.assertEqual(first, review.scope_rows(Parser, b's', ledger))
        self.assertEqual(ledger, before)

    def test_summary_does_not_promote_units_or_TWME_to_commander(self):
        summary = review.summarize(review.scope_rows(Parser, b's', case(level='town')))
        self.assertEqual(summary['required_sites_unresolved'], 1)
        self.assertEqual(summary['new_units_or_characters'], 0)
        self.assertFalse(summary['TWME_conversion_proven'])

    def test_policy_keeps_optional_role_optional(self):
        policy = json.loads((HERE / 'COMMANDER-POLICY.json').read_text())
        review.validate_policy(policy)
        for field, value in [('required', True), ('automatic_placement', True),
                             ('max_additional_companies_per_site', 2), ('TWME_conversion_proven', True)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                changed = copy.deepcopy(policy)
                changed['optional_higher_quality_unit'][field] = value
                review.validate_policy(changed)

    def test_unreviewed_optional_unit_cannot_enter_this_amendment(self):
        policy = json.loads((HERE / 'COMMANDER-POLICY.json').read_text())
        policy['selected_optional_unit_proposals'] = [{'region': 'Test_Province', 'unit': 'Anything'}]
        with self.assertRaises(ValueError): review.validate_policy(policy)


if __name__ == '__main__':
    unittest.main(verbosity=2)
