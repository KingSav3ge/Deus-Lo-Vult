import copy
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
INPUTS = HERE / 'INPUTS.json'
if '--inputs' in sys.argv:
    at = sys.argv.index('--inputs')
    INPUTS = Path(sys.argv[at + 1])
    del sys.argv[at:at + 2]
spec = importlib.util.spec_from_file_location('levy_recovery', HERE / 'build_1180_levy_recovery.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class LevyRecoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cfg = json.loads(INPUTS.read_bytes())
        held = {}
        docs = {name: tool.read(pin, held) for name, pin in cfg['inputs'].items()}
        cls.raw = docs['edb']
        cls.policy = json.loads(docs['policy'])
        cls.parser = tool.module(docs['parser'], cfg['inputs']['parser']['path'], 'test_pinned_parser')
        cls.defs = tool.full_definitions(cls.parser, docs['units'])
        cls.scene = docs['scene']
        cls.ledger = json.loads(docs['ledger'])
        cls.after, cls.spans, cls.inverse, cls.locations = tool.repair_edb(cls.raw, cls.policy, cls.defs)

    def test_exact_five_core_levels_and_25_repair_entries(self):
        self.assertEqual([r['level'] for r in self.locations], tool.CORE_LEVELS)
        self.assertEqual(len(self.spans), 5)
        self.assertEqual(len(tool.selected_pool_rows(self.after, tool.EXPECTED_TYPES)), 25)

    def test_complete_inverse_preserves_every_original_byte(self):
        restored = self.after
        for span in reversed(self.inverse):
            at = span['offset']; old = bytes.fromhex(span['old_hex'])
            self.assertEqual(restored[at:at + len(old)], old)
            restored = restored[:at] + restored[at + len(old):]
        self.assertEqual(restored, self.raw)

    def test_all_original_active_recruitment_entries_are_exact(self):
        old = [r for r in tool.active_pools(self.raw) if r.startswith(b'recruit_pool ')]
        new = [r for r in tool.active_pools(self.after) if r.startswith(b'recruit_pool ')]
        self.assertTrue(old)
        self.assertEqual(old, new)

    def test_selected_types_cannot_be_freshly_recruited_by_added_entries(self):
        rows = tool.selected_pool_rows(self.after, tool.EXPECTED_TYPES)
        self.assertTrue(all(r.startswith(b'retrain_pool ') for r in rows))
        self.assertEqual(tool.selected_pool_rows(self.raw, tool.EXPECTED_TYPES), [])

    def test_all_633_actual_companies_join_source_core_and_owner(self):
        rows = tool.route_ledger(self.parser, self.scene, self.ledger, self.policy)
        self.assertEqual(len(rows), 633)
        self.assertEqual(len({r['region'] for r in rows}), 633)
        self.assertEqual(sum(r['nominal_men'] for r in rows), 35608)
        self.assertEqual(sum(r['nominal_upkeep'] for r in rows), 35912)
        self.assertTrue(all(not r['new_recruitment'] and not r['governor_or_other_predicates_bypassed'] for r in rows))

    def test_exact_ownership_preserved_per_pool(self):
        for name in tool.EXPECTED_TYPES:
            expected = ', '.join(self.policy['units'][name]['factions']) + ', '
            rows = tool.selected_pool_rows(self.after, [name])
            self.assertEqual(len(rows), 5)
            self.assertTrue(all(r.endswith(('requires factions { ' + expected + '}').encode()) for r in rows))

    def test_inherited_CRLF_style_is_preserved(self):
        self.assertEqual({r['line_ending_hex'] for r in self.locations}, {'0d0a'})
        self.assertTrue(all(bytes.fromhex(s['new_hex']).count(b'\r\n') == 6 for s in self.spans))

    def test_CRCRLF_fixture_is_not_normalized(self):
        doubled = self.raw.replace(b'\r\n', b'\r\r\n')
        result, spans, inverse, locations = tool.repair_edb(doubled, self.policy, self.defs)
        self.assertEqual({r['line_ending_hex'] for r in locations}, {'0d0d0a'})
        self.assertTrue(all(bytes.fromhex(s['new_hex']).count(b'\r\r\n') == 6 for s in spans))
        for edit in reversed(inverse):
            at = edit['offset']; old = bytes.fromhex(edit['old_hex'])
            result = result[:at] + result[at + len(old):]
        self.assertEqual(result, doubled)

    def test_existing_EE_peasant_routes_not_widened_or_removed(self):
        self.assertEqual(tool.selected_pool_rows(self.raw, ['EE Peasants']),
                         tool.selected_pool_rows(self.after, ['EE Peasants']))
        self.assertTrue(tool.selected_pool_rows(self.raw, ['EE Peasants']))

    def test_commented_pool_and_braces_are_not_active(self):
        prefix = b'; retrain_pool "Native Levy Archers" 1 1 1 0 { false }\r\r\n'
        result, _, _, _ = tool.repair_edb(prefix + self.raw, self.policy, self.defs)
        self.assertEqual(len(tool.selected_pool_rows(result, tool.EXPECTED_TYPES)), 25)

    def test_existing_recruit_or_retrain_collision_rejected(self):
        for keyword in ['recruit_pool', 'retrain_pool']:
            with self.subTest(keyword=keyword), self.assertRaises(ValueError):
                row = (keyword + ' "Nile Bow Levy" 1 1 1 0\n').encode()
                tool.repair_edb(row + self.raw, self.policy, self.defs)

    def test_missing_or_duplicate_core_level_rejected(self):
        for modified in [self.raw.replace(b'wooden_wall city', b'absent_wall city'),
                         self.raw.replace(b'stone_wall city', b'wooden_wall city')]:
            with self.subTest(modified=len(modified)), self.assertRaises(ValueError):
                tool.repair_edb(modified, self.policy, self.defs)

    def test_castle_does_not_accidentally_receive_city_route(self):
        changed = self.raw.replace(b'wooden_pallisade city', b'wooden_pallisade castle')
        with self.assertRaises(ValueError): tool.repair_edb(changed, self.policy, self.defs)

    def test_duplicate_city_core_building_rejected(self):
        changed = self.raw + b'\nbuilding core_building\n{\n}\n'
        with self.assertRaises(ValueError): tool.repair_edb(changed, self.policy, self.defs)

    def test_unclosed_core_block_rejected(self):
        hit = self.raw.find(b'building core_building')
        with self.assertRaises(ValueError): tool.repair_edb(self.raw[hit:hit + 300], self.policy, self.defs)

    def test_wrong_definition_owner_category_or_cost_rejected(self):
        for field, value in [('sha256', '0' * 64), ('ownership', ['england']),
                             ('category', 'cavalry'), ('recruit_cost', 1), ('nominal_upkeep', 0)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                definitions = copy.deepcopy(self.defs)
                definitions['Native Levy Archers'][field] = value
                tool.validate_policy(self.policy, definitions)

    def test_source_men_and_complete_cost_vector_not_guessed(self):
        for field, value in [('nominal_men', 80), ('stat_cost_fields', ['1', '585', '58'])]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                definitions = copy.deepcopy(self.defs)
                definitions['Native Levy Archers'][field] = value
                tool.validate_policy(self.policy, definitions)

    def test_pool_parameters_cannot_silently_expand(self):
        for field, value in [('initial', '4'), ('refill_per_turn', '1'), ('cap', '4'),
                             ('experience', '1'), ('keyword', 'recruit_pool')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                policy = copy.deepcopy(self.policy)
                policy['pool'][field] = value
                tool.validate_policy(policy, self.defs)

    def test_activation_fresh_recruitment_and_EE_scope_fail_closed(self):
        for field in ['native_activation', 'new_recruitment_allowed', 'EE_Peasants_included']:
            with self.subTest(field=field), self.assertRaises(ValueError):
                policy = copy.deepcopy(self.policy); policy[field] = True
                tool.validate_policy(policy, self.defs)

    def test_reproducible_and_inputs_unchanged(self):
        policy = copy.deepcopy(self.policy)
        self.assertEqual(tool.repair_edb(self.raw, self.policy, self.defs),
                         tool.repair_edb(self.raw, self.policy, self.defs))
        self.assertEqual(policy, self.policy)

    def test_input_hash_drift_rejected(self):
        with tempfile.TemporaryDirectory(prefix='dlva-recovery-test-') as directory:
            path = Path(directory) / 'source.txt'; path.write_bytes(b'x')
            with self.assertRaises(ValueError):
                tool.read({'path': str(path), **tool.meta(b'y')}, {})

    def test_short_output_write_does_not_pass(self):
        stream = mock.MagicMock()
        stream.__enter__.return_value.write.return_value = 1
        with mock.patch.object(Path, 'open', return_value=stream), self.assertRaises(ValueError):
            tool.write_new(HERE / 'unwritten-fault.bin', b'abc')

    def test_truncated_output_readback_does_not_pass(self):
        with tempfile.TemporaryDirectory(prefix='dlva-recovery-test-') as directory:
            path = Path(directory) / 'out.txt'
            with mock.patch.object(Path, 'read_bytes', return_value=b'a'), self.assertRaises(ValueError):
                tool.write_new(path, b'abc')


if __name__ == '__main__':
    unittest.main(verbosity=2)
