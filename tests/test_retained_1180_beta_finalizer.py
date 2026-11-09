"""Small fixtures only: no 6GB copy, native launch or original donor reads."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

STAGE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('retained_finalizer', STAGE / 'tools/finalize_retained_1180_beta.py')
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
REPO = Path(os.environ.get('DLVA_RETAINED_FINALIZER_REPO', str(STAGE)))
w, _, _ = f.load_wrapper(REPO)
m, _, _ = w.load_merger(REPO / 'tools/merge_1180_beta_components.py')


def plans():
    row = {'provider': 'assets_owner_projection', 'source': 'data/upper.mesh',
           'target': 'data/Units/Upper.mesh', 'fingerprint': m.fingerprint(b'asset')}
    old = {'schema': 'dlva-beta-external-additions/1', 'files': [row]}
    new = copy.deepcopy(old); new['files'][0]['target'] = 'data/units/Upper.mesh'
    old_raw, new_raw = w.json_bytes(old), w.json_bytes(new)
    a = {'schema': 'dlva-beta-case-target-normalization/1',
         'old_plan': m.fingerprint(old_raw), 'new_plan': m.fingerprint(new_raw),
         'changes': [{'old_target': row['target'], 'new_target': new['files'][0]['target']}]}
    return old, new, a, old_raw, new_raw


class PlanTests(unittest.TestCase):
    def test_exact_case_only_projection_keeps_provider_source_hash(self):
        args = plans(); self.assertEqual(len(f.normalized_plan(*args, m, count=1)), 1)

    def test_partial_or_no_normalization_rejected(self):
        old, new, a, raw, _ = plans()
        a['new_plan'] = m.fingerprint(raw); a['changes'] = []
        with self.assertRaises(ValueError): f.normalized_plan(old, old, a, raw, raw, m, count=1)

    def test_payload_source_provider_changes_rejected_even_if_attested(self):
        for key, value in [('source', 'data/other.mesh'), ('provider', 'base_game'),
                           ('fingerprint', m.fingerprint(b'different'))]:
            with self.subTest(key=key):
                old, new, a, raw, _ = plans(); new['files'][0][key] = value
                updated = w.json_bytes(new); a['new_plan'] = m.fingerprint(updated)
                with self.assertRaisesRegex(ValueError, 'Provider/source/payload'):
                    f.normalized_plan(old, new, a, raw, updated, m, count=1)

    def test_target_identity_change_and_duplicate_alias_rejected(self):
        for target in ['data/other/Upper.mesh', '../escape.mesh']:
            old, new, a, raw, _ = plans(); new['files'][0]['target'] = target
            updated = w.json_bytes(new); a['new_plan'] = m.fingerprint(updated)
            with self.assertRaises(ValueError): f.normalized_plan(old, new, a, raw, updated, m, count=1)
        old, new, a, raw, _ = plans(); new['files'].append(copy.deepcopy(new['files'][0]))
        with self.assertRaises(ValueError): f.normalized_plan(old, new, a, raw, w.json_bytes(new), m, count=1)

    def test_wrong_attestation_pin_and_extra_fields_rejected(self):
        old, new, a, raw, newer = plans(); a['new_plan'] = m.fingerprint(b'bad')
        with self.assertRaises(ValueError): f.normalized_plan(old, new, a, raw, newer, m, count=1)
        old, new, a, raw, newer = plans(); a['override'] = True
        with self.assertRaises(ValueError): f.normalized_plan(old, new, a, raw, newer, m, count=1)

    def test_failed_state_is_exact_and_cannot_adopt_pass_inprogress_or_wrong_source(self):
        state = {'error': f.FAILED_ERROR, 'foundation_mode': 'source_image', 'native_activation': 'HELD',
            'native_tests': 'UNRUN', 'source_execution': {'head': f.COPY_COMMIT, 'status_porcelain': ''},
            'status': 'FAILED_PARTIAL_OUTPUT_RETAINED'}
        f.failure_state(state)
        for key, value in [('status', 'PASS_SOURCE_ONLY'), ('status', 'IN_PROGRESS'), ('error', 'different'),
                           ('source_execution', {'head': '0' * 40, 'status_porcelain': ''})]:
            changed = copy.deepcopy(state); changed[key] = value
            with self.assertRaises(ValueError): f.failure_state(changed)

    def test_dirty_source_rejected(self):
        for head, status in [('a' * 40, ' M a'), ('z' * 40, ''), ('a' * 40, None), ('a' * 40, False)]:
            with self.assertRaises(ValueError): f.source_clean({'head': head, 'status_porcelain': status})

    def test_diagnosis_must_match_all48_actual_pairs(self):
        changes = [{'old_target': 'data/Upper/' + str(i), 'new_target': 'data/upper/' + str(i)} for i in range(48)]
        old = {x['old_target'] for x in changes}; actual = {x['new_target'] for x in changes}
        d = {'expected': 18821, 'actual': 18821, 'success_receipt_present': False,
             'missing': sorted(old), 'extra': sorted(actual), 'case_only_candidates': [
                 {'expected': x['old_target'], 'actual': x['new_target']} for x in changes]}
        f.diagnosis_matches(d, changes, old, actual)
        d['extra'][0] += '-wrong'
        with self.assertRaises(ValueError): f.diagnosis_matches(d, changes, old, actual)


class RetainedFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.out = self.root / '1180-beta-20261109-02'; self.image = self.root / 'image'
        self.provider = self.root / 'provider'; self.projection = self.root / 'projection'; self.repo = self.root / 'repo'
        for p in [self.out / 'payload/data', self.out / 'evidence', self.image / 'data',
                  self.provider / 'data', self.projection, self.repo]: p.mkdir(parents=True)
        (self.image / 'data/base.txt').write_bytes(b'base')
        (self.provider / 'data/art.dds').write_bytes(b'art')
        (self.out / 'payload/data/base.txt').write_bytes(b'amended')
        (self.out / 'payload/data/art.dds').write_bytes(b'art')
        (self.out / 'BETA-STATUS.json').write_bytes(b'original failed status')
        for name in ['BASE-BUILD-RECEIPT.json', 'BASE-BUILD-RECEIPT.original.json', 'COMPONENT-MERGE-PROOF.json']:
            (self.out / 'evidence' / name).write_bytes(b'evidence')
        self.identity = {'head': 'a' * 40, 'status_porcelain': ''}
        selected_path = self.repo / 'selection.json'; selected_path.write_bytes(b'{}')
        self.c = {'wrapper': w, 'merger': m, 'output': self.out, 'repo': self.repo,
            'image': self.image, 'base_game': self.provider, 'projection': self.projection,
            'base': {'final_manifest': {'data/base.txt': m.fingerprint(b'base')}},
            'base_raw': b'base receipt', 'merged': {}, 'expected': {
                'data/base.txt': m.fingerprint(b'amended'), 'data/art.dds': m.fingerprint(b'art')},
            'additions': [{'provider': 'base_game', 'source': 'data/art.dds',
                'target': 'data/art.dds', 'fingerprint': m.fingerprint(b'art')}],
            'identity': self.identity, 'state': {'source_execution': {'head': f.COPY_COMMIT, 'status_porcelain': ''}},
            'status_raw': b'original failed status', 'own_path': self.repo / 'finalizer.py', 'own_raw': b'unit fixture',
            'wrapper_path': REPO / 'tools/build_1180_beta_candidate.py', 'wrapper_raw': b'wrapper fixture',
            'merge_path': REPO / 'tools/merge_1180_beta_components.py', 'builder_path': self.repo / 'builder.py',
            'selected': {selected_path: b'{}'}, 'selection_path': selected_path, 'proof': {'targets': {}},
            'new_raw': b'new plan', 'old_raw': b'old plan', 'attest_raw': b'attestation', 'changes': [],
            'case_proof_raw': b'prior case proof',
            'run': self.root / 'oldrun', 'plan_path': self.repo / 'plan.json', 'plan_raw': b'plan',
            'readset': {self.out / 'BETA-STATUS.json': b'original failed status'}}
        self.args = types.SimpleNamespace(metadata_only=False)
        self.source_mock = patch.object(w, 'source_identity', return_value=self.identity); self.source_mock.start()

    def tearDown(self):
        self.source_mock.stop(); self.temp.cleanup()

    def run_final(self):
        with patch.object(f, 'prepare', return_value=self.c): return f.finalize(self.args)

    def test_complete_final_readback_receipt_engine_and_preserved_original(self):
        r = self.run_final(); self.assertEqual(r['status'], 'PASS_SOURCE_ONLY')
        receipt = json.loads((self.out / 'payload/BUILD-RECEIPT.json').read_bytes())
        self.assertEqual(receipt['engine'], w.ENGINE)
        self.assertEqual(receipt['source_execution'], self.identity)
        self.assertEqual(receipt['retained_output_finalization']['original_copy_execution']['head'], f.COPY_COMMIT)
        self.assertFalse(receipt['retained_output_finalization']['payload_recopy_or_repair_performed'])
        self.assertFalse(receipt['prior_native_results_transfer']); self.assertEqual(receipt['native_tests'], 'UNRUN')
        self.assertEqual(receipt['final_manifest_binding'], w.binding(self.c['expected'], m))
        self.assertEqual((self.out / 'BETA-STATUS.json').read_bytes(), b'original failed status')
        self.assertEqual((self.out / 'payload/data/base.txt').read_bytes(), b'amended')

    def test_corrupt_missing_extra_payload_and_source_rejected_before_output(self):
        for path, damage in [(self.out / 'payload/data/base.txt', b'wrong'),
                             (self.image / 'data/base.txt', b'wrong'),
                             (self.provider / 'data/art.dds', b'wrong')]:
            before = path.read_bytes(); path.write_bytes(damage)
            with self.assertRaises(ValueError): self.run_final()
            self.assertFalse((self.out / 'evidence' / f.FINAL_DIR).exists()); path.write_bytes(before)
        extra = self.out / 'payload/data/extra.txt'; extra.write_bytes(b'extra')
        with self.assertRaises(ValueError): self.run_final()
        extra.unlink()
        missing = self.out / 'payload/data/base.txt'; missing.unlink()
        with self.assertRaises(ValueError): self.run_final()

    def test_late_provider_drift_retains_partial_evidence_no_success(self):
        original = w.checked_write
        def write(path, raw, merger, exclusive=True):
            original(path, raw, merger, exclusive)
            if path.name.endswith('.pending.json'): (self.provider / 'data/art.dds').write_bytes(b'drift')
        with patch.object(w, 'checked_write', side_effect=write):
            with self.assertRaises(ValueError): self.run_final()
        self.assertFalse((self.out / 'payload/BUILD-RECEIPT.json').exists())
        state = json.loads((self.out / 'evidence' / f.FINAL_DIR / 'FINALIZATION-STATUS.json').read_bytes())
        self.assertEqual(state['status'], 'FAILED_PARTIAL_OUTPUT_RETAINED')

    def test_final_receipt_corruption_quarantines_success(self):
        original = m.verify_written
        def verify(path, raw, label):
            if label == 'Final retained beta receipt': path.write_bytes(b'truncated')
            original(path, raw, label)
        with patch.object(m, 'verify_written', side_effect=verify):
            with self.assertRaises(ValueError): self.run_final()
        self.assertFalse((self.out / 'payload/BUILD-RECEIPT.json').exists())
        self.assertEqual((self.out / 'evidence' / f.FINAL_DIR / 'FAILED-BUILD-RECEIPT.json').read_bytes(), b'truncated')

    def test_final_payload_drift_quarantines_success(self):
        original = m.verify_written
        def verify(path, raw, label):
            original(path, raw, label)
            if label == 'Final retained beta receipt': (self.out / 'payload/data/base.txt').write_bytes(b'drift')
        with patch.object(m, 'verify_written', side_effect=verify):
            with self.assertRaises(ValueError): self.run_final()
        self.assertFalse((self.out / 'payload/BUILD-RECEIPT.json').exists())
        self.assertTrue((self.out / 'evidence' / f.FINAL_DIR / 'FAILED-BUILD-RECEIPT.json').exists())

    def test_metadata_only_does_not_claim_bytes_or_write(self):
        self.args.metadata_only = True; r = self.run_final()
        self.assertFalse(r['payloads_verified']); self.assertEqual(r['writes'], 0)
        self.assertFalse((self.out / 'evidence' / f.FINAL_DIR).exists())

    def test_existing_success_second_adoption_game_and_overlap_rejected(self):
        f.disjoint_owned(self.out, [self.repo, self.image, self.provider], w)
        (self.out / 'payload/BUILD-RECEIPT.json').write_bytes(b'existing')
        with self.assertRaises(ValueError): f.inventory(self.out / 'payload', w, m)
        (self.out / 'payload/BUILD-RECEIPT.json').unlink()
        with self.assertRaises(ValueError): f.disjoint_owned(self.out, [self.out.parent], w)
        (self.root / 'M2EX.exe').write_bytes(b'inert test marker')
        with self.assertRaises(ValueError): f.disjoint_owned(self.out, [], w)
        (self.root / 'M2EX.exe').unlink()
        (self.out / 'evidence' / f.FINAL_DIR).mkdir()
        with self.assertRaises(ValueError): f.disjoint_owned(self.out, [], w)

    def test_extra_or_substituted_executable_rejected(self):
        (self.out / 'payload/data/other.exe').write_bytes(b'not executed')
        with self.assertRaises(ValueError): f.inventory(self.out / 'payload', w, m)


if __name__ == '__main__': unittest.main()
