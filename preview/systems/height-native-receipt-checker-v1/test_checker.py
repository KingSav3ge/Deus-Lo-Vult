"""Synthetic tests only. No native receipts or runtime access."""

from copy import deepcopy
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('height_receipt_checker', HERE / 'checker.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)
REFS = checker.load_references()
LEGACY, MODELS, CONTRACT, PANEL = REFS


def as_json(obj):
    return (json.dumps(obj, sort_keys=True) + '\n').encode()


def bits(value, width=64):
    return struct.pack('<d' if width == 64 else '<f', float(value)).hex()


def dig(text):
    return LEGACY.sha(text.encode())


def fixture(model='direct_node', error=Fraction(1, 1024), tolerance=Fraction(1, 64),
            route='HUMAN_READ_ONLY_CAPTURE', width=64, gain=Fraction(3, 2)):
    points = checker.panel_sites(PANEL)
    plan = {'schema': 'dlva-stuttgart-map-sites/1', 'base': CONTRACT['base'],
            'points': list(points.values())}
    fmt = f'IEEE754_BINARY{width}_LE'
    receiver = {
        'platform': 'ISOLATED_WINDOWS_STEAM_VM', 'scope': 'OS_ENFORCED_NO_LIVE_ROOTS_OR_CACHE',
        **{key + '_sha256': dig(key) for key in (
            'vm', 'cold_snapshot', 'launch_stack', 'non_hgt_inventory', 'containment_receipt'
        )},
    }
    measured = {'format': fmt, 'units': 'synthetic_height_units',
                'repeat_tolerance_f64_le': bits(tolerance), 'minimum_drop_f64_le': bits(1)}
    capture = {'schema': 'dlva-stuttgart-aca-receipt/1', 'contract_sha256': LEGACY.CONTRACT_SHA256,
               'map_sha256': LEGACY.sha(as_json(plan)), 'kind': 'SYNTHETIC',
               'receiver': receiver, 'measurement': measured, 'runs': []}
    review = {'schema': checker.SCHEMA, 'capture_sha256': None, 'review_status': 'SYNTHETIC_FIXTURE',
              'method': {'route': route, 'source': 'ACTIVE_CAMPAIGN_TERRAIN', 'mode': 'READ_ONLY',
                         'output': 'ORIGINAL_IEEE754_BITS', 'format': fmt, 'units': measured['units'],
                         'qualification_evidence_sha256': dig('synthetic qualification')},
              'calibration': {'absolute_error_f64_le': bits(error),
                              'repeat_tolerance_f64_le': measured['repeat_tolerance_f64_le'],
                              'minimum_drop_f64_le': measured['minimum_drop_f64_le'],
                              'uncertainty_evidence_sha256': dig('synthetic uncertainty')},
              'mapping': {'sites': {site: point['bottom_xy'] for site, point in points.items()},
                          'registration_evidence_sha256': dig('synthetic registration')},
              'repeats': []}
    raw = checker.raw_controls(PANEL, model, MODELS)
    for phase in MODELS.PHASES:
        probe = MODELS.samples(MODELS.C_STENCIL if phase == 'C' else MODELS.A_STENCIL)[model]
        raw['probe'] = (probe, probe)
        samples = {site: bits(45 + gain * ((lo + hi) / 2), width) for site, (lo, hi) in raw.items()}
        run = {
            'phase': phase, 'context_sha256': LEGACY.canonical_pin(receiver),
            'measurement_sha256': None,
            **{key + '_sha256': dig(phase + key) for key in ('process','active_vm','trace','closed_receipt')},
            'engine': {key: CONTRACT['m2ex'][key] for key in ('sha256', 'version')},
            'hgt': dict(CONTRACT['variants']['C' if phase == 'C' else 'A'], path=CONTRACT['selected_hgt']),
            'common_map_sha256': deepcopy(CONTRACT['common_map_sha256']),
            'cold': {'snapshot_sha256': receiver['cold_snapshot_sha256'], 'prior_process': 'CLOSED',
                     'mod_and_fallback_caches': 'ABSENT_BEFORE_LAUNCH',
                     'active_game_vm': 'CAMPAIGN_TERRAIN_MEASURED',
                     'trace_scope': 'GUEST_ONLY_RESOLVED_PROVIDERS', 'writes': 'EXPECTED_GUEST_ONLY'},
            'cache': {'status': 'NO_CACHE_USED_OR_EMITTED', 'body_sha256': None,
                      'route_receipt_sha256': dig(phase + 'cache')},
            'samples': samples,
        }
        capture['runs'].append(run)
        review['repeats'].append({'phase': phase, 'closed_receipt_sha256': run['closed_receipt_sha256'],
                                  'repeat_capture_sha256': dig(phase + 'second independent record'),
                                  'samples': dict(samples)})
    bind(capture, review)
    return plan, capture, review


def bind(capture, review):
    for key in ('method', 'calibration', 'mapping'):
        capture['measurement'][key + '_sha256'] = LEGACY.canonical_pin(review[key])
    for run in capture['runs']:
        run['measurement_sha256'] = LEGACY.canonical_pin(capture['measurement'])
    review['capture_sha256'] = LEGACY.sha(as_json(capture))


def judge(plan, capture, review, synthetic=True):
    return checker.assess(REFS, plan, LEGACY.sha(as_json(plan)), capture,
                          LEGACY.sha(as_json(capture)), review, synthetic)


class TestGate(unittest.TestCase):
    def test_direct_and_mean_pass_with_original_precision(self):
        for model, route, width in (
            ('direct_node', 'HUMAN_READ_ONLY_CAPTURE', 64),
            ('equal_nine_mean', 'ACTIVE_CAMPAIGN_CONSOLE', 32),
        ):
            with self.subTest(model=model):
                result = judge(*fixture(model, route=route, width=width))
                self.assertEqual(result['status'], 'SYNTHETIC_DISCRIMINATED')
                self.assertEqual(result['model'], model)
                self.assertEqual(result['native'], 'NOT_RUN')
                self.assertFalse(result['execution_authorized'])

    def test_corrected_panel_and_exact_sampler_response(self):
        self.assertEqual(
            {site: point['bottom_xy'] for site, point in checker.panel_sites(PANEL).items()},
            {'probe': [5001,2171], 'flat_low': [4989,2181], 'flat_high': [4975,2161],
             'held_low': [5003,2167], 'held_high': [4987,2165], 'adjacent_negative': [5003,2171]},
        )
        for name, column in zip(MODELS.NAMES, ('centre', 'mean9', 'corners')):
            a, c = (MODELS.samples(stencil)[name] for stencil in (MODELS.A_STENCIL, MODELS.C_STENCIL))
            self.assertEqual(a - c, Fraction(PANEL['probe']['expected_source_drop_A_minus_C'][column]))

    def test_neutral_and_reversed_probe_are_held(self):
        with self.assertRaisesRegex(ValueError, 'STUTTGART_DROP_NOT_OBSERVED'):
            judge(*fixture('four_corners_mean'))
        plan, capture, review = fixture()
        for row in (capture['runs'][1], review['repeats'][1]):
            row['samples']['probe'] = bits(1000)
        bind(capture, review)
        with self.assertRaisesRegex(ValueError, 'STUTTGART_DROP_NOT_OBSERVED'):
            judge(plan, capture, review)

    def test_reuse_cannot_masquerade_as_repeat(self):
        for reuse in ('repeat', 'primary', 'capture'):
            plan, capture, review = fixture()
            repeats = review['repeats']
            repeated = {
                'repeat': repeats[0]['repeat_capture_sha256'],
                'primary': capture['runs'][0]['trace_sha256'],
                'capture': review['capture_sha256'],
            }[reuse]
            repeats[1]['repeat_capture_sha256'] = repeated
            with self.subTest(reuse=reuse), self.assertRaisesRegex(ValueError, 'REPEAT_CAPTURE_MISSING_OR_REUSED'):
                judge(plan, capture, review)

    def test_repeat_with_wrong_phase_missing_or_bad_seal(self):
        for field, value, expected in (
            ('phase', 'A2', 'REPEAT_PHASE_OR_CLOSED_RECEIPT_MISMATCH'),
            ('closed_receipt_sha256', 'f'*64, 'REPEAT_PHASE_OR_CLOSED_RECEIPT_MISMATCH'),
            ('samples', {}, 'INCOMPLETE_REPEAT'),
        ):
            plan, capture, review = fixture()
            review['repeats'][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, expected):
                judge(plan, capture, review)

    def test_repeat_drift_and_disjoint_uncertainty(self):
        plan, capture, review = fixture()
        native = float(LEGACY.float_bits(capture['runs'][0]['samples']['probe'], checker.FORMAT64))
        for delta, expected in ((1, 'REPEAT_DRIFT'), (1/128, 'REPEAT_UNCERTAINTY_DISJOINT')):
            review['repeats'][0]['samples']['probe'] = bits(native + delta)
            with self.subTest(delta=delta), self.assertRaisesRegex(ValueError, expected):
                judge(plan, capture, review)

    def test_repeat_can_reveal_neutral_control_drift(self):
        plan, capture, review = fixture(error=Fraction(1,128))
        site = 'adjacent_negative'
        native = float(LEGACY.float_bits(capture['runs'][0]['samples'][site], checker.FORMAT64))
        review['repeats'][0]['samples'][site] = bits(native - 1/64)
        review['repeats'][1]['samples'][site] = bits(native + 1/64)
        with self.assertRaisesRegex(ValueError, 'NEGATIVE_CONTROL_DRIFT'):
            judge(plan, capture, review)

    def test_excluded_source_rounded_and_scratch(self):
        for field, value in (('source','INPUT_HGT'), ('source','TGA'), ('source','SCRATCH_VM'),
                             ('source','VISUAL_ESTIMATE'), ('output','ROUNDED_DECIMAL'),
                             ('route','UNVERIFIED_MEMORY'), ('mode','WRITABLE')):
            plan, capture, review = fixture()
            review['method'][field] = value
            bind(capture, review)
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'EXCLUDED_OR_UNQUALIFIED'):
                judge(plan, capture, review)

    def test_nonfinite_and_printed_values_refused(self):
        for sample, expected in (('345.67','WRONG_FLOAT_PRECISION'),
                                 (bits(float('inf')),'ZERO_OR_NONFINITE_HEIGHT'),
                                 (bits(-0.0),'ZERO_OR_NONFINITE_HEIGHT')):
            plan, capture, review = fixture()
            review['repeats'][0]['samples']['flat_low'] = sample
            with self.subTest(sample=sample), self.assertRaisesRegex(ValueError, expected):
                judge(plan, capture, review)

    def test_prediction_overlap_and_uncertain_drop_hold(self):
        with self.assertRaisesRegex(ValueError, 'MODEL_PREDICTION_BANDS_TOUCH_OR_OVERLAP'):
            judge(*fixture(error=2))
        with self.assertRaisesRegex(ValueError, 'NEUTRAL_REVERSED_OR_SUBTHRESHOLD_PROBE'):
            judge(*fixture('equal_nine_mean', error=3))

    def test_touching_closed_bands_count_as_overlap(self):
        self.assertTrue(checker.overlaps((0,1),(1,2)))
        self.assertFalse(checker.overlaps((0,1),(2,3)))

    def test_wrong_held_out_sampler_blocks_a_probe_only_match(self):
        plan, capture, review = fixture()
        _, incompatible, repeats = fixture('equal_nine_mean')
        for i, (run, repeat) in enumerate(zip(capture['runs'], review['repeats'])):
            for site in ('held_low','held_high'):
                run['samples'][site] = incompatible['runs'][i]['samples'][site]
                repeat['samples'][site] = repeats['repeats'][i]['samples'][site]
        bind(capture, review)
        with self.assertRaisesRegex(ValueError, 'NO_UNIQUE_JOINT_SAMPLER_FIT'):
            judge(plan, capture, review)

    def test_uncertainty_and_mapping_must_be_bound(self):
        plan, capture, review = fixture()
        review['calibration']['absolute_error_f64_le'] = bits(0)
        with self.assertRaisesRegex(ValueError, 'MEASUREMENT_REVIEW_PIN_MISMATCH'):
            judge(plan, capture, review)
        bind(capture, review)
        with self.assertRaisesRegex(ValueError, 'NO_UNIQUE_JOINT_SAMPLER_FIT|FIT_DEPENDS_ON_ROUNDED_PANEL_VALUES'):
            judge(plan, capture, review)
        plan, capture, review = fixture()
        review['mapping']['sites']['flat_low'] = [4987, 2181]
        bind(capture, review)
        with self.assertRaisesRegex(ValueError, 'MAPPING_UNVERIFIED'):
            judge(plan, capture, review)

    def test_superseded_coordinate_or_native_relabel_is_held(self):
        plan, capture, review = fixture()
        next(p for p in plan['points'] if p['id']=='flat_low')['bottom_xy'] = [4987,2181]
        capture['map_sha256'] = LEGACY.sha(as_json(plan))
        bind(capture, review)
        with self.assertRaisesRegex(ValueError, 'EXACT_CORRECTED_PANEL_REQUIRED'):
            judge(plan, capture, review)
        plan, capture, review = fixture()
        with self.assertRaisesRegex(ValueError, 'CAPTURE_KIND_MISMATCH'):
            judge(plan, capture, review, synthetic=False)
        capture['kind'] = 'INDEPENDENT_NATIVE_CAPTURE'
        bind(capture, review)
        with self.assertRaisesRegex(ValueError, 'REVIEW_STATUS_MISMATCH'):
            judge(plan, capture, review, synthetic=False)

    def test_underlying_cold_receipt_still_applies(self):
        for field, value, expected in (
            ('active_game_vm','SCRATCH_VM','COLD_RUN_OR_ACTIVE_GAME_VM_UNVERIFIED'),
            ('mod_and_fallback_caches','REUSED','COLD_RUN_OR_ACTIVE_GAME_VM_UNVERIFIED'),
        ):
            plan, capture, review = fixture()
            capture['runs'][1]['cold'][field] = value
            bind(capture, review)
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, expected):
                judge(plan, capture, review)

    def test_cli_pins_parse_strictly(self):
        with tempfile.TemporaryDirectory() as folder:
            paths, args = {}, [sys.executable, '-I', '-S', '-B', str(HERE/'checker.py'), '--synthetic']
            for name, obj in zip(('map','capture','review'), fixture()):
                path = Path(folder) / (name + '.json')
                body = as_json(obj)
                path.write_bytes(body)
                paths[name] = path
                args += ['--map-sites' if name == 'map' else '--'+name, str(path),
                         '--'+name+'-sha256', LEGACY.sha(body)]
            valid = subprocess.run(args, capture_output=True, check=False)
            self.assertEqual(valid.returncode, 0, valid.stdout + valid.stderr)
            self.assertEqual(json.loads(valid.stdout)['status'], 'SYNTHETIC_DISCRIMINATED')
            bad = b'{"schema":1,"schema":2}\n'
            paths['review'].write_bytes(bad)
            mismatched = subprocess.run(args, capture_output=True, check=False)
            self.assertEqual(mismatched.returncode, 2)
            self.assertEqual(json.loads(mismatched.stdout)['reason'], 'DOCUMENT_BYTES_MISMATCH')
            args[-1] = LEGACY.sha(bad)
            duplicate = subprocess.run(args, capture_output=True, check=False)
            self.assertEqual(duplicate.returncode, 2)
            self.assertEqual(json.loads(duplicate.stdout)['reason'], 'DUPLICATE_JSON_KEY')


if __name__ == '__main__':
    unittest.main()
