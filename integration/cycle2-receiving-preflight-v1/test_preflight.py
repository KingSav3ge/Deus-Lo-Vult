import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import preflight as check

ROOT_TABLE = 'data/text/root.txt'
EN_TABLE = 'data/text/english/root.txt'
UNCHANGED = 'data/assets/retained.txt'


def pin(text):
    raw = text.encode()
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def binding(rows):
    raw = json.dumps(rows, sort_keys=True, separators=(',', ':')).encode()
    return {'files': len(rows), 'bytes': sum(row['bytes'] for row in rows.values()),
            'binding_sha256': hashlib.sha256(raw).hexdigest()}


def scenario(delta=False, direction='forward'):
    base = {
        'commit': '1' * 40, 'tree': '2' * 40,
        'inputs': binding({'logical/path.txt': pin('selected source')}),
        'manifest_sha256': '3' * 64, 'native_files': 1, 'provider_routes': 1,
        'provider_sha256': '4' * 64,
    }
    head = dict(base, commit='5' * 40, tree='6' * 40)
    before = {ROOT_TABLE: pin('root'), EN_TABLE: pin('English'), UNCHANGED: pin('keep')}
    after = dict(before)
    changes = {}
    if delta:
        after.update({ROOT_TABLE: pin('root + name'), EN_TABLE: pin('English + name')})
        changes = {name: {'before': before[name], 'after': after[name]}
                   for name in (ROOT_TABLE, EN_TABLE)}
    action = '7' * 64
    receiver = '8' * 64
    repository = 'KingSav3ge/Deus-Lo-Vult'
    ref = 'refs/heads/codex/proposal'
    identity = {key: head[key] for key in ('commit', 'tree')}
    plan = {
        'schema': check.SCHEMA, 'operation_id': action,
        'source': {'repository': repository, 'ref': ref, 'base': base, 'candidate': head},
        'runtime': {'receiver_binding': receiver, 'before': binding(before),
                    'after': binding(after), 'changes': changes},
    }
    start, end = (before, after) if direction == 'forward' else (after, before)
    evidence = {
        'schema': check.SCHEMA, 'operation_id': action, 'direction': direction,
        'source': {
            'github': {'repository': repository, 'ref': ref, 'visibility': 'private',
                       'identity': identity},
            'cloud_authoring': {'identity': head, 'clean': True},
            'msi_authoring': {'identity': head, 'clean': True},
        },
        'source_gate': {'identity': identity, 'result': 'PASS', 'receipt_sha256': '9' * 64},
        'runtime': {
            'operation_id': action, 'receiver_binding': receiver, 'inventory': start,
            'staged': {name: end[name] for name in changes},
            'backup': {name: start[name] for name in changes},
            'proofs': {name: f'{i}' * 64 for i, name in enumerate(check.NATIVE_PROOFS, 1)},
        },
    }
    return copy.deepcopy(plan), copy.deepcopy(evidence), copy.deepcopy(end)


