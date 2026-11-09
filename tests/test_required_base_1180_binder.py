import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

TOOL = Path(__file__).resolve().parents[1] / 'tools/bind_required_base_1180.py'
spec = importlib.util.spec_from_file_location('required_base_binder', TOOL)
b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
AUTHORED_CONTEXT = (b'script\r\n\r\nmonitor_event PreFactionTurnStart FactionIsLocal\r\n\r\n'
    b'\tset_event_counter is_the_ai 0\r\n\t\r\nend_monitor\r\n\r\n'
    b'monitor_event PreFactionTurnStart not FactionIsLocal\r\n\r\n'
    b'\tset_event_counter is_the_ai 1\r\n\t\r\nend_monitor   \r\n\r\nend_script\r\n')


class PureTests(unittest.TestCase):
    def test_context_normalization_outer_wait_preserves_bodies_and_exact_inverse(self):
        emitted, ledger = b.normalize_context(AUTHORED_CONTEXT)
        self.assertEqual(len(emitted), 248)
        self.assertEqual(b.sha(emitted), '0cf5d28b995ddb9e62d11459e161c006074488989806919629e05d735eb0756a')
        self.assertEqual(emitted, AUTHORED_CONTEXT[:221] + b'wait_monitors\r\n' + AUTHORED_CONTEXT[221:])
        self.assertEqual(emitted[:221] + emitted[236:], AUTHORED_CONTEXT)
        self.assertEqual(ledger['forward_spans'], [{'offset': 221, 'old_hex': '', 'new_hex': b'wait_monitors\r\n'.hex()}])
        self.assertTrue(ledger['inverse_restores_authored_fragment'])
        self.assertEqual(ledger['lifecycle']['native_lifecycle_after_normalization'], 'UNRUN')

    def test_emitted_context_rejects_wait_inside_between_or_after_monitors(self):
        variants = [AUTHORED_CONTEXT.replace(b'\tset_event_counter', b'wait_monitors\r\n\tset_event_counter', 1),
            AUTHORED_CONTEXT.replace(b'end_monitor\r\n', b'end_monitor\r\nwait_monitors\r\n', 1),
            AUTHORED_CONTEXT + b'wait_monitors\r\n']
        # Equal length and a mocked digest make this a real placement check.
        for raw in variants:
            self.assertEqual(len(raw), 248)
            with self.subTest(raw=raw), mock.patch.object(b, 'sha', return_value=b.EMITTED_CONTEXT_SHA):
                with self.assertRaisesRegex(ValueError, 'One outer wait_monitors'):
                    b.emitted_context_audit(raw)

    def test_context_normalization_rejects_altered_or_already_emitted_fragment(self):
        emitted, _ = b.normalize_context(AUTHORED_CONTEXT)
        for raw in [emitted, AUTHORED_CONTEXT[:-1], AUTHORED_CONTEXT.replace(b'is_the_ai 1', b'is_the_ai 0')]:
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'Exact authored233'):
                b.normalize_context(raw)

    def test_line_edits_preserve_binary_bytes_and_original_offsets(self):
        before, after = b'a\r\n\xffold\r\nz\n', b'a\r\n\xffnewer\r\nx\nz\n'
        edits = b.line_spans(before, after)
        chunks, cursor = [], 0
        for edit in edits:
            at = edit['offset']; old = bytes.fromhex(edit['old_hex']); new = bytes.fromhex(edit['new_hex'])
            self.assertEqual(before[at:at + len(old)], old)
            chunks.extend((before[cursor:at], new)); cursor = at + len(old)
        self.assertEqual(b''.join(chunks) + before[cursor:], after)

    def test_wrong_context_is_not_accepted_or_double_wrapped(self):
        for raw in (b'script\nend_script\n', b'script\nscript\nend_script\n',
                    b'script\nset_event_counter new_counter 2\nend_script\n'):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'Exact authored'):
                b.context_audit(raw)

    def test_named_other_counter_writer_is_rejected(self):
        values = {b.EDB: b'set_event_counter is_the_ai 9\n', b.EDCT: b'', b.EDA: b'', b.SCENE: b'',
                  b.SCRIPT: b'set_event_counter is_the_ai 0\nset_event_counter is_the_ai 1\n'}
        with self.assertRaisesRegex(ValueError, 'Another literal counter writer'):
            b.named_counter_inventory(values)

    def test_named_counter_consumers_are_not_mistaken_for_writers(self):
        values = {b.EDB: b'; set_event_counter is_the_ai 8\nrequires event_counter is_the_ai 0\n',
                  b.EDCT: b'', b.EDA: b'', b.SCENE: b'',
                  b.SCRIPT: b'set_event_counter is_the_ai 0\nset_event_counter is_the_ai 1\n'}
        report = b.named_counter_inventory(values)
        self.assertEqual(report[b.EDB]['literal_event_counter_references'], 1)
        self.assertEqual(report[b.EDB]['literal_writes'], [])

    def test_existing_loader_rejects_even_with_a_mocked_unit_hash(self):
        with mock.patch.object(b, 'sha', return_value='602170967759d3e269d06ba1bbc77b0d5b288d74cd1b82e5ddf0e477a57cabdf'):
            with self.assertRaisesRegex(ValueError, 'Existing script loader'):
                b.append_loader(b'timescale 0.50\nscript\ncampaign_script.txt\n')


class RealNamedInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get('DLVA_REQUIRED_BASE_BINDER_FIXTURE')
        if not value:
            raise unittest.SkipTest('Explicit C-only named-input fixture is not configured')
        cls.fixture = json.loads(Path(value).read_text(encoding='utf-8'))
        cls.m, _, _ = b.load_tool(cls.fixture['merge_tool'], b.MERGER_SHA, 'test_verified_merge')
        cls.rebase, _, _ = b.load_tool(cls.fixture['rebase_tool'], b.REBASE_SHA, 'test_verified_rebase')

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-required-base-binder-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo, self.image, self.layer = (Path(self.fixture[key]) for key in ('repo', 'image', 'layer'))
        self.evidence = Path(self.fixture['evidence'])
        self.output = self.root / 'new-binding'

    def run_build(self):
        return b.build(self.repo, self.image, self.layer, self.evidence, self.output,
                       self.fixture['merge_tool'], self.fixture['rebase_tool'])

    def copy_layer(self):
        target = self.root / 'layer'
        for name in ('BASE-MOD-SYSTEMS-RECEIPT.json', 'native-candidate/' + b.EDCT,
                     'native-candidate/' + b.EDA, b.CONTEXT):
            out = target / name; out.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(self.layer / name, out)
        self.layer = target

    def copy_named_image(self):
        target = self.root / 'image'
        for name in ('BUILD-RECEIPT.json', b.EDCT, b.EDA, b.EDB, 'data/text/export_ancillaries.txt',
                     'data/text/export_VnVs.txt', b.SCENE):
            out = target / name; out.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(self.image / name, out)
        self.image = target

    def test_actual_binding_has_split_targets_48_programs_and_explicit_holds(self):
        result = self.run_build()
        self.assertEqual(result['required_programs_preserved'], 48)
        core = json.loads((self.output / b.CORE_COMPONENT_NAME).read_bytes())
        context = json.loads((self.output / b.CONTEXT_COMPONENT_NAME).read_bytes())
        self.assertEqual([row['path'] for row in core['targets']], [b.EDCT])
        self.assertEqual([row['path'] for row in context['targets']], [b.SCENE, b.SCRIPT])
        self.assertEqual(core['targets'][0]['after']['sha256'], self.rebase.RESULT_SHA)
        report = json.loads((self.output / b.RECEIPT_NAME).read_bytes())
        self.assertEqual(len(report['required_programs_preserved']), 48)
        self.assertEqual(report['context_writer']['logical_writers'], 1)
        self.assertEqual(report['named_consumer_inventory'][b.EDB]['literal_event_counter_references'], 35)
        self.assertEqual(report['native_tests'], 'UNRUN')
        self.assertEqual(report['physical_title_asset_verification'], 'HELD_ACCESS_DENIED_NOT_RETRIED')
        self.assertEqual(report['implicit_base_loading'], 'UNCLAIMED')
        self.assertFalse(report['core_has_player_toggles'])

    def test_split_component_replay_and_inverse_are_exact(self):
        self.run_build()
        for filename in (b.CORE_COMPONENT_NAME, b.CONTEXT_COMPONENT_NAME):
            raw = (self.output / filename).read_bytes(); component = json.loads(raw)
            payload, proof = self.m.compose(self.image, [(component, {'id': component['id'], **self.m.fingerprint(raw)})])
            for name, emitted in payload.items():
                self.assertEqual(emitted, (self.output / 'payload' / name).read_bytes())
                row = proof['targets'][name]
                restored = self.m.merge_spans(emitted, [(self.m.span(edit), 'inverse') for edit in row['inverse_spans']])[0]
                self.assertEqual(restored, b'' if row['before'] is None else (self.image / name).read_bytes())
                self.assertTrue(row['inverse_restores_baseline'])

    def test_scene_has_only_one_disjoint_eof_loader_and_clock_unchanged(self):
        self.run_build()
        old = (self.image / b.SCENE).read_bytes(); new = (self.output / 'payload' / b.SCENE).read_bytes()
        self.assertEqual(len(old), 333089)
        self.assertEqual(new[:len(old)], old)
        self.assertEqual(new[len(old):], b'\nscript\ncampaign_script.txt\n')
        self.assertEqual(b.sha(new), '9967f3f58300626f15a93496973192076c686606e8745bfd3293e3e540db8e87')
        authored = (self.layer / b.CONTEXT).read_bytes()
        self.assertEqual(authored, AUTHORED_CONTEXT)
        self.assertEqual((self.output / 'payload' / b.SCRIPT).read_bytes(), b.normalize_context(authored)[0])
        self.assertEqual(len((self.output / 'payload' / b.SCRIPT).read_bytes()), 248)

    def test_actual_receipt_distinguishes_immutable_input_and_normalized_output(self):
        before = (self.layer / b.CONTEXT).read_bytes(); self.run_build()
        report = json.loads((self.output / b.RECEIPT_NAME).read_bytes())
        ledger = report['context_normalization']
        self.assertEqual(ledger['authored_fragment'], self.m.fingerprint(before))
        self.assertEqual(ledger['emitted_fragment'], self.m.fingerprint((self.output / 'payload' / b.SCRIPT).read_bytes()))
        self.assertEqual(ledger['authored_fragment']['sha256'], 'e1e854e593fc86aabd5d4a5e00684d2822fc85f160959c509c82866a5a969246')
        self.assertEqual(ledger['emitted_fragment']['sha256'], b.EMITTED_CONTEXT_SHA)
        self.assertEqual(ledger['lifecycle']['outer_wait_monitors'], 1)
        self.assertEqual(report['source_inputs'][str(self.layer / b.CONTEXT)], self.m.fingerprint(before))
        self.assertEqual((self.layer / b.CONTEXT).read_bytes(), before)
        self.assertTrue(ledger['inverse_restores_authored_fragment'])

    def test_layer_three_payloads_are_individually_bound(self):
        self.copy_layer()
        for name in ('native-candidate/' + b.EDCT, 'native-candidate/' + b.EDA, b.CONTEXT):
            path = self.layer / name; original = path.read_bytes(); path.write_bytes(original + b'X')
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'Authored layer file differs'):
                self.run_build()
            self.assertFalse(self.output.exists()); path.write_bytes(original)

    def test_required_layer_receipt_and_no_toggle_contract_are_not_replaceable(self):
        raw = (self.layer / 'BASE-MOD-SYSTEMS-RECEIPT.json').read_bytes()
        receipt = json.loads(raw)
        for kind in ('toggle', 'missing-group', 'native-on'):
            changed = copy.deepcopy(receipt)
            if kind == 'toggle': changed['core_has_player_toggles'] = True
            elif kind == 'missing-group': changed['core_features'].pop()
            else: changed['native_activation'] = True
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.rebase.read_receipt(b.serialize(changed))

    def test_named_retained_dependency_drift_is_rejected(self):
        self.copy_named_image(); path = self.image / b.EDB
        path.write_bytes(path.read_bytes() + b'changed')
        with self.assertRaisesRegex(ValueError, 'Named source image file differs'):
            self.run_build()
        self.assertFalse(self.output.exists())

    def test_existing_script_is_preserved_and_rejects_binding(self):
        self.copy_named_image(); path = self.image / b.SCRIPT; path.write_bytes(b'user-owned script')
        with self.assertRaisesRegex(ValueError, 'must be absent'):
            self.run_build()
        self.assertEqual(path.read_bytes(), b'user-owned script')
        self.assertFalse(self.output.exists())

    def test_loader_evidence_drift_is_rejected_before_output(self):
        evidence = self.root / 'evidence'; evidence.mkdir()
        self.evidence = evidence / 'LOADER.json'; self.evidence.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'Frozen native loader evidence differs'):
            self.run_build()
        self.assertFalse(self.output.exists())

    def test_output_reuse_and_known_game_ancestry_are_refused(self):
        self.output.mkdir(); (self.output / 'user-file').write_bytes(b'keep')
        with self.assertRaisesRegex(ValueError, 'nonexistent'):
            self.run_build()
        self.assertEqual((self.output / 'user-file').read_bytes(), b'keep')
        game = self.root / 'game'; (game / 'mods').mkdir(parents=True)
        (game / 'M2EX.exe').write_bytes(b'fixture sentinel, never executed'); self.output = game / 'mods/new'
        with self.assertRaisesRegex(ValueError, 'game installation'):
            self.run_build()
        self.assertFalse(self.output.exists())

    def _write_fault(self, match, transform):
        original = Path.open
        class Fault:
            def __init__(self, stream): self.stream = stream
            def __enter__(self): self.stream.__enter__(); return self
            def __exit__(self, *args): return self.stream.__exit__(*args)
            def write(self, raw): self.stream.write(transform(raw)); return len(raw)
        def patched(path, mode='r', *args, **kwargs):
            stream = original(path, mode, *args, **kwargs)
            return Fault(stream) if mode == 'xb' and match(path) else stream
        return mock.patch.object(Path, 'open', patched)

    def test_component_truncation_retains_partial_without_success(self):
        with self._write_fault(lambda path: path.name == b.CONTEXT_COMPONENT_NAME, lambda raw: raw[:-1]):
            with self.assertRaisesRegex(ValueError, 'readback'):
                self.run_build()
        self.assertTrue((self.output / b.CONTEXT_COMPONENT_NAME).exists())
        self.assertFalse((self.output / b.RECEIPT_NAME).exists())

    def test_pending_receipt_corruption_cannot_leave_success(self):
        with self._write_fault(lambda path: path.name == b.RECEIPT_NAME + '.pending', lambda raw: b'{}'):
            with self.assertRaisesRegex(ValueError, 'readback'):
                self.run_build()
        self.assertFalse((self.output / b.RECEIPT_NAME).exists())

    def test_postpublication_script_damage_quarantines_success_receipt(self):
        original = Path.rename
        def changed(path, target):
            result = original(path, target)
            if Path(target).name == b.RECEIPT_NAME:
                (self.output / 'payload' / b.SCRIPT).write_bytes(b'changed')
            return result
        with mock.patch.object(Path, 'rename', changed):
            with self.assertRaisesRegex(ValueError, 'readback'):
                self.run_build()
        self.assertFalse((self.output / b.RECEIPT_NAME).exists())
        self.assertTrue((self.output / ('FAILED-' + b.RECEIPT_NAME)).exists())

    def test_changed_helper_cannot_execute(self):
        changed = self.root / 'helper.py'; changed.write_bytes(b'raise AssertionError("must not execute")')
        with self.assertRaisesRegex(ValueError, 'helper hash differs'):
            b.load_tool(changed, b.REBASE_SHA, 'bad_helper')

    def test_cli_wrong_image_receipt_is_early_refusal(self):
        image = self.root / 'wrong-image'; image.mkdir(); (image / 'BUILD-RECEIPT.json').write_bytes(b'{}')
        command = [sys.executable, '-I', '-S', '-B', str(TOOL), '--repo-root', str(self.repo),
            '--source-image', str(image), '--required-layer', str(self.layer),
            '--loader-evidence', str(self.evidence), '--output-new', str(self.output),
            '--merge-tool', self.fixture['merge_tool'], '--rebase-tool', self.fixture['rebase_tool']]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn('Exact admitted f684', result.stderr)
        self.assertFalse(self.output.exists())


if __name__ == '__main__': unittest.main()
