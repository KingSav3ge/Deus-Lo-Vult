"""Synthetic controls for the Stuttgart receipt checker."""

from contextlib import redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

import receipt as r


def bits(value, fmt='<f'):
    return struct.pack(fmt, value).hex()


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.contract = r.read_document(r.CONTRACT, r.CONTRACT_SHA256)
        self.plan = {
            'schema': 'dlva-stuttgart-map-sites/1',
            'base': self.contract['base'],
            'points': [
                {'id': 'probe', 'role': 'PROBE', 'bottom_xy': self.contract['probe_bottom_xy']},
                {'id': 'fixed', 'role': 'FIXED_CONTROL', 'bottom_xy': [4900, 2100]},
                {'id': 'held', 'role': 'HELD_OUT', 'bottom_xy': [5100, 2200]},
            ],
        }
        context = {
            'platform': 'ISOLATED_WINDOWS_STEAM_VM', 'scope': 'OS_ENFORCED_NO_LIVE_ROOTS_OR_CACHE',
            'vm_sha256': '1' * 64, 'cold_snapshot_sha256': '2' * 64,
            'launch_stack_sha256': '3' * 64, 'non_hgt_inventory_sha256': '4' * 64,
            'containment_receipt_sha256': '5' * 64,
        }
        method = {
            'method_sha256': '6' * 64, 'calibration_sha256': '7' * 64, 'mapping_sha256': '8' * 64,
            'format': 'IEEE754_BINARY32_LE', 'units': 'synthetic terrain units',
            'repeat_tolerance_f64_le': bits(0.25, '<d'), 'minimum_drop_f64_le': bits(1.0, '<d'),
        }
        self.data = {
            'schema': 'dlva-stuttgart-aca-receipt/1', 'contract_sha256': r.CONTRACT_SHA256,
            'map_sha256': r.canonical_pin(self.plan), 'kind': 'SYNTHETIC',
            'receiver': context, 'measurement': method, 'runs': [],
        }
        for number, phase in enumerate(self.contract['phases']):
            def bound(label):
                return r.sha(f'{phase}/{number}/{label}'.encode())
            self.data['runs'].append({
                'phase': phase, 'process_sha256': bound('process'), 'active_vm_sha256': bound('vm'),
                'context_sha256': r.canonical_pin(context), 'measurement_sha256': r.canonical_pin(method),
                'engine': {k: self.contract['m2ex'][k] for k in ('sha256', 'version')},
                'hgt': dict(self.contract['variants']['C' if phase == 'C' else 'A'],
                            path=self.contract['selected_hgt']),
                'common_map_sha256': self.contract['common_map_sha256'],
                'cold': {
                    'snapshot_sha256': context['cold_snapshot_sha256'], 'prior_process': 'CLOSED',
                    'mod_and_fallback_caches': 'ABSENT_BEFORE_LAUNCH',
                    'active_game_vm': 'CAMPAIGN_TERRAIN_MEASURED', 'trace_scope': 'GUEST_ONLY_RESOLVED_PROVIDERS',
                    'writes': 'EXPECTED_GUEST_ONLY',
                },
                'cache': {'status': 'FRESH_CLOSED_GUEST_CACHE', 'body_sha256': '9' * 64,
                          'route_receipt_sha256': bound('cache route')},
                'trace_sha256': bound('trace'), 'closed_receipt_sha256': bound('close'),
                'samples': {'probe': bits([12.125, 9.75, 12.1875][number]),
                            'fixed': bits(8.125), 'held': bits(5.875)},
            })

    def verify(self):
        self.data['map_sha256'] = r.canonical_pin(self.plan)
        return r.verify(self.contract, self.plan, self.data['map_sha256'], self.data)

    def refused(self, reason):
        with self.assertRaisesRegex(r.Hold, reason):
            self.verify()

    def bind_measurement(self):
        for run in self.data['runs']:
            run['measurement_sha256'] = r.canonical_pin(self.data['measurement'])

    def test_synthetic_restore_and_both_negatives_match(self):
        self.assertEqual(self.verify(), {
            'status': 'SYNTHETIC_PATTERN_MATCH', 'native': 'NOT_RUN', 'execution_authorized': False,
            'scope': 'ONE_TILE_HEIGHT_OBSERVATION_ONLY', 'negative_control_sites': 2,
        })

    def test_identical_cache_bytes_may_have_distinct_fresh_route_evidence(self):
        self.assertEqual(self.verify()['status'], 'SYNTHETIC_PATTERN_MATCH')

    def test_proven_cache_absence_supported(self):
        self.data['runs'][0]['cache'].update(status='NO_CACHE_USED_OR_EMITTED', body_sha256=None)
        self.assertEqual(self.verify()['status'], 'SYNTHETIC_PATTERN_MATCH')

    def test_binary64_precision_path(self):
        for run in self.data['runs']:
            run['samples'] = {k: bits(struct.unpack('<f', bytes.fromhex(value))[0], '<d')
                              for k, value in run['samples'].items()}
        self.data['measurement']['format'] = 'IEEE754_BINARY64_LE'
        self.bind_measurement()
        self.assertEqual(self.verify()['status'], 'SYNTHETIC_PATTERN_MATCH')

    def test_missing_negative_sites(self):
        original = self.plan['points']
        for role in ('FIXED_CONTROL', 'HELD_OUT'):
            with self.subTest(role=role):
                self.plan['points'] = [p for p in original if p['role'] != role]
                self.refused('FIXED_AND_HELD_OUT_NEGATIVE_CONTROLS_REQUIRED')

    def test_map_sites_must_be_unique_and_valid_in_raw_grid(self):
        self.plan['points'][2]['bottom_xy'] = self.plan['points'][1]['bottom_xy']
        self.refused('DUPLICATE_MAP_SITE')
        self.plan['points'][2]['bottom_xy'] = [6801, 2200]
        self.refused('INVALID_MAP_SITE')

    def test_wrong_map_anchor_holds(self):
        self.plan['points'][0]['bottom_xy'] = [5001, 909]
        self.refused('STUTTGART_PROBE_MISMATCH')

    def test_every_site_must_be_observed_in_every_leg(self):
        for period in range(3):
            for key in ('fixed', 'held'):
                with self.subTest(period=period, key=key):
                    samples = self.data['runs'][period]['samples']
                    saved = samples.pop(key)
                    self.refused('COMPLETE_MAP_SITE_SAMPLES_REQUIRED')
                    samples[key] = saved

    def test_nil_lossy_and_wrong_width_measurements_refused(self):
        for value in (None, 12, 12.125, '12.125', bits(12.125, '<d')):
            with self.subTest(value=value):
                self.data['runs'][0]['samples']['probe'] = value
                self.refused('MISSING_OR_WRONG_FLOAT_PRECISION')

    def test_zero_signed_zero_and_nonfinite_measurements_refused(self):
        for value in (0.0, -0.0, float('nan'), float('inf')):
            with self.subTest(value=value):
                self.data['runs'][1]['samples']['held'] = bits(value)
                self.refused('ZERO_OR_NONFINITE_HEIGHT')

    def test_reused_process_vm_and_evidence_refused(self):
        for key in ('process_sha256', 'active_vm_sha256', 'trace_sha256', 'closed_receipt_sha256'):
            with self.subTest(key=key):
                self.data['runs'][1][key], saved = self.data['runs'][0][key], self.data['runs'][1][key]
                self.refused('RUN_CAPTURE_REUSED')
                self.data['runs'][1][key] = saved
        self.data['runs'][1]['cache']['route_receipt_sha256'] = self.data['runs'][0]['cache']['route_receipt_sha256']
        self.refused('CACHE_ROUTE_RECEIPT_REUSED')

    def test_inactive_vm_and_warm_fallback_cache_refused(self):
        original = deepcopy(self.data['runs'][1]['cold'])
        for key in ('active_game_vm', 'mod_and_fallback_caches', 'writes'):
            with self.subTest(key=key):
                self.data['runs'][1]['cold'][key] = 'UNKNOWN'
                self.refused('COLD_RUN_OR_ACTIVE_GAME_VM_UNVERIFIED')
                self.data['runs'][1]['cold'] = deepcopy(original)

    def test_cache_unknown_or_incomplete_holds(self):
        self.data['runs'][0]['cache']['status'] = 'UNKNOWN'
        self.refused('CACHE_ROUTE_AMBIGUOUS')
        self.data['runs'][0]['cache'].update(status='FRESH_CLOSED_GUEST_CACHE', body_sha256=None)
        self.refused('CACHE_ROUTE_AMBIGUOUS')

    def test_cannot_switch_measurement_or_snapshot_context(self):
        self.data['runs'][1]['measurement_sha256'] = 'a' * 64
        self.refused('RUN_MEASUREMENT_CHANGED')
        self.bind_measurement()
        self.data['runs'][1]['context_sha256'] = 'b' * 64
        self.refused('RUN_CONTEXT_CHANGED')

    def test_live_or_uncontained_receiver_refused(self):
        self.data['receiver']['scope'] = 'RESTORE_TWO_FILES_LATER'
        self.refused('CONTAINED_WINDOWS_STEAM_VM_UNVERIFIED')

    def test_exact_engine_and_full_hgt_required(self):
        self.data['runs'][1]['engine']['sha256'] = 'a' * 64
        self.refused('ENGINE_IDENTITY_MISMATCH')
        self.data['runs'][1]['engine']['sha256'] = self.contract['m2ex']['sha256']
        self.data['runs'][1]['hgt']['sha256'] = 'b' * 64
        self.refused('WRONG_EFFECTIVE_HEIGHT_OR_MAP_INPUT')

    def test_recovery_a_and_before_after_order_required(self):
        self.data['runs'][2]['samples']['probe'] = bits(9.75)
        self.refused('A_RESTORATION_NOT_OBSERVED')
        self.data['runs'].reverse()
        self.refused('EXPECTED_COLD_A1_C_A2_ORDER')

    def test_c_change_at_either_negative_holds(self):
        for key in ('fixed', 'held'):
            with self.subTest(key=key):
                samples = self.data['runs'][1]['samples']
                saved = samples[key]
                samples[key] = bits(23)
                self.refused('NEGATIVE_CONTROL_CHANGED')
                samples[key] = saved

    def test_c_drop_must_be_resolvable_from_both_a_captures(self):
        self.data['runs'][1]['samples']['probe'] = bits(11.15625)
        self.refused('STUTTGART_DROP_NOT_OBSERVED')
        self.data['measurement']['repeat_tolerance_f64_le'] = bits(1.5, '<d')
        self.bind_measurement()
        self.refused('UNRESOLVABLE_CALIBRATED_DELTA')

    def test_cli_synthetic_and_missing_controls_never_exit_ready(self):
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(r.main([]), 2)
        self.assertEqual(json.loads(output.getvalue())['reason'], 'PINNED_MAP_CONTROLS_NOT_RECEIVED')
        with TemporaryDirectory() as tmp:
            sites, capture = Path(tmp)/'sites.json', Path(tmp)/'capture.json'
            site_bytes = json.dumps(self.plan).encode()
            self.data['map_sha256'] = r.sha(site_bytes)
            capture_bytes = json.dumps(self.data).encode()
            sites.write_bytes(site_bytes)
            capture.write_bytes(capture_bytes)
            argv = ['--map-sites', str(sites), '--map-sha256', r.sha(site_bytes), '--capture', str(capture),
                    '--capture-sha256', r.sha(capture_bytes)]
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(r.main(argv), 2)
            self.assertEqual(json.loads(output.getvalue())['native'], 'NOT_RUN')
            capture.write_bytes(capture_bytes + b'\n')
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(r.main(argv), 2)
            self.assertEqual(json.loads(output.getvalue())['reason'], 'DOCUMENT_BYTES_MISMATCH')


if __name__ == '__main__':
    unittest.main()
