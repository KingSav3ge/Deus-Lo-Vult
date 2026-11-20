"""Exercise the static gates with synthetic evidence only."""

import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

from preflight import (MANIFEST, MANIFEST_SHA256, digest, evaluate, main,
                       read_document, tag_document)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.manifest = read_document(MANIFEST, MANIFEST_SHA256)
        self.receiver = {
            'binding_sha256': '1' * 64,
            'enforcement': 'OS_ENFORCED_TEST_ONLY',
            'containment_receipt_sha256': '2' * 64,
            'launch_stack_receipt_sha256': '3' * 64,
            'a_inventory': {'receipt_sha256': '4' * 64, 'files': 19992, 'bytes': 6000000000,
                            'without_hgt_sha256': '5' * 64},
        }
        self.measurement = {
            'method': 'FRESH_COMPILED_GEOMETRY',
            'qualification_receipt_sha256': '6' * 64,
            'receiver_sha256': self.receiver['binding_sha256'],
            'bottom_xy': [5001, 2171],
            'coverage': 'CENTRE_AND_EIGHT_NEIGHBORS',
            'resolution': 'RESOLVES_EXPECTED_STUTTGART_DELTA',
        }
        self.control = {
            'receipt_sha256': '7' * 64,
            'disposition': 'INDEPENDENTLY_ACCEPTED_CLOSED_A_CONTROL',
            'receiver_sha256': self.receiver['binding_sha256'],
            'measurement_sha256': tag_document(self.measurement),
            'a_hgt_sha256': self.manifest['variants']['A']['sha256'],
        }

    def evidence(self, variant):
        return copy.deepcopy({
            'schema': 'dlva-stuttgart-receiver-evidence/1',
            'manifest_sha256': MANIFEST_SHA256,
            'variant': variant,
            'receiver': self.receiver,
            'measurement': self.measurement,
            'input': {
                'receipt_sha256': '8' * 64,
                'receiver_sha256': self.receiver['binding_sha256'],
                'hgt': {'path': self.manifest['selected_hgt'], **self.manifest['variants'][variant]},
                'common_map_sha256': self.manifest['common_map_sha256'],
                'without_hgt_sha256': self.receiver['a_inventory']['without_hgt_sha256'],
                'cold': {'prior_game_process': 'CLOSED', 'effective_mod_and_base_cache': 'ABSENT',
                         'inherited_saves': 'ABSENT'},
            },
            'a_control': None if variant == 'A' else self.control,
        })

    def check(self, variant, evidence, reasons):
        result = evaluate(variant, evidence, self.manifest)
        self.assertEqual(result['status'], 'HOLD' if reasons else 'METADATA_MATCHES_FOR_OPERATOR_REVIEW')
        self.assertEqual(result['reasons'], reasons)
        self.assertFalse(result['execution_authorized'])
        self.assertEqual(result['native'], 'NOT_RUN')
        return result

    def test_manifest_pins_distinct_variants_and_exact_inverse(self):
        m = self.manifest
        a, c, r = (m['variants'][kind] for kind in ('A', 'C', 'R'))
        self.assertEqual({row['bytes'] for row in (a, c, r)}, {83815532})
        self.assertEqual(len({row['sha256'] for row in (a, c, r)}), 3)
        self.assertEqual(c['word_le_hex'], r['word_le_hex'])
        self.assertNotEqual(a['word_le_hex'], c['word_le_hex'])
        s = m['stuttgart']
        x, y = s['bottom_xy']
        self.assertEqual(s['offset'], 8 + 4 * (y * 6801 + x))
        self.assertEqual(s['C_inverse'], {'offset': s['offset'], 'before_hex': c['word_le_hex'],
                                          'after_hex': a['word_le_hex']})

    def test_blank_holds_all_variants(self):
        base = ['CONTAINED_RECEIVER_UNVERIFIED', 'ENGINE_OBSERVABLE_MEASUREMENT_UNVERIFIED',
                'COLD_INPUT_READBACK_UNVERIFIED']
        self.check('A', None, base)
        self.check('C', None, base + ['COLD_A_CONTROL_UNVERIFIED'])
        self.check('R', None, base + ['COLD_A_CONTROL_UNVERIFIED', 'WHOLE_R_REQUIRES_SEPARATE_MAP_WIDE_REVIEW'])

    def test_a_matches_static_gate_with_no_prior_control(self):
        self.check('A', self.evidence('A'), [])

    def test_c_matches_only_after_a(self):
        evidence = self.evidence('C')
        self.check('C', evidence, [])
        evidence['a_control'] = None
        self.check('C', evidence, ['COLD_A_CONTROL_UNVERIFIED'])

    def test_whole_r_remains_held_with_exact_static_pins(self):
        self.check('R', self.evidence('R'), ['WHOLE_R_REQUIRES_SEPARATE_MAP_WIDE_REVIEW'])

    def test_r_and_c_same_node_is_not_file_identity(self):
        evidence = self.evidence('C')
        evidence['input']['hgt']['sha256'] = self.manifest['variants']['R']['sha256']
        self.check('C', evidence, ['COLD_INPUT_READBACK_UNVERIFIED'])

    def test_evidence_cannot_move_between_variants_or_manifests(self):
        self.check('C', self.evidence('A'), ['EVIDENCE_BINDING_MISMATCH'])
        evidence = self.evidence('C')
        evidence['manifest_sha256'] = 'a' * 64
        self.check('C', evidence, ['EVIDENCE_BINDING_MISMATCH'])

    def test_filed_inventory_cannot_replace_enforcement(self):
        evidence = self.evidence('A')
        evidence['receiver']['enforcement'] = 'BACKUP_ONLY'
        self.check('A', evidence, ['CONTAINED_RECEIVER_UNVERIFIED', 'ENGINE_OBSERVABLE_MEASUREMENT_UNVERIFIED',
                                   'COLD_INPUT_READBACK_UNVERIFIED'])

    def test_bad_footprint_count_or_missing_identity_holds(self):
        for update in ({'files': 19991}, {'without_hgt_sha256': None}, {'bytes': True}):
            with self.subTest(update=update):
                evidence = self.evidence('A')
                evidence['receiver']['a_inventory'].update(update)
                self.check('A', evidence, ['CONTAINED_RECEIVER_UNVERIFIED',
                           'ENGINE_OBSERVABLE_MEASUREMENT_UNVERIFIED', 'COLD_INPUT_READBACK_UNVERIFIED'])

    def test_raw_read_and_screenshot_are_insufficient(self):
        for kind in ('HGT_READ', 'CACHE_HASH', 'SCREENSHOT', []):
            with self.subTest(kind=kind):
                evidence = self.evidence('A')
                evidence['measurement']['method'] = kind
                self.check('A', evidence, ['ENGINE_OBSERVABLE_MEASUREMENT_UNVERIFIED'])

    def test_wrong_coordinate_or_stale_measurement_holds(self):
        for update in ({'bottom_xy': [5001, 909]}, {'bottom_xy': [5001.0, 2171]},
                       {'receiver_sha256': 'a' * 64}, {'coverage': 'CENTRE_ONLY'}):
            with self.subTest(update=update):
                evidence = self.evidence('A')
                evidence['measurement'].update(update)
                self.check('A', evidence, ['ENGINE_OBSERVABLE_MEASUREMENT_UNVERIFIED'])

    def test_c_rejects_control_bound_to_different_method_or_context(self):
        for update in ({'measurement_sha256': 'a' * 64}, {'receiver_sha256': 'b' * 64},
                       {'disposition': 'MENUS_ONLY'}, {'a_hgt_sha256': 'c' * 64}):
            with self.subTest(update=update):
                evidence = self.evidence('C')
                evidence['a_control'].update(update)
                self.check('C', evidence, ['COLD_A_CONTROL_UNVERIFIED'])

    def test_non_height_drift_holds(self):
        for key in ('common_map_sha256', 'without_hgt_sha256'):
            with self.subTest(key=key):
                evidence = self.evidence('C')
                evidence['input'][key] = 'a' * 64
                self.check('C', evidence, ['COLD_INPUT_READBACK_UNVERIFIED'])

    def test_warm_fallback_cache_and_inherited_saves_hold(self):
        for item in self.evidence('C')['input']['cold']:
            with self.subTest(item=item):
                evidence = self.evidence('C')
                evidence['input']['cold'][item] = 'UNKNOWN'
                self.check('C', evidence, ['COLD_INPUT_READBACK_UNVERIFIED'])

    def test_expected_source_name_and_exact_bytes_are_required(self):
        for update in ({'path': 'C-raster.hgt'}, {'bytes': 83815531}, {'word_le_hex': '008c0244'}):
            with self.subTest(update=update):
                evidence = self.evidence('C')
                evidence['input']['hgt'].update(update)
                self.check('C', evidence, ['COLD_INPUT_READBACK_UNVERIFIED'])

    def test_cli_blank_and_exact_bound_metadata(self):
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(['--variant', 'A']), 2)
        self.assertEqual(json.loads(output.getvalue())['status'], 'HOLD')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'review.json'
            body = json.dumps(self.evidence('C')).encode()
            path.write_bytes(body)
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(['--variant', 'C', '--evidence', str(path),
                                       '--evidence-sha256', digest(body)]), 0)
            self.assertEqual(json.loads(output.getvalue())['status'], 'METADATA_MATCHES_FOR_OPERATOR_REVIEW')
            self.assertEqual(path.read_bytes(), body)

    def test_cli_refuses_wrong_hash_duplicate_json_and_missing_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'review.json'
            body = b'{"repeat":1,"repeat":2}'
            path.write_bytes(body)
            for pin_args, reason in (([], 'EVIDENCE_AND_EXPECTED_SHA256_REQUIRED_TOGETHER'),
                                     (['--evidence-sha256', 'a' * 64], 'DOCUMENT_BYTES_MISMATCH'),
                                     (['--evidence-sha256', digest(body)], 'DUPLICATE_KEY')):
                with self.subTest(reason=reason), contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(main(['--variant', 'A', '--evidence', str(path), *pin_args]), 2)
                self.assertEqual(json.loads(output.getvalue())['reasons'], [reason])


if __name__ == '__main__':
    unittest.main()
