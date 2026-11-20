"""Cycle 11 adversarial controls using only the pinned synthetic fixtures."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


gate = module('height_receipt_gate_v2', HERE / 'gate.py')
v1 = gate.load_checker()
old = module('height_receipt_fixture', gate.V1_PATH.with_name('test_checker.py'))
refs = v1.load_references()


def check(plan, capture, review, synthetic=True):
    old.bind(capture, review)
    return gate.assess(v1, refs, plan, old.LEGACY.sha(old.as_json(plan)), capture,
                       old.LEGACY.sha(old.as_json(capture)), review, synthetic)


def command(folder, data, entry, synthetic=False):
    args = [sys.executable, '-I', '-S', '-B', str(entry)]
    if synthetic:
        args.append('--synthetic')
    for name, doc in zip(('map', 'capture', 'review'), data):
        f = folder / (name + '.json')
        body = old.as_json(doc)
        f.write_bytes(body)
        args += ['--map-sites' if name == 'map' else '--' + name, str(f),
                 '--' + name + '-sha256', old.LEGACY.sha(body)]
    run = subprocess.run(args, capture_output=True, check=False, timeout=10)
    if run.stderr:
        raise AssertionError(run.stderr)
    return run.returncode, json.loads(run.stdout)


def relabel(capture, review):
    capture['kind'] = 'INDEPENDENT_NATIVE_CAPTURE'
    review['review_status'] = 'INDEPENDENTLY_REVIEWED'
    old.bind(capture, review)


def repack(capture, review):
    for run in (*capture['runs'], *review['repeats']):
        for site, raw in run['samples'].items():
            sample = old.LEGACY.float_bits(raw, v1.FORMAT64)
            run['samples'][site] = old.bits(round(float(sample), 3))
    old.bind(capture, review)


class AdversarialTests(unittest.TestCase):
    def test_both_relabels_and_resealed_digests_cannot_qualify_native(self):
        plan, capture, review = old.fixture()
        relabel(capture, review)
        with TemporaryDirectory() as scratch:
            data = plan, capture, review
            code, result = command(Path(scratch), data, gate.V1_PATH)
            self.assertEqual((code, result['status']), (0, 'SUPPLIED_CAPTURE_DISCRIMINATED'))

            code, result = command(Path(scratch), data, HERE / 'gate.py')
            self.assertEqual((code, result['status']), (2, 'HOLD'))
            self.assertEqual(result['reason'], 'NATIVE_MEASUREMENT_METHOD_UNQUALIFIED')
            self.assertEqual(result['native'], 'NOT_RUN')
            self.assertFalse(result['execution_authorized'])

            code, result = command(Path(scratch), data, HERE / 'gate.py', synthetic=True)
            self.assertEqual((code, result['reason']), (2, 'CAPTURE_KIND_MISMATCH'))

    def test_packed_rounded_words_are_not_native_provenance(self):
        plan, capture, review = old.fixture()
        repack(capture, review)
        synthetic = check(plan, capture, review)
        self.assertEqual(synthetic['status'], 'SYNTHETIC_DISCRIMINATED')
        self.assertEqual(synthetic['native'], 'NOT_RUN')
        relabel(capture, review)
        self.assertEqual(old.judge(plan, capture, review, synthetic=False)['status'],
                         'SUPPLIED_CAPTURE_DISCRIMINATED')
        with self.assertRaisesRegex(ValueError, 'NATIVE_MEASUREMENT_METHOD_UNQUALIFIED'):
            check(plan, capture, review, synthetic=False)

    def test_swap_with_valid_seals_still_refuses_wrong_run_order(self):
        plan, capture, review = old.fixture()
        capture['runs'].reverse()
        review['repeats'].reverse()
        with self.assertRaisesRegex(ValueError, 'EXPECTED_COLD_A1_C_A2_ORDER'):
            check(plan, capture, review)

    def test_same_field_reuse_fails_and_cross_field_reuse_now_fails(self):
        for cross_field in (False, True):
            with self.subTest(cross_field=cross_field):
                plan, capture, review = old.fixture()
                a1, _, a2 = capture['runs']
                self.assertEqual(a1['samples'], a2['samples'])
                if cross_field:
                    a2['trace_sha256'] = a1['process_sha256']
                    a2['process_sha256'] = a1['trace_sha256']
                    old.bind(capture, review)
                    self.assertEqual(old.judge(plan, capture, review)['status'], 'SYNTHETIC_DISCRIMINATED')
                else:
                    a2['trace_sha256'] = a1['trace_sha256']
                expected = 'CROSS_PHASE_EVIDENCE_REUSED' if cross_field else 'RUN_CAPTURE_REUSED'
                with self.assertRaisesRegex(ValueError, expected):
                    check(plan, capture, review)

    def test_cache_body_can_match_but_cache_evidence_cannot_cross_phases(self):
        plan, capture, review = old.fixture()
        shared_cache = old.dig('synthetic deterministic cache bytes')
        for run in capture['runs']:
            run['cache'].update(status='FRESH_CLOSED_GUEST_CACHE', body_sha256=shared_cache)
        self.assertEqual(check(plan, capture, review)['status'], 'SYNTHETIC_DISCRIMINATED')
        capture['runs'][2]['cache']['route_receipt_sha256'] = capture['runs'][0]['active_vm_sha256']
        with self.assertRaisesRegex(ValueError, 'CROSS_PHASE_EVIDENCE_REUSED'):
            check(plan, capture, review)

    def test_a1_a2_equal_samples_independently_sealed_still_pass_both_models(self):
        for model in ('direct_node', 'equal_nine_mean'):
            with self.subTest(model=model):
                plan, capture, review = old.fixture(model)
                self.assertEqual(capture['runs'][0]['samples'], capture['runs'][2]['samples'])
                self.assertEqual(check(plan, capture, review), old.judge(plan, capture, review))

    def test_mixed_sampler_in_one_control_never_yields_a_probe_only_pass(self):
        for all_phases in (False, True):
            with self.subTest(all_phases=all_phases):
                plan, capture, review = old.fixture()
                _, comparator, other_review = old.fixture('equal_nine_mean')
                for i in range(3) if all_phases else (1,):
                    for ours, theirs in ((capture['runs'], comparator['runs']),
                                         (review['repeats'], other_review['repeats'])):
                        ours[i]['samples']['held_high'] = theirs[i]['samples']['held_high']
                expected = 'NO_UNIQUE_JOINT_SAMPLER_FIT' if all_phases else 'NEGATIVE_CONTROL_CHANGED'
                with self.assertRaisesRegex(ValueError, expected):
                    check(plan, capture, review)

    def test_checker_pin_is_checked_before_use(self):
        with TemporaryDirectory() as scratch:
            bad = Path(scratch) / 'checker.py'
            bad.write_text('raise RuntimeError("unexpected execution")\n', encoding='utf-8')
            with patch.object(gate, 'V1_PATH', bad):
                with self.assertRaisesRegex(ValueError, 'CHECKER_V1_BYTES_MISMATCH'):
                    gate.load_checker()


if __name__ == '__main__':
    unittest.main()
