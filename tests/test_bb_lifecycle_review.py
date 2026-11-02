"""Offline reference tests. Set DLVA_BB_SOURCE to the pinned private donor."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
import stage_bb_lifecycle_review as subject


@unittest.skipUnless(os.environ.get('DLVA_BB_SOURCE'), 'private donor not supplied')
class BBLifecycleReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path(os.environ['DLVA_BB_SOURCE'])
        cls.data = cls.source.read_bytes()
        cls.result, cls.receipt = subject.build(cls.data)

    def test_reproduces_existing_reviewed_result(self):
        self.assertEqual(subject.sha(self.result), subject.RESULT_SHA256)
        self.assertTrue(self.receipt['both_composition_orders_identical'])
        self.assertEqual(self.receipt['monitor_count'], 604)
        self.assertEqual(self.receipt['unchanged_monitor_contents'], 577)

    def test_unselected_effects_and_declared_identities_preserved(self):
        before = subject.inspect_script(self.data, 'before')
        after = subject.inspect_script(self.result, 'after')
        self.assertEqual(set(before['declarations']), set(after['declarations']))
        for key in before['references']:
            if key != 'counter_reads':
                self.assertEqual(before['references'][key], after['references'][key], key)
        for original, revised in zip(before['programs'], after['programs']):
            if original['code_sha256'] != revised['code_sha256']:
                fixed, count = subject.GUARD.subn(r'\1heir\2', original['text'])
                self.assertEqual(count, 1)
                self.assertEqual(fixed, revised['text'])

    def test_stale_source_and_repeat_application_fail_closed(self):
        for data in [self.data+b'\n', self.result, b'']:
            with self.assertRaises(subject.PortError):
                subject.build(data)

    def test_undeclared_replacement_is_rejected(self):
        with self.assertRaisesRegex(subject.PortError, 'Replacement must be declared'):
            subject.correct_heir_guards(self.data.replace(b'declare_counter franceheir', b'declare_counter absentheir'))

    def test_existing_old_counter_producer_is_rejected(self):
        with self.assertRaisesRegex(subject.PortError, 'source-local producer'):
            subject.correct_heir_guards(self.data.replace(b'set_counter franceheir 1', b'set_counter francehheir 1'))

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)/'existing'
            output.mkdir()
            marker = output/'keep'
            marker.write_bytes(b'user work')
            with self.assertRaises(subject.PortError):
                subject.stage(self.source, output)
            self.assertEqual(marker.read_bytes(), b'user work')

    def test_cli_stages_inert_receipt_and_never_writes_source(self):
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)/'new'
            result = subprocess.run([sys.executable, '-B', subject.__file__, '--source', str(self.source),
                                     '--output', str(output)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            receipt = json.loads((output/'SOURCE-RECEIPT.json').read_text())
            self.assertFalse(receipt['native_activation_allowed'])
            self.assertFalse(receipt['runtime_tested'])
            self.assertEqual(sorted(p.name for p in output.iterdir()),
                             ['SOURCE-RECEIPT.json', 'bb-lifecycle-review.patch', 'bb-lifecycle.reference-candidate.txt'])
            self.assertEqual((output/'bb-lifecycle.reference-candidate.txt').read_bytes(), self.result)
            self.assertEqual(self.source.read_bytes(), self.data)


if __name__ == '__main__':
    unittest.main()