class ReceivingTests(unittest.TestCase):
    def result(self, plan, evidence, expected, direction='forward'):
        result = check.assess(plan, evidence, direction)
        self.assertEqual(expected, result['runtime_result'])
        self.assertIs(result['execution_authorized'], False)
        self.assertEqual('NOT_RUN_BY_PREFLIGHT', result['native_stages'])
        return result

    def test_no_op_is_exact_installed_map_plus_all_three_source_receipts(self):
        plan, evidence, _ = scenario()
        result = self.result(plan, evidence, 'RETAIN_VERIFIED_PLAYABLE_BYTES')
        self.assertTrue(result['source_parity'])
        self.assertEqual({'MATCH'}, set(result['source_destinations'].values()))

    def test_absent_runtime_readback_keeps_no_op_held(self):
        plan, evidence, _ = scenario()
        evidence['runtime'] = None
        self.result(plan, evidence, 'HOLD_NO_RUNTIME_READBACK')

    def test_invalid_authoring_and_git_observations(self):
        for destination, field, value in (
            ('github', 'visibility', 'public'), ('github', 'ref', 'refs/heads/main'),
            ('msi_authoring', 'clean', False), ('cloud_authoring', 'clean', 1),
        ):
            with self.subTest(destination=destination, field=field):
                plan, evidence, _ = scenario()
                evidence['source'][destination][field] = value
                result = self.result(plan, evidence, 'HOLD_SOURCE_PARITY_PENDING')
                self.assertEqual('MISMATCH', result['source_destinations'][destination])

    def test_clean_base_is_visible_as_unsynced(self):
        plan, evidence, _ = scenario()
        evidence['source']['msi_authoring']['identity'] = plan['source']['base']
        result = self.result(plan, evidence, 'HOLD_SOURCE_PARITY_PENDING')
        self.assertEqual('AT_BASE', result['source_destinations']['msi_authoring'])

    def test_missing_msi_receipt(self):
        plan, evidence, _ = scenario()
        evidence['source']['msi_authoring'] = None
        result = self.result(plan, evidence, 'HOLD_SOURCE_PARITY_PENDING')
        self.assertEqual('MISSING', result['source_destinations']['msi_authoring'])

    def test_authoring_body_binding_matters_even_for_exact_git_identity(self):
        plan, evidence, _ = scenario()
        evidence['source']['msi_authoring']['identity']['inputs']['binding_sha256'] = 'a' * 64
        self.result(plan, evidence, 'HOLD_SOURCE_PARITY_PENDING')

    def test_independent_gate_must_bind_the_candidate(self):
        plan, evidence, _ = scenario()
        evidence['source_gate']['identity']['commit'] = plan['source']['base']['commit']
        result = self.result(plan, evidence, 'HOLD_SOURCE_PARITY_PENDING')
        self.assertFalse(result['independent_source_gate'])

    def test_wrong_installed_receiver_or_operation(self):
        for key in ('receiver_binding', 'operation_id'):
            with self.subTest(key=key):
                plan, evidence, _ = scenario()
                evidence['runtime'][key] = 'b' * 64
                self.result(plan, evidence, 'HOLD_WRONG_RECEIVER_OR_OPERATION')

    def test_exact_forward_and_inverse_are_review_only(self):
        for direction in ('forward', 'rollback'):
            with self.subTest(direction=direction):
                plan, evidence, _ = scenario(delta=True, direction=direction)
                self.result(plan, evidence, 'EXACT_DELTA_READY_FOR_OPERATOR_REVIEW', direction)

    def test_replayed_evidence_cannot_reverse_direction(self):
        plan, evidence, _ = scenario(delta=True)
        with self.assertRaisesRegex(ValueError, 'direction'):
            check.assess(plan, evidence, 'rollback')

    def test_wrong_backup_or_staged_target_set_or_body(self):
        for role in ('staged', 'backup'):
            with self.subTest(role=role):
                plan, evidence, _ = scenario(delta=True)
                evidence['runtime'][role][EN_TABLE] = evidence['runtime'][role][ROOT_TABLE]
                self.result(plan, evidence, 'HOLD_' + role.upper() + '_PINS')
                del evidence['runtime'][role][EN_TABLE]
                self.result(plan, evidence, 'HOLD_' + role.upper() + '_PINS')

    def test_missing_direction_specific_operator_proof(self):
        plan, evidence, _ = scenario(delta=True, direction='rollback')
        evidence['runtime']['proofs']['release'] = None
        self.result(plan, evidence, 'HOLD_OPERATOR_PROOFS', 'rollback')

    def test_postimage_no_write_disposition_in_both_directions(self):
        for direction in ('forward', 'rollback'):
            with self.subTest(direction=direction):
                plan, evidence, end = scenario(delta=True, direction=direction)
                evidence['runtime']['inventory'] = end
                self.result(plan, evidence, 'AT_DESTINATION_READBACK_ONLY', direction)

    def test_mixed_targets_stop_and_report_each_state(self):
        plan, evidence, end = scenario(delta=True)
        evidence['runtime']['inventory'][EN_TABLE] = end[EN_TABLE]
        result = self.result(plan, evidence, 'STOP_MIXED')
        self.assertEqual({ROOT_TABLE: 'before', EN_TABLE: 'after'}, result['runtime_target_states'])

    def test_missing_target_or_short_write_stops(self):
        plan, evidence, _ = scenario(delta=True)
        evidence['runtime']['inventory'][EN_TABLE] = pin('English +')
        self.result(plan, evidence, 'STOP_DRIFT')
        del evidence['runtime']['inventory'][EN_TABLE]
        self.result(plan, evidence, 'STOP_DRIFT')

    def test_both_full_inventory_pins_are_required(self):
        plan, evidence, _ = scenario(delta=True)
        plan['runtime']['after']['binding_sha256'] = 'a' * 64
        self.result(plan, evidence, 'STOP_DRIFT')

    def test_unplanned_modification_or_addition_blocks_no_op_and_delta(self):
        for delta in (False, True):
            for path in (UNCHANGED, 'data/added.txt'):
                with self.subTest(delta=delta, path=path):
                    plan, evidence, _ = scenario(delta=delta)
                    evidence['runtime']['inventory'][path] = pin('unplanned')
                    self.result(plan, evidence, 'STOP_DRIFT')

    def test_protected_unknown_runtime_paths_refused(self):
        for path in ('m2ex.exe', 'data/world/maps/base/map_heights.tga',
                     'data/world/maps/base/map_regions.tga', 'data/world/maps/base/descr_regions.txt',
                     'data/world/maps/campaign/imperial_campaign/descr_strat.txt',
                     'data/saves/file.txt', 'data/map.rwm', 'data/settings.ini'):
            with self.subTest(path=path):
                plan, evidence, _ = scenario(delta=True)
                plan['runtime']['changes'][path] = plan['runtime']['changes'].pop(ROOT_TABLE)
                with self.assertRaisesRegex(ValueError, 'Protected or held runtime path'):
                    check.assess(plan, evidence, 'forward')

    def test_manifest_path_aliases_and_collisions_refused(self):
        for path in ('data/../data/attr', '/data/test', 'data/NUL.txt',
                     'data/root.txt:other', ROOT_TABLE.upper(), ROOT_TABLE + '/child'):
            with self.subTest(path=path):
                plan, evidence, _ = scenario()
                evidence['runtime']['inventory'][path] = pin('not a safe relative name')
                with self.assertRaisesRegex(ValueError, 'path|collision'):
                    check.assess(plan, evidence, 'forward')

    def test_existing_membership_and_exact_delta_size_required(self):
        for field in ('files', 'bytes'):
            with self.subTest(field=field):
                plan, evidence, _ = scenario(delta=True)
                plan['runtime']['after'][field] += 1
                with self.assertRaises(ValueError):
                    check.assess(plan, evidence, 'forward')

    def test_cli_requires_exact_external_pins_and_unique_json(self):
        plan, evidence, _ = scenario()
        with tempfile.TemporaryDirectory() as temporary:
            fields = {'plan': json.dumps(plan).encode(), 'observations': json.dumps(evidence).encode()}
            argv = [sys.executable, '-I', '-S', '-B', str(Path(check.__file__).resolve()),
                    '--direction', 'forward']
            for name, raw in fields.items():
                path = Path(temporary) / (name + '.json')
                path.write_bytes(raw)
                argv.extend(['--' + name, str(path), '--' + name + '-sha256', hashlib.sha256(raw).hexdigest()])
            passed = subprocess.run(argv, capture_output=True, check=True)
            self.assertEqual('RETAIN_VERIFIED_PLAYABLE_BYTES', json.loads(passed.stdout)['runtime_result'])
            path.write_bytes(raw + b' ')
            bad_hash = subprocess.run(argv, capture_output=True)
            self.assertEqual(2, bad_hash.returncode)
            self.assertEqual('REFUSED', json.loads(bad_hash.stdout)['status'])
            path.write_bytes(b'{"operation":"a","operation":"b"}')
            argv[-1] = hashlib.sha256(path.read_bytes()).hexdigest()
            duplicate = subprocess.run(argv, capture_output=True)
            self.assertEqual(2, duplicate.returncode)
            self.assertIn('Duplicate JSON key', json.loads(duplicate.stdout)['reason'])


if __name__ == '__main__':
    unittest.main()
