"""Pure admission tests plus explicit local, private-input integration cases."""
import importlib.util
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

TOOL = Path(__file__).resolve().parents[1] / 'tools/rebase_required_traits_1180.py'
spec = importlib.util.spec_from_file_location('required_traits_compat', TOOL)
compat = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compat)


def receipt():
    return {'schema': 'dlva-base-mod-systems/1', 'core_features': list(compat.REQUIRED),
            'optional_features': {},
            'core_has_player_toggles': False, 'native_activation': False,
            'native_loader_binding_created': False,
            'outputs': {k: {'bytes': n, 'sha256': sha} for k, (n, sha) in compat.OUTPUTS.items()}}


def encode(value):
    return json.dumps(value).encode('utf-8')


class AdmissionTests(unittest.TestCase):
    def test_complete_required_receipt_accepted(self):
        self.assertEqual(compat.read_receipt(encode(receipt()))['core_features'], list(compat.REQUIRED))

    def test_each_missing_core_group_rejected(self):
        for key in compat.REQUIRED:
            with self.subTest(key=key):
                value = receipt(); value['core_features'].remove(key)
                with self.assertRaisesRegex(ValueError, 'seven'):
                    compat.read_receipt(encode(value))

    def test_title_and_education_cannot_be_demoted(self):
        for key in ['dlv_title_ancillaries', 'dlv_education']:
            value = receipt(); value['core_features'].remove(key)
            value['optional_features'] = {key: False}
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'mandatory'):
                compat.read_receipt(encode(value))

    def test_core_switch_declaration_rejected(self):
        for value in [True, None, 0]:
            item = receipt(); item['core_has_player_toggles'] = value
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'toggles'):
                compat.read_receipt(encode(item))

    def test_core_optional_keys_rejected_even_with_all_seven_declared(self):
        for key in compat.REQUIRED:
            for enabled in [True, False]:
                item = receipt(); item['optional_features'][key] = enabled
                with self.subTest(key=key, enabled=enabled), self.assertRaisesRegex(ValueError, 'optional'):
                    compat.read_receipt(encode(item))

    def test_native_activation_and_loader_binding_rejected(self):
        for key in ['native_activation', 'native_loader_binding_created']:
            item = receipt(); item[key] = True
            with self.subTest(key=key), self.assertRaises(ValueError):
                compat.read_receipt(encode(item))

    def test_changed_payload_hash_or_length_rejected(self):
        for name in compat.OUTPUTS:
            for key, value in [('sha256', '0' * 64), ('bytes', 0)]:
                item = receipt(); item['outputs'][name][key] = value
                with self.subTest(name=name, key=key), self.assertRaisesRegex(ValueError, 'payload'):
                    compat.read_receipt(encode(item))

    def test_missing_ancillaries_or_context_cannot_pass_as_full_layer(self):
        for name in compat.OUTPUTS:
            item = receipt(); del item['outputs'][name]
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Complete'):
                compat.read_receipt(encode(item))

    def test_duplicate_json_and_trigger_ids_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON'):
            compat.read_receipt(b'{"schema":0,"schema":1}')
        with self.assertRaisesRegex(ValueError, 'Duplicate trait trigger'):
            compat.programs(b'Trigger A\nWhenToTest CharacterTurnEnd\nTrigger A\n')

    def test_unreviewed_source_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Changed baseline'):
            compat.compose(b'unreviewed', b'', b'')

    def test_native_header_indentation_inline_comments_and_apostrophes(self):
        raw = (b'Trait A\r\n; Trigger commented_out\r\n'
               b'  Trigger Education_A ; native comment\r\nWhenToTest CharacterTurnEnd\r\n'
               b"\tTrigger King's_Religion\r\nWhenToTest CharacterTurnEnd\r\n")
        self.assertEqual(set(compat.programs(raw)), {'Education_A', "King's_Religion"})


class LocalIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = os.environ.get('DLVA_REQUIRED_TRAITS_FIXTURE')
        if not fixture:
            raise unittest.SkipTest('Private local source paths absent; set DLVA_REQUIRED_TRAITS_FIXTURE explicitly')
        cls.paths = json.loads(Path(fixture).read_text(encoding='utf-8-sig'))
        if set(cls.paths) != {'baseline', 'observed', 'required', 'base_receipt'}:
            raise ValueError('Invalid explicit fixture paths')
        cls.raw = [Path(cls.paths[key]).read_bytes() for key in ['baseline', 'observed', 'required']]

    def run_build(self, output, receipt_path=None):
        p = self.paths
        return compat.build(p['baseline'], p['observed'], p['required'],
                            receipt_path or p['base_receipt'], output)

    def test_known_output_and_three_held_triggers_absent(self):
        raw, evidence = compat.compose(*self.raw)
        self.assertEqual(compat.sha(raw), compat.RESULT_SHA)
        self.assertEqual(len(raw), 1079683)
        self.assertEqual(evidence['removed_bytes'], 1190)
        self.assertTrue(set(compat.REMOVED).isdisjoint(compat.programs(raw)))
        self.assertEqual(evidence['trait_trigger_identities_before'], 2104)
        self.assertEqual(evidence['trait_trigger_identities_after'], 2101)

    def test_all_education_programs_retained_byte_exact(self):
        raw, _ = compat.compose(*self.raw)
        before, after = compat.programs(self.raw[2]), compat.programs(raw)
        for name in compat.EDUCATION:
            with self.subTest(name=name):
                self.assertEqual(before[name], after[name])

    def test_language_bonus_cleanup_and_loyalty_core_retained(self):
        raw, _ = compat.compose(*self.raw)
        before, after = compat.programs(self.raw[2]), compat.programs(raw)
        for name in ['agent63', 'AI_General_Authority_Adopted', 'AI_General_Command_Adopted',
                     'loyalty_check5', 'loyalty_check6', 'loyalty_check7']:
            with self.subTest(name=name):
                self.assertEqual(before[name], after[name])

    def test_each_changed_input_requires_review(self):
        for index in range(3):
            altered = list(self.raw); altered[index] += b'\n'
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'Changed'):
                compat.compose(*altered)

    def test_real_build_exact_and_inputs_unchanged(self):
        paths = [Path(x) for x in self.paths.values()]
        before = {p: p.read_bytes() for p in paths}
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'amendment'
            result = self.run_build(output)
            self.assertFalse(result['native_activation'])
            self.assertFalse(result['prior_native_observations_transfer'])
            self.assertEqual(result['native_runtime_tests'], 'not_run')
            self.assertTrue(result['payload_readback_verified'])
            self.assertTrue(result['receipt_readback_required'])
            self.assertFalse((output / 'TRAIT-COMPATIBILITY-RECEIPT.pending.json').exists())
            self.assertEqual(compat.sha((output / compat.TRAITS).read_bytes()), compat.RESULT_SHA)
            self.assertEqual(len(result['other_required_base_payloads_must_be_retained']), 2)
            self.assertEqual(result, json.loads((output / 'TRAIT-COMPATIBILITY-RECEIPT.json').read_text()))
        self.assertTrue(all(p.read_bytes() == raw for p, raw in before.items()))

    def test_existing_output_and_source_tree_protected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'Output must be new'):
                self.run_build(Path(folder))
        forbidden = Path(self.paths['baseline']).parent.parent / 'UNCREATED-required-traits-test'
        self.assertFalse(forbidden.exists())
        with self.assertRaisesRegex(ValueError, 'outside'):
            self.run_build(forbidden)
        self.assertFalse(forbidden.exists())

    def test_missing_core_does_not_create_partial_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); invalid = root / 'receipt/invalid.json'
            invalid.parent.mkdir(); item = receipt(); item['core_features'].remove('dlv_education')
            invalid.write_bytes(encode(item)); output = root / 'output'
            with self.assertRaisesRegex(ValueError, 'mandatory'):
                self.run_build(output, invalid)
            self.assertFalse(output.exists())

    def test_actual_cli_success_and_changed_profile_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); output = root / 'output'
            p = self.paths
            args = [sys.executable, '-I', '-S', '-B', str(TOOL), '--baseline', p['baseline'],
                    '--observed', p['observed'], '--required', p['required'],
                    '--base-receipt', p['base_receipt'], '--output', str(output)]
            good = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertFalse(json.loads(good.stdout)['native_activation'])
            altered = root / 'inputs/changed.txt'; altered.parent.mkdir()
            altered.write_bytes(self.raw[1] + b'\n')
            args[args.index('--observed') + 1] = str(altered)
            args[args.index('--output') + 1] = str(root / 'bad-output')
            bad = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2)
            self.assertIn('Changed observed profile', bad.stderr)
            self.assertFalse((root / 'bad-output').exists())

    def test_truncated_payload_returns_cli_failure_and_retains_partial(self):
        original_write = Path.write_bytes
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'output'; target = output / compat.TRAITS
            def truncate(path, raw):
                if path == target:
                    original_write(path, raw[:-1])
                    return len(raw)  # A claimed full write must not be trusted.
                return original_write(path, raw)
            p = self.paths
            argv = [str(TOOL), '--baseline', p['baseline'], '--observed', p['observed'],
                    '--required', p['required'], '--base-receipt', p['base_receipt'], '--output', str(output)]
            stdout, stderr = io.StringIO(), io.StringIO()
            with mock.patch.object(Path, 'write_bytes', new=truncate), mock.patch.object(sys, 'argv', argv), \
                    redirect_stdout(stdout), redirect_stderr(stderr):
                with self.assertRaises(SystemExit) as failed:
                    compat.main()
            self.assertEqual(failed.exception.code, 2)
            self.assertEqual(stdout.getvalue(), '')
            self.assertIn('Trait payload readback size/hash mismatch', stderr.getvalue())
            self.assertEqual(target.stat().st_size, 1079682)
            self.assertFalse((output / 'TRAIT-COMPATIBILITY-RECEIPT.json').exists())
            self.assertFalse((output / 'TRAIT-COMPATIBILITY-RECEIPT.pending.json').exists())

    def test_same_size_payload_corruption_rejected(self):
        original_write = Path.write_bytes
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'output'; target = output / compat.TRAITS
            def corrupt(path, raw):
                return original_write(path, bytes([raw[0] ^ 1]) + raw[1:] if path == target else raw)
            with mock.patch.object(Path, 'write_bytes', new=corrupt):
                with self.assertRaisesRegex(ValueError, 'Trait payload readback'):
                    self.run_build(output)
            self.assertEqual(target.stat().st_size, 1079683)
            self.assertNotEqual(compat.sha(target.read_bytes()), compat.RESULT_SHA)
            self.assertFalse((output / 'TRAIT-COMPATIBILITY-RECEIPT.json').exists())

    def test_truncated_receipt_never_published(self):
        original_write = Path.write_bytes
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'output'
            pending = output / 'TRAIT-COMPATIBILITY-RECEIPT.pending.json'
            def truncate(path, raw):
                if path == pending:
                    original_write(path, raw[:-1]); return len(raw)
                return original_write(path, raw)
            with mock.patch.object(Path, 'write_bytes', new=truncate):
                with self.assertRaisesRegex(ValueError, 'Pending receipt readback'):
                    self.run_build(output)
            self.assertTrue(pending.is_file())
            self.assertEqual(compat.sha((output / compat.TRAITS).read_bytes()), compat.RESULT_SHA)
            self.assertFalse((output / 'TRAIT-COMPATIBILITY-RECEIPT.json').exists())

    def test_valid_json_receipt_corruption_never_published(self):
        original_write = Path.write_bytes
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'output'
            pending = output / 'TRAIT-COMPATIBILITY-RECEIPT.pending.json'
            def corrupt(path, raw):
                if path == pending:
                    raw = raw.replace(b'"native_activation": false', b'"native_activation": true')
                return original_write(path, raw)
            with mock.patch.object(Path, 'write_bytes', new=corrupt):
                with self.assertRaisesRegex(ValueError, 'Pending receipt readback'):
                    self.run_build(output)
            self.assertTrue(json.loads(pending.read_bytes())['native_activation'])
            self.assertFalse((output / 'TRAIT-COMPATIBILITY-RECEIPT.json').exists())

    def test_payload_corruption_during_receipt_io_blocks_publication(self):
        original_write = Path.write_bytes
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'output'; target = output / compat.TRAITS
            pending = output / 'TRAIT-COMPATIBILITY-RECEIPT.pending.json'
            def corrupt(path, raw):
                result = original_write(path, raw)
                if path == pending:
                    original_write(target, target.read_bytes()[:-1])
                return result
            with mock.patch.object(Path, 'write_bytes', new=corrupt):
                with self.assertRaisesRegex(ValueError, 'Trait payload readback'):
                    self.run_build(output)
            self.assertTrue(pending.is_file())
            self.assertEqual(target.stat().st_size, 1079682)
            self.assertFalse((output / 'TRAIT-COMPATIBILITY-RECEIPT.json').exists())

    def test_final_readback_failure_quarantines_receipt(self):
        original_write, original_rename = Path.write_bytes, Path.rename
        for damaged in ['receipt', 'payload']:
            with self.subTest(damaged=damaged), tempfile.TemporaryDirectory() as folder:
                output = Path(folder) / 'output'; target = output / compat.TRAITS
                pending = output / 'TRAIT-COMPATIBILITY-RECEIPT.pending.json'
                final = output / 'TRAIT-COMPATIBILITY-RECEIPT.json'
                def corrupt_after_rename(path, destination):
                    result = original_rename(path, destination)
                    if path == pending:
                        damaged_path = final if damaged == 'receipt' else target
                        original_write(damaged_path, damaged_path.read_bytes()[:-1])
                    return result
                with mock.patch.object(Path, 'rename', new=corrupt_after_rename):
                    with self.assertRaisesRegex(ValueError, 'readback size/hash mismatch'):
                        self.run_build(output)
                self.assertFalse(final.exists())
                self.assertTrue((output / 'FAILED-TRAIT-COMPATIBILITY-RECEIPT.json').is_file())
                self.assertTrue(target.is_file())


if __name__ == '__main__':
    unittest.main()
