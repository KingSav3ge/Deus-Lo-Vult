import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

TOOL = Path(__file__).resolve().parents[1] / 'tools/merge_1180_beta_components.py'
spec = importlib.util.spec_from_file_location('beta_byte_merge', TOOL)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def recipe(identifier, name, before, offset, old, new):
    after = before[:offset] + new + before[offset + len(old):]
    return {'schema': m.COMPONENT_SCHEMA, 'id': identifier, 'targets': [
        {'path': name, 'before': m.fingerprint(before), 'after': m.fingerprint(after),
         'spans': [{'offset': offset, 'old_hex': old.hex(), 'new_hex': new.hex()}]}]}


class MergeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-byte-merge-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = self.root / 'base'
        self.base.mkdir()
        self.manifests = self.root / 'manifests'
        self.manifests.mkdir()
        self.target = 'data/scenario.txt'
        self.raw = b'first\nabc 400\nlast\n'
        (self.base / 'data').mkdir()
        (self.base / self.target).write_bytes(self.raw)
        self.a = recipe('resource-insertion', self.target, self.raw, 6, b'', b'resource tin\n')
        at = self.raw.index(b'400')
        self.b = recipe('population-correction', self.target, self.raw, at, b'400', b'1200')

    def selection(self, components=None):
        components = components if components is not None else [self.a, self.b]
        rows = []
        for index, component in enumerate(components):
            name = f'component-{index}.json'
            raw = json.dumps(component, sort_keys=True).encode()
            (self.manifests / name).write_bytes(raw)
            rows.append({'path': name, 'sha256': m.fingerprint(raw)['sha256']})
        raw = json.dumps({'schema': m.SELECTION_SCHEMA, 'components': rows}).encode()
        path = self.manifests / 'selection.json'
        path.write_bytes(raw)
        return path, m.fingerprint(raw)['sha256']

    def build(self, components=None, output=None):
        path, pin = self.selection(components)
        return m.build(self.base, path, pin, output or self.root / 'result')

    def test_disjoint_insertion_and_variable_length_replace_merge_once(self):
        report = self.build()
        result = (self.root / 'result/payload' / self.target).read_bytes()
        self.assertEqual(result, b'first\nresource tin\nabc 1200\nlast\n')
        self.assertEqual((self.base / self.target).read_bytes(), self.raw)
        row = report['targets'][self.target]
        self.assertTrue(row['inverse_restores_baseline'])
        restored, _, _ = m.merge_spans(result, [(m.span(x), 'inverse') for x in row['inverse_spans']])
        self.assertEqual(restored, self.raw)
        self.assertEqual(report['native_tests'], 'UNRUN')
        self.assertEqual(report['native_activation'], 'HELD_NOT_RUNNABLE')
        self.assertFalse(report['prior_native_results_transfer'])

    def test_component_order_does_not_change_payload_or_target_proof(self):
        selection, pin = self.selection()
        first = m.build(self.base, selection, pin, self.root / 'first')
        reordered = json.loads(selection.read_bytes())
        reordered['components'].reverse()
        raw = json.dumps(reordered).encode()
        selection.write_bytes(raw)
        second = m.build(self.base, selection, m.fingerprint(raw)['sha256'], self.root / 'second')
        self.assertEqual(first['targets'], second['targets'])
        self.assertEqual(first['components'], second['components'])

    def test_identical_cross_component_operation_retains_both_provenances(self):
        duplicate = copy.deepcopy(self.a)
        duplicate['id'] = 'same-insertion-other-owner'
        report = self.build([self.a, duplicate])
        operations = report['targets'][self.target]['merged_spans']
        self.assertEqual(len(operations), 1)
        self.assertEqual(operations[0]['components'], ['resource-insertion', 'same-insertion-other-owner'])

    def test_different_same_offset_insertions_rejected_before_output(self):
        other = recipe('different-insert', self.target, self.raw, 6, b'', b'other')
        with self.assertRaisesRegex(ValueError, 'same-offset'):
            self.build([self.a, other])
        self.assertFalse((self.root / 'result').exists())

    def test_insertion_inside_replacement_rejected(self):
        replace = recipe('replace-wide', self.target, self.raw, 5, self.raw[5:10], b'x')
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            self.build([self.a, replace])

    def test_same_offset_insertion_and_replacement_rejected(self):
        replace = recipe('replace-at-insert', self.target, self.raw, 6, b'a', b'x')
        with self.assertRaisesRegex(ValueError, 'same-offset'):
            self.build([self.a, replace])

    def test_adjacent_replacements_and_end_insertion_have_valid_inverse(self):
        before = b'abcdef'
        edits = [((0, b'ab', b'X'), 'one'), ((2, b'cd', b'YYY'), 'two'),
                 ((4, b'', b'!'), 'three')]
        after, _, inverse = m.merge_spans(before, edits)
        self.assertEqual(after, b'XYYY!ef')
        self.assertEqual(m.merge_spans(after, [(m.span(x), 'undo') for x in inverse])[0], before)

    def test_overlapping_replacements_rejected(self):
        first = recipe('first-wide', self.target, self.raw, 2, self.raw[2:8], b'X')
        second = recipe('second-wide', self.target, self.raw, 7, self.raw[7:10], b'Y')
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            self.build([first, second])

    def test_adjacent_deletions_export_a_directly_replayable_inverse(self):
        before = b'abcdef'
        after, _, inverse = m.merge_spans(before, [((0, b'ab', b''), 'one'),
                                                  ((2, b'cd', b''), 'two'),
                                                  ((4, b'e', b'X'), 'three')])
        self.assertEqual(after, b'Xf')
        self.assertEqual(len(inverse), 1)
        self.assertEqual(m.merge_spans(after, [(m.span(x), 'undo') for x in inverse])[0], before)

    def test_cancelling_disjoint_operations_export_empty_replayable_inverse(self):
        before = b'ab'
        after, _, inverse = m.merge_spans(before, [((0, b'a', b''), 'delete'),
                                                  ((1, b'', b'a'), 'insert')])
        self.assertEqual(after, before)
        self.assertEqual(inverse, [])
        self.assertEqual(m.merge_spans(after, [(m.span(x), 'undo') for x in inverse])[0], before)

    def test_wrong_individual_after_pin_rejected(self):
        self.a['targets'][0]['after']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'postimage'):
            self.build()

    def test_wrong_old_bytes_rejected(self):
        self.b['targets'][0]['spans'][0]['old_hex'] = b'500'.hex()
        with self.assertRaisesRegex(ValueError, 'preimage'):
            self.build()

    def test_changed_baseline_size_or_hash_rejected(self):
        (self.base / self.target).write_bytes(self.raw + b'changed')
        with self.assertRaisesRegex(ValueError, 'Baseline size/hash'):
            self.build()

    def test_components_must_bind_same_baseline(self):
        self.b['targets'][0]['before']['bytes'] += 1
        with self.assertRaisesRegex(ValueError, 'one baseline|Baseline size/hash'):
            self.build()

    def test_duplicate_component_id_rejected(self):
        self.b['id'] = self.a['id']
        with self.assertRaisesRegex(ValueError, 'component ID'):
            self.build()

    def test_direct_compose_rejects_duplicate_ids_and_wrong_schema(self):
        duplicate = copy.deepcopy(self.a)
        with self.assertRaisesRegex(ValueError, 'component ID'):
            m.compose(self.base, [(self.a, {}), (duplicate, {})])
        duplicate['schema'] = 'wrong'
        with self.assertRaisesRegex(ValueError, 'component ID'):
            m.compose(self.base, [(duplicate, {})])

    def test_duplicate_target_inside_component_rejected(self):
        self.a['targets'].append(copy.deepcopy(self.a['targets'][0]))
        with self.assertRaisesRegex(ValueError, 'Duplicate target'):
            self.build()

    def test_case_alias_across_components_rejected(self):
        self.b['targets'][0]['path'] = 'DATA/scenario.txt'
        with self.assertRaisesRegex(ValueError, 'Case-aliased'):
            self.build()

    def test_duplicate_span_inside_component_rejected(self):
        self.a['targets'][0]['spans'] *= 2
        with self.assertRaisesRegex(ValueError, 'Duplicate span'):
            self.build()

    def test_unsafe_paths_rejected(self):
        for name in ('../bad', '/absolute', 'C:/absolute', 'data\\file', 'data//file',
                     'data/./file', 'data/../file', 'data/CON.txt', 'data/thing.', '.git/config', '.GIT/config'):
            with self.subTest(path=name), self.assertRaises(ValueError):
                m.relative_path(name)

    def test_file_directory_target_collision_rejected(self):
        second = recipe('nested-target', self.target + '/child', b'', 0, b'', b'new')
        second['targets'][0]['before'] = None
        with self.assertRaisesRegex(ValueError, 'file/directory collision|nondirectory baseline parent'):
            self.build([self.a, second])

    def test_case_aliased_new_file_directory_target_collision_rejected(self):
        first = recipe('new-parent', 'data/a', b'', 0, b'', b'a')
        second = recipe('new-child', 'DATA/A/b', b'', 0, b'', b'b')
        first['targets'][0]['before'] = second['targets'][0]['before'] = None
        with self.assertRaisesRegex(ValueError, 'file/directory collision'):
            self.build([first, second])

    def test_new_target_under_existing_baseline_file_rejected(self):
        added = recipe('impossible-child', self.target + '/child', b'', 0, b'', b'child')
        added['targets'][0]['before'] = None
        with self.assertRaisesRegex(ValueError, 'nondirectory baseline parent'):
            self.build([added])

    def test_missing_base_target_requires_explicit_absence(self):
        self.a['targets'][0]['path'] = 'missing.txt'
        with self.assertRaisesRegex(ValueError, 'absent'):
            self.build([self.a])

    def test_absent_new_target_is_reversible_and_existing_new_target_rejected(self):
        addition = recipe('new-file', 'new.txt', b'', 0, b'', b'new bytes')
        addition['targets'][0]['before'] = None
        report = self.build([addition])
        self.assertTrue(report['targets']['new.txt']['inverse_restores_absence'])
        (self.base / 'new.txt').write_bytes(b'')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.build([addition], self.root / 'other-result')

    def test_lfs_base_and_postimage_rejected(self):
        pointer = b'version https://git-lfs.github.com/spec/v1\noid sha256:x\n'
        (self.base / self.target).write_bytes(pointer)
        bad = recipe('pointer-base', self.target, pointer, len(pointer), b'', b'new')
        with self.assertRaisesRegex(ValueError, 'LFS pointer'):
            self.build([bad])
        (self.base / self.target).write_bytes(self.raw)
        bad = recipe('pointer-output', self.target, self.raw, 0, self.raw, pointer)
        with self.assertRaisesRegex(ValueError, 'LFS pointer'):
            self.build([bad])

    def test_selection_and_component_hash_drift_rejected(self):
        path, pin = self.selection()
        with self.assertRaisesRegex(ValueError, 'Selection manifest hash'):
            m.build(self.base, path, '0' * 64, self.root / 'result')
        component = self.manifests / 'component-0.json'
        component.write_bytes(component.read_bytes() + b' ')
        with self.assertRaisesRegex(ValueError, 'Component manifest hash'):
            m.build(self.base, path, pin, self.root / 'result')

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON'):
            m.parse_json(b'{"schema":1,"schema":2}')

    def test_bool_offset_and_uppercase_hex_rejected(self):
        for changed in ({'offset': True, 'old_hex': '', 'new_hex': '61'},
                        {'offset': 0, 'old_hex': '', 'new_hex': 'FF'}):
            with self.assertRaises(ValueError):
                m.span(changed)

    def test_existing_output_rejected_and_not_reused(self):
        output = self.root / 'result'
        output.mkdir()
        (output / 'important').write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, 'nonexistent'):
            self.build(output=output)
        self.assertEqual((output / 'important').read_bytes(), b'keep')

    def test_source_provider_tool_and_game_output_refused(self):
        path, pin = self.selection()
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            m.build(self.base, path, pin, self.base / 'new')
        provider = self.root / 'provider'
        provider.mkdir()
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            m.build(self.base, path, pin, provider / 'new', [provider])
        game = self.root / 'game'
        (game / 'mods').mkdir(parents=True)
        (game / 'M2EX.exe').write_bytes(b'fixture, never executed')
        with self.assertRaisesRegex(ValueError, 'game installation'):
            m.build(self.base, path, pin, game / 'mods/new')
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            m.build(self.base, path, pin, TOOL.parent.parent / 'new')

    def test_symlink_source_rejected_where_supported(self):
        outside = self.root / 'outside'
        outside.write_bytes(self.raw)
        link = self.base / 'linked'
        try:
            link.symlink_to(outside)
        except OSError as error:
            self.skipTest('Symlink fixture privilege unavailable: ' + str(error))
        item = copy.deepcopy(self.a)
        item['targets'][0]['path'] = 'linked'
        with self.assertRaisesRegex(ValueError, 'Symlink/reparse'):
            self.build([item])

    def _write_fault(self, suffix, transform):
        original = Path.open
        class Faulty:
            def __init__(self, stream): self.stream = stream
            def __enter__(self): self.stream.__enter__(); return self
            def __exit__(self, *args): return self.stream.__exit__(*args)
            def write(self, raw): self.stream.write(transform(raw)); return len(raw)
        def patched(path, mode='r', *args, **kwargs):
            stream = original(path, mode, *args, **kwargs)
            return Faulty(stream) if mode == 'xb' and str(path).endswith(suffix) else stream
        return mock.patch.object(Path, 'open', patched)

    def test_payload_truncation_preserves_partial_without_success_receipt(self):
        with self._write_fault('scenario.txt', lambda raw: raw[:-1]):
            with self.assertRaisesRegex(ValueError, 'readback'):
                self.build()
        output = self.root / 'result'
        self.assertTrue((output / 'payload' / self.target).exists())
        self.assertFalse((output / m.RECEIPT).exists())

    def test_same_size_payload_corruption_is_rejected(self):
        with self._write_fault('scenario.txt', lambda raw: b'!' + raw[1:]):
            with self.assertRaisesRegex(ValueError, 'readback'):
                self.build()
        self.assertFalse((self.root / 'result' / m.RECEIPT).exists())

    def test_pending_receipt_truncation_is_rejected(self):
        with self._write_fault(m.RECEIPT + '.pending', lambda raw: raw[:-1]):
            with self.assertRaisesRegex(ValueError, 'readback'):
                self.build()
        self.assertTrue((self.root / 'result' / (m.RECEIPT + '.pending')).exists())
        self.assertFalse((self.root / 'result' / m.RECEIPT).exists())

    def test_damage_after_publication_removes_success_name(self):
        original = Path.rename
        def damaged(path, target):
            result = original(path, target)
            if Path(target).name == m.RECEIPT:
                (self.root / 'result/payload' / self.target).write_bytes(b'broken')
            return result
        with mock.patch.object(Path, 'rename', damaged):
            with self.assertRaisesRegex(ValueError, 'readback'):
                self.build()
        self.assertFalse((self.root / 'result' / m.RECEIPT).exists())
        self.assertTrue((self.root / 'result' / ('FAILED-' + m.RECEIPT)).exists())

    def test_valid_json_receipt_corruption_after_publication_is_rejected(self):
        original = Path.rename
        def damaged(path, target):
            result = original(path, target)
            if Path(target).name == m.RECEIPT:
                Path(target).write_bytes(b'{"status":"unverified"}\n')
            return result
        with mock.patch.object(Path, 'rename', damaged):
            with self.assertRaisesRegex(ValueError, 'Published receipt readback'):
                self.build()
        self.assertFalse((self.root / 'result' / m.RECEIPT).exists())
        self.assertTrue((self.root / 'result' / ('FAILED-' + m.RECEIPT)).exists())

    def test_base_drift_after_publication_removes_success_name(self):
        original = Path.rename
        def changed(path, target):
            result = original(path, target)
            if Path(target).name == m.RECEIPT:
                (self.base / self.target).write_bytes(b'changed')
            return result
        with mock.patch.object(Path, 'rename', changed):
            with self.assertRaisesRegex(ValueError, 'Base target changed'):
                self.build()
        self.assertFalse((self.root / 'result' / m.RECEIPT).exists())

    def test_cli_rejects_wrong_pin_before_output(self):
        selection, _ = self.selection()
        output = self.root / 'cli-output'
        proc = subprocess.run([sys.executable, '-I', '-S', '-B', str(TOOL),
                               '--base-root', str(self.base), '--selection', str(selection),
                               '--selection-sha256', '0' * 64, '--output-new', str(output)],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(output.exists())

    def test_cli_success_is_explicitly_not_runtime_qualification(self):
        selection, pin = self.selection()
        proc = subprocess.run([sys.executable, '-I', '-S', '-B', str(TOOL),
                               '--base-root', str(self.base), '--selection', str(selection),
                               '--selection-sha256', pin, '--output-new', str(self.root / 'cli-output')],
                              capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        summary = json.loads(proc.stdout)
        self.assertEqual(summary['native_tests'], 'UNRUN')
        self.assertEqual(summary['native_activation'], 'HELD_NOT_RUNNABLE')


class ResourcePilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = os.environ.get('DLVA_RESOURCE_PILOT_FIXTURE')
        if not fixture:
            raise unittest.SkipTest('Explicit real resource-pilot fixture is not configured')
        cls.fixture = json.loads(Path(fixture).read_text(encoding='utf-8'))

    def test_real_resource_import_and_exact_individual_replay(self):
        receipt = Path(self.fixture['receipt']).read_bytes()
        component = m.import_resource_receipt(receipt, self.fixture['receipt_sha256'])
        payload, report = m.compose(Path(self.fixture['base']), [(component, {'id': component['id']})])
        target = component['targets'][0]['path']
        self.assertEqual(m.fingerprint(payload[target])['sha256'],
                         'e19b76ed06dbf7f200ff9b682dd372bab98f7612b14d4de50e481bba98973497')
        self.assertEqual(payload[target], Path(self.fixture['postimage']).read_bytes())
        self.assertTrue(report['targets'][target]['inverse_restores_baseline'])

    def test_real_source_resource_merge_with_synthetic_disjoint_population_fixture(self):
        receipt = Path(self.fixture['receipt']).read_bytes()
        resource = m.import_resource_receipt(receipt, self.fixture['receipt_sha256'])
        target = resource['targets'][0]['path']
        before = (Path(self.fixture['base']) / target).read_bytes()
        import re
        match = re.search(rb'population[ \t]+(400)\b', before)
        self.assertIsNotNone(match)
        # Test-only change: not a proposed campaign balance correction.
        synthetic = recipe('synthetic-population-fixture-only', target, before, match.start(1), b'400', b'401')
        payload, report = m.compose(Path(self.fixture['base']),
            [(resource, {'id': resource['id']}), (synthetic, {'id': synthetic['id']})])
        expected = Path(self.fixture['postimage']).read_bytes()
        insertion_len = len(bytes.fromhex(resource['targets'][0]['spans'][0]['new_hex']))
        shifted = match.start(1) + insertion_len
        self.assertEqual(payload[target], expected[:shifted] + b'401' + expected[shifted + 3:])
        self.assertEqual((Path(self.fixture['base']) / target).read_bytes(), before)
        self.assertTrue(report['targets'][target]['inverse_restores_baseline'])

    def test_resource_receipt_pin_and_scope_rejections(self):
        receipt = Path(self.fixture['receipt']).read_bytes()
        with self.assertRaisesRegex(ValueError, 'hash differs'):
            m.import_resource_receipt(receipt, '0' * 64)
        changed = json.loads(receipt)
        changed['native_changed_files'].append('unreviewed.txt')
        raw = json.dumps(changed).encode()
        with self.assertRaisesRegex(ValueError, 'target scope'):
            m.import_resource_receipt(raw, m.fingerprint(raw)['sha256'])


if __name__ == '__main__':
    unittest.main()
