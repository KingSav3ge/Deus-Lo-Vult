"""Synthetic/source-only checks; no native run or filled evidence evaluation."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import check_card as card

HERE = Path(__file__).resolve().parent
SOURCE = Path(os.environ['DLVA_SYSTEMS_SOURCE_ROOT']).absolute()
BLANK = card.parse((HERE / 'CARD.json').read_bytes())


class SourceCardTests(unittest.TestCase):
    def reject(self, edit):
        value = copy.deepcopy(BLANK)
        edit(value)
        with self.assertRaises(ValueError):
            card.check(value)

    def test_blank_is_not_a_native_result(self):
        result = card.check(BLANK)
        self.assertEqual((result['capabilities'], result['manual_saves_required']), (5, 1))
        self.assertEqual(result['native_result'], 'NOT_RUN')
        self.assertEqual(result['native_steps_executed'], 0)
        self.assertFalse(result['filled_receipt_evaluated'])
        self.assertFalse(result['source_or_save_files_written'])

    def test_exact_source_pins_read_only(self):
        paths = [SOURCE / p for p in BLANK['source_inputs']]
        before = {str(p): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths}
        self.assertEqual(card.check(BLANK, SOURCE)['source_inputs_checked'], 14)
        self.assertEqual(before, {str(p): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths})

    def test_reference_cannot_be_another_candidate(self):
        for key in ('commit', 'tree', 'branch'):
            with self.subTest(key=key):
                self.reject(lambda v: v['source_reference'].update({key: 'other'}))

    def test_no_execution_acceptance_or_inherited_pass(self):
        for edit in [lambda v: v.update(native_result='PASS'),
                     lambda v: v.update(executes_native_actions=True),
                     lambda v: v.update(accepts_native_evidence=True),
                     lambda v: v['steps'][0].update(outcome='OBSERVED_PASS')]:
            self.reject(edit)

    def test_five_steps_cannot_expand_or_reorder(self):
        self.reject(lambda v: v['steps'].append(copy.deepcopy(v['steps'][2])))
        self.reject(lambda v: v['steps'].reverse())
        self.reject(lambda v: v['steps'][4].update(id='reload_S1'))
        self.reject(lambda v: v['steps'].pop())

    def test_one_named_save_no_optional_S1_requirement(self):
        self.reject(lambda v: v['requested_save'].update(manual_saves_required=2))
        self.reject(lambda v: v['requested_save'].update(manual_saves_required=True))
        self.reject(lambda v: v['requested_save'].update(additional_post_turn_save_required=True))
        self.reject(lambda v: v['requested_save'].update(save_stage='after_end_turn'))

    def test_restore_saved_state_not_unsaved_post_turn(self):
        self.reject(lambda v: v['requested_save'].update(restoration_target='post_turn_state'))
        self.assertEqual(BLANK['requested_save']['restoration_target'], 'saved_pre_turn_state')

    def test_filled_process_or_save_record_is_not_blank(self):
        self.reject(lambda v: v['same_build'].update(first_process_ref='synthetic PID/time'))
        self.reject(lambda v: v['requested_save'].update(name='SYNTHETIC_NOT_A_SAVE'))
        self.reject(lambda v: v['requested_save'].update(loaded_state_ref='synthetic'))
        self.reject(lambda v: v['steps'][4].update(evidence_refs=['synthetic']))

    def test_distinct_tables_cannot_be_swapped_or_extended(self):
        a, b = tuple(card.TARGETS)
        self.reject(lambda v: v['runtime']['targets'].update({a: copy.deepcopy(card.TARGETS[b])}))
        self.reject(lambda v: v['runtime']['targets'].update({'data/other.txt': copy.deepcopy(card.TARGETS[a])}))
        self.reject(lambda v: v['runtime']['targets'][a]['after'].update(sha256='0' * 64))

    def test_only_exact_Wasteland_atom_and_scope(self):
        self.reject(lambda v: v['runtime'].update(append_bytes_each=44))
        self.reject(lambda v: v['runtime'].update(append_sha256='0' * 64))
        self.reject(lambda v: v['runtime'].update(net_bytes=86))
        self.reject(lambda v: v['runtime'].update(other_native_changes=True))

    def test_current_clock_not_April_or_four_turn_claim(self):
        self.reject(lambda v: v['clock'].update(start_date='1180-04-14'))
        self.reject(lambda v: v['clock'].update(timescale='0.25'))
        self.reject(lambda v: v['clock'].update(april_preview_selected=True))
        self.reject(lambda v: v['clock'].update(native_turn_rate_qualified=True))
        self.reject(lambda v: v['clock'].update(native_turn_rate_qualified=0))

    def test_no_blanket_warning_waiver(self):
        self.reject(lambda v: v['warnings'].update(current_findings=['old warning means pass']))
        self.reject(lambda v: v['warnings'].update(same_run_nonblocking_policy_ref='old policy'))

    def test_no_protection_or_normal_exit_claim_filled(self):
        self.reject(lambda v: v['protections'].update(after_ref='synthetic observed'))
        self.reject(lambda v: v['normal_exit'].update(final_exit_and_termination_ref='synthetic observed'))

    def test_input_set_pin_and_unknown_fields_refuse(self):
        key = next(iter(BLANK['source_inputs']))
        self.reject(lambda v: v['source_inputs'].pop(key))
        self.reject(lambda v: v['source_inputs'][key].update(sha256='0' * 64))
        self.reject(lambda v: v.update(hidden_operation='launch'))
        self.reject(lambda v: v['same_build'].update(extra='synthetic'))

    def test_missing_or_tampered_source_refuses_without_writes(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError):
                card.check(BLANK, d)
        target = SOURCE / 'integration/alpha09-alpha10-candidate-v1/PLAN.md'
        original = Path.read_bytes
        def read(path):
            raw = original(path)
            return raw + b'\n' if path == target else raw
        with mock.patch.object(Path, 'read_bytes', read):
            with self.assertRaisesRegex(ValueError, 'source body'):
                card.check(BLANK, SOURCE)

    def test_symlink_root_and_input_refuse(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            link = root / 'source'; link.symlink_to(SOURCE, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'regular source root'):
                card.check(BLANK, link)
            first = sorted(BLANK['source_inputs'])[0]
            path = root / 'synthetic' / first; path.parent.mkdir(parents=True)
            path.symlink_to(SOURCE / first)
            with self.assertRaisesRegex(ValueError, 'symlink'):
                card.check(BLANK, root / 'synthetic')

    def test_json_duplicates_nonfinite_and_size_refuse(self):
        for raw in [b'{"schema":1,"schema":2}', b'{"n":NaN}', b' ' * 32769]:
            with self.assertRaises(ValueError):
                card.parse(raw)

    def test_actual_cli_source_only_and_filled_refusal(self):
        command = [sys.executable, '-I', '-S', '-B', str(HERE / 'check_card.py')]
        result = subprocess.run(command + ['--source-root', str(SOURCE)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)['native_result'], 'NOT_RUN')
        with tempfile.TemporaryDirectory() as d:
            value = copy.deepcopy(BLANK); value['steps'][0]['outcome'] = 'OBSERVED_PASS'
            path = Path(d) / 'synthetic-filled.json'; path.write_text(json.dumps(value))
            result = subprocess.run(command + ['--card', str(path)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertEqual(json.loads(result.stdout)['status'], 'REFUSED_SOURCE_CARD')
            self.assertEqual(json.loads(result.stdout)['native_result'], 'NOT_RUN')


if __name__ == '__main__':
    unittest.main()
