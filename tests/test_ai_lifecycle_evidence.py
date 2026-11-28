"""Reject stale or contradictory active lifecycle reports and CSV exports."""
import csv
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_ai_lifecycle import EVIDENCE, verify
from audit_lifecycle import DEPENDENCIES, INPUTS, PUBLISHED, RUNTIME, audit, write_evidence

BASELINE = '72bd500173a0ba7ca828a62d027c1e27ee9acbf6'


class LifecycleReplayInputs(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-lifecycle-replay-')
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.evidence_root = root / 'evidence'
        self.input_root = root / 'inputs'
        (self.evidence_root / EVIDENCE).mkdir(parents=True)
        for name in ('audit.json', 'actors.csv'):
            shutil.copyfile(ROOT / EVIDENCE / name, self.evidence_root / EVIDENCE / name)
        for name in DEPENDENCIES:
            target = self.input_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def test_explicit_replay_reads_inputs_and_evidence_from_separate_roots(self):
        saved = json.loads((self.evidence_root / EVIDENCE / 'audit.json').read_bytes())
        with patch('verify_ai_lifecycle.audit', return_value=saved) as replay:
            result = verify(self.evidence_root, evidence_input_root=self.input_root)
        replay.assert_called_once_with(self.input_root, saved['baseline_commit'])
        self.assertEqual(result['status'], 'PASS', result)
        self.assertFalse(result['native_tested'])
        self.assertFalse(result['runtime_verified'])

    def test_explicit_replay_rejects_present_but_wrong_parser_bytes(self):
        dependency = self.input_root / DEPENDENCIES[0]
        dependency.write_bytes(dependency.read_bytes() + b'\n# changed replay parser\n')
        with patch('verify_ai_lifecycle.audit') as replay:
            result = verify(self.evidence_root, evidence_input_root=self.input_root)
        replay.assert_not_called()
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn(DEPENDENCIES[0], result['details']['current_lifecycle_evidence_is_readable'])

    def test_explicit_replay_without_its_source_inputs_fails_read_only(self):
        result = verify(self.evidence_root, evidence_input_root=self.input_root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['fresh_source_audit_passes'])
        self.assertFalse(result['checks']['saved_report_matches_fresh_source_audit'])
        missing = result['details']['fresh_source_audit_passes']['required_source_is_readable_and_unambiguous']
        self.assertIn(str(self.input_root / INPUTS[0]), missing)
        self.assertFalse((self.input_root / INPUTS[0]).exists())


class LifecycleEvidence(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-lifecycle-evidence-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in (*INPUTS, *DEPENDENCIES):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        self.report = audit(self.root, BASELINE)
        self.assertEqual(self.report['status'], 'PASS', self.report['details'])
        write_evidence(self.root, self.root / EVIDENCE, self.report)

    def alter_report(self, transform):
        path = self.root / EVIDENCE / 'audit.json'
        saved = json.loads(path.read_bytes())
        transform(saved)
        path.write_text(json.dumps(saved, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def test_current_evidence_passes_without_git_or_mutating_inputs(self):
        before = {str(p.relative_to(self.root)): p.read_bytes()
                  for p in self.root.rglob('*') if p.is_file()}
        result = verify(self.root)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertFalse((self.root / '.git').exists())
        self.assertFalse(result['native_tested'])
        self.assertFalse(result['runtime_verified'])
        self.assertEqual(before, {str(p.relative_to(self.root)): p.read_bytes()
                         for p in self.root.rglob('*') if p.is_file()})

    def test_stale_source_bytes_cannot_reuse_an_older_green_audit(self):
        path = self.root / RUNTIME
        path.write_bytes(path.read_bytes() + b'\n; changed since collection\n')
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['fresh_source_audit_passes'])
        self.assertFalse(result['checks']['saved_report_matches_fresh_source_audit'])

    def test_report_actor_tampering_fails_even_with_rebuilt_csv(self):
        self.report['actors'][0]['leaders'] = 17
        write_evidence(self.root, self.root / EVIDENCE, self.report)
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertTrue(result['checks']['fresh_source_audit_passes'])
        self.assertFalse(result['checks']['saved_report_matches_fresh_source_audit'])
        self.assertTrue(result['checks']['actor_csv_matches_saved_typed_records_and_field_order'])

    def test_regenerating_evidence_cannot_hide_typed_published_count_corruption(self):
        path = self.root / PUBLISHED
        original = json.loads(path.read_bytes())
        for invalid in (True, 1.0):
            with self.subTest(invalid=invalid, scalar_type=type(invalid).__name__):
                changed = json.loads(json.dumps(original))
                actor = next(row for row in changed['details']['actors'] if row['id'] == 'abbasids')
                actor['leaders'] = invalid
                path.write_text(json.dumps(changed), encoding='utf-8')
                fresh = audit(self.root, BASELINE)
                self.assertEqual(fresh['status'], 'FAIL')
                self.assertFalse(fresh['checks']['published_actor_inventory_agrees'])
                write_evidence(self.root, self.root / EVIDENCE, fresh)
                result = verify(self.root)
                self.assertEqual(result['status'], 'FAIL')
                self.assertFalse(result['checks']['fresh_source_audit_passes'])
                self.assertTrue(result['checks']['saved_report_matches_fresh_source_audit'])

    def test_csv_cell_and_header_order_tampering_are_rejected(self):
        path = self.root / EVIDENCE / 'actors.csv'
        original = path.read_bytes()
        rows = list(csv.DictReader(io.StringIO(original.decode('utf-8'))))
        for changed_order in (False, True):
            with self.subTest(changed_order=changed_order):
                changed = [dict(row) for row in rows]
                fields = list(changed[0])
                if changed_order:
                    fields[0], fields[1] = fields[1], fields[0]
                else:
                    changed[0]['leaders'] = '17'
                stream = io.StringIO(newline='')
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(changed)
                path.write_bytes(stream.getvalue().encode('utf-8'))
                result = verify(self.root)
                self.assertEqual(result['status'], 'FAIL')
                self.assertFalse(result['checks']['actor_csv_matches_saved_typed_records_and_field_order'])

    def test_invalid_collection_sha_and_native_claim_are_rejected(self):
        self.alter_report(lambda saved: saved.update(baseline_commit='main'))
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['baseline_is_full_lowercase_commit_sha'])
        self.alter_report(lambda saved: saved.update(baseline_commit=BASELINE, native_tested=True))
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['saved_native_limits_remain_explicit'])

    def test_python_equal_scalar_type_change_does_not_mask_report_tampering(self):
        # True == 1 in Python, but a leader count must remain a numeric source fact.
        self.report['actors'][0]['leaders'] = True
        write_evidence(self.root, self.root / EVIDENCE, self.report)
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['saved_report_matches_fresh_source_audit'])

    def test_duplicate_evidence_keys_are_rejected(self):
        path = self.root / EVIDENCE / 'audit.json'
        raw = path.read_bytes()
        path.write_bytes(raw.replace(b'{', b'{"baseline_commit":"' + BASELINE.encode() + b'",', 1))
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn('Duplicate evidence key', result['details']['current_lifecycle_evidence_is_readable'])

    def test_absent_csv_cannot_be_qualified_by_a_valid_json_report(self):
        (self.root / EVIDENCE / 'actors.csv').unlink()
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['current_lifecycle_evidence_is_readable'])


if __name__ == '__main__':
    unittest.main()
