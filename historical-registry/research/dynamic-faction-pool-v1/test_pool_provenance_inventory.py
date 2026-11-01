"""Require complete Git-source provenance in full frozen and cold verification."""
import copy
import hashlib
from pathlib import Path
import unittest
from unittest.mock import patch

import verify_pool
from test_pool_cold_build import build_cold, cold_inputs, windows_text_defaults

ROOT = verify_pool.ROOT
CHECK = 'downloaded_source_matches_git_blob_and_sha256_receipts'


def reported_mutations(receipt, root=ROOT):
    raw = (root / 'source_inputs/DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx').read_bytes()
    workbook_row = {'path': 'DLVA_Nine_Campaign_Faction_Rosters_v1.xlsx', 'bytes': len(raw),
                    'sha256': hashlib.sha256(raw).hexdigest(),
                    'git_blob_sha': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}
    missing, empty, duplicate, unexpected = [copy.deepcopy(receipt) for _ in range(4)]
    missing['files'] = [row for row in missing['files'] if row['path'] != 'repository-manifest.json']
    empty['files'] = []
    duplicate['files'].append(copy.deepcopy(duplicate['files'][0]))
    unexpected['files'].append(workbook_row)
    return [('missing', missing), ('empty', empty), ('duplicate', duplicate), ('unexpected_workbook', unexpected)]


class ProvenanceInventoryTests(unittest.TestCase):
    def setUp(self):
        self.receipt = verify_pool.read(ROOT / 'source_inputs/source-receipt.json')

    def full_verify_with_receipt(self, receipt, root=ROOT):
        original_read = verify_pool.read
        receipt_path = root / 'source_inputs/source-receipt.json'
        before = receipt_path.read_bytes()

        def candidate_read(path):
            return copy.deepcopy(receipt) if path == receipt_path else original_read(path)

        with patch.object(verify_pool, 'read', candidate_read):
            report = verify_pool.verify(root)
        self.assertEqual(before, receipt_path.read_bytes())
        self.assertTrue(report['checks']['uploaded_workbook_sha256_preserved'])
        return report

    def rejected_in_full_verifier(self, receipt, root=ROOT):
        report = self.full_verify_with_receipt(receipt, root)
        self.assertEqual('FAIL', report['status'])
        self.assertFalse(report['checks'][CHECK])
        self.assertEqual([CHECK], [name for name, passed in report['checks'].items() if not passed])

    def test_complete_reordered_inventory_passes_full_verifier(self):
        self.receipt['files'].reverse()
        report = self.full_verify_with_receipt(self.receipt)
        self.assertEqual(('PASS', 33, 33), (report['status'], report['checks_passed'], report['checks_total']))

    def test_reported_missing_empty_duplicate_unexpected_receipts_fail_full_verifier(self):
        for name, receipt in reported_mutations(self.receipt):
            with self.subTest(name=name):
                self.rejected_in_full_verifier(receipt)

    def test_four_rows_still_require_unique_exact_paths(self):
        cases = []
        duplicate = copy.deepcopy(self.receipt)
        duplicate['files'][-1] = copy.deepcopy(duplicate['files'][0])
        cases.append(('same_count_duplicate', duplicate))
        unexpected = reported_mutations(self.receipt)[-1][1]
        unexpected['files'].pop(0)
        cases.append(('same_count_unexpected_workbook', unexpected))
        for name, receipt in cases:
            with self.subTest(name=name):
                self.assertEqual(4, len(receipt['files']))
                self.rejected_in_full_verifier(receipt)

    def test_bad_row_shapes_and_types_fail_before_payload_reads(self):
        cases = []
        for value in (None, {}, 'files'):
            receipt = copy.deepcopy(self.receipt); receipt['files'] = value; cases.append(receipt)
        for value in (None, 'row'):
            receipt = copy.deepcopy(self.receipt); receipt['files'][0] = value; cases.append(receipt)
        receipt = copy.deepcopy(self.receipt); del receipt['files'][0]['bytes']; cases.append(receipt)
        receipt = copy.deepcopy(self.receipt); receipt['files'][0]['unclassified'] = True; cases.append(receipt)
        for field, values in [('bytes', (True, 4807.0, '4807', -1)),
                              ('sha256', (None, 'bad', 'A' * 64)),
                              ('git_blob_sha', (None, 'bad', 'A' * 40)),
                              ('path', (None, ['repository-manifest.json']))]:
            for value in values:
                receipt = copy.deepcopy(self.receipt); receipt['files'][0][field] = value; cases.append(receipt)
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('payload read before inventory validation')):
            for receipt in cases:
                with self.subTest(receipt=receipt):
                    self.assertFalse(verify_pool.downloaded_sources_match_receipt(ROOT, receipt))

    def test_size_and_digest_claim_mismatches_fail_full_verifier(self):
        for field, value in [('bytes', self.receipt['files'][0]['bytes'] + 1),
                             ('sha256', '0' * 64), ('git_blob_sha', '0' * 40)]:
            with self.subTest(field=field):
                receipt = copy.deepcopy(self.receipt); receipt['files'][0][field] = value
                self.rejected_in_full_verifier(receipt)

    def test_cold_generated_output_retains_all_four_receipt_negative_controls(self):
        with cold_inputs() as root:
            self.assertFalse((root / 'faction_research_pool.json').exists())
            with windows_text_defaults():
                build_cold(root)
                receipt = verify_pool.read(root / 'source_inputs/source-receipt.json')
                control = verify_pool.verify(root)
                self.assertEqual(('PASS', 33, 33),
                                 (control['status'], control['checks_passed'], control['checks_total']))
                for name, altered in reported_mutations(receipt, root):
                    with self.subTest(name=name):
                        self.rejected_in_full_verifier(altered, root)


if __name__ == '__main__':
    unittest.main(verbosity=2)
