"""Run both full verifiers with only the named parsed receipt inventory changed."""
import copy
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from audit_receipts import PACKETS, REPO, load_checker


class ReceiptInventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = []
        for label, folder, field, check, pin in PACKETS:
            module = load_checker(REPO, folder)
            cls.cases.append((label, module, field, check, module.load_model()))

    def run_model(self, module, model, repo=REPO):
        with patch.object(module, 'load_model', return_value=model):
            return module.verify(root=module.ROOT, repo=repo)

    def assert_rejected(self, module, model, check, repo=REPO):
        result = self.run_model(module, model, repo)
        self.assertEqual('FAIL', result['status'])
        self.assertEqual([check], [k for k, value in result['checks'].items() if not value])
        self.assertEqual(result['checks_total'] - 1, result['checks_passed'])

    def test_original_and_reordered_full_verifiers_pass(self):
        for label, module, field, check, original in self.cases:
            for reorder in (False, True):
                with self.subTest(packet=label, reorder=reorder):
                    model = copy.deepcopy(original)
                    if reorder:
                        model['source-receipt'][field].reverse()
                    result = self.run_model(module, model)
                    self.assertEqual('PASS', result['status'])
                    self.assertEqual(19 if label == 'identity' else 20, result['checks_passed'])

    def test_empty_and_each_deleted_row_reject_in_full_verifiers(self):
        for label, module, field, check, original in self.cases:
            rows = original['source-receipt'][field]
            variants = [[]] + [rows[:i] + rows[i + 1:] for i in range(len(rows))]
            for i, changed in enumerate(variants):
                with self.subTest(packet=label, case=i):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field] = copy.deepcopy(changed)
                    self.assert_rejected(module, model, check)

    def test_duplicate_append_and_same_count_duplicate_reject(self):
        for label, module, field, check, original in self.cases:
            rows = original['source-receipt'][field]
            for changed in (rows + [rows[0]], rows[:-1] + [rows[0]]):
                with self.subTest(packet=label, count=len(changed)):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field] = copy.deepcopy(changed)
                    self.assert_rejected(module, model, check)

    def test_unexpected_and_same_count_replacement_have_valid_physical_hashes(self):
        path = 'historical-registry/tables/sources.csv'
        raw = (REPO / path).read_bytes()
        extra = {'path': path, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        for label, module, field, check, original in self.cases:
            rows = original['source-receipt'][field]
            for changed in (rows + [extra], rows[:-1] + [extra]):
                with self.subTest(packet=label, count=len(changed)):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field] = copy.deepcopy(changed)
                    self.assert_rejected(module, model, check)

    def test_non_list_and_missing_inventory_reject(self):
        for label, module, field, check, original in self.cases:
            for changed in (None, {}, '', False, 3):
                with self.subTest(packet=label, value=changed):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field] = changed
                    self.assert_rejected(module, model, check)
            model = copy.deepcopy(original)
            del model['source-receipt'][field]
            self.assert_rejected(module, model, check)

    def test_strict_row_schema_rejects_missing_extra_or_non_mapping_rows(self):
        for label, module, field, check, original in self.cases:
            row = original['source-receipt'][field][0]
            variants = [None, [], '', row | {'extra': 'not in schema'}]
            variants += [{k: v for k, v in row.items() if k != omit} for omit in row]
            for i, changed in enumerate(variants):
                with self.subTest(packet=label, case=i):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field][0] = changed
                    self.assert_rejected(module, model, check)

    def test_bytes_are_nonnegative_integers_excluding_booleans(self):
        for label, module, field, check, original in self.cases:
            for value in (True, False, -1, 1.0, '704846', None):
                with self.subTest(packet=label, value=value):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field][0]['bytes'] = value
                    self.assert_rejected(module, model, check)

    def test_path_and_lowercase_sha256_types_and_format_are_strict(self):
        variants = [('path', None), ('path', 7), ('path', []),
                    ('sha256', None), ('sha256', 1), ('sha256', []),
                    ('sha256', 'a' * 63), ('sha256', 'g' * 64), ('sha256', 'A' * 64)]
        for label, module, field, check, original in self.cases:
            for key, value in variants:
                with self.subTest(packet=label, field=key, value=value):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field][0][key] = value
                    self.assert_rejected(module, model, check)

    def test_well_formed_but_wrong_bytecounts_or_hashes_reject(self):
        for label, module, field, check, original in self.cases:
            row = original['source-receipt'][field][0]
            for key, value in (('bytes', row['bytes'] + 1), ('sha256', '0' * 64)):
                with self.subTest(packet=label, field=key):
                    model = copy.deepcopy(original)
                    model['source-receipt'][field][0][key] = value
                    self.assert_rejected(module, model, check)

    def test_entire_inventory_is_validated_before_fingerprint_payload_reads(self):
        for label, module, field, check, original in self.cases:
            model = copy.deepcopy(original)
            # A malformed LAST row must prevent reads of valid earlier rows too.
            model['source-receipt'][field][-1]['bytes'] = True
            with self.subTest(packet=label), patch.object(Path, 'read_bytes', side_effect=AssertionError('early payload read')) as spy:
                self.assert_rejected(module, model, check)
                spy.assert_not_called()

    def test_missing_or_changed_payloads_reject_without_editing_original_inputs(self):
        for label, module, field, check, original in self.cases:
            with self.subTest(packet=label), tempfile.TemporaryDirectory() as temp:
                repo = Path(temp)
                for row in original['source-receipt'][field]:
                    target = repo / row['path']
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(REPO / row['path'], target)
                # These inputs are only fingerprinted, not parsed by the other checks.
                target = repo / (original['source-receipt'][field][-1]['path'] if label == 'identity'
                                 else 'Ascendance_AI/build.py')
                target.write_bytes(target.read_bytes() + b'\n')
                self.assert_rejected(module, copy.deepcopy(original), check, repo)
                target.unlink()
                self.assert_rejected(module, copy.deepcopy(original), check, repo)


if __name__ == '__main__':
    unittest.main(verbosity=2)
