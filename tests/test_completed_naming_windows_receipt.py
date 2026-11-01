"""Receipt scope validation; no Windows execution is claimed by these tests."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
sys.path.insert(0, str(ROOT))
from prototypes.political_allegiance.legacy_source6_receipt import completed_naming_windows_receipt


class CompletedNamingReceipt(unittest.TestCase):
    def setUp(self):
        self.receipt = json.loads((ROOT/'prototypes/political_allegiance/fixtures/qualified-source6-Windows.json').read_bytes())

    def test_exact_attributed_completed_receipt_is_accepted(self):
        self.assertTrue(completed_naming_windows_receipt(self.receipt))

    def test_changed_pin_counts_hash_or_numeric_boolean_rejects(self):
        for key, value in [('commit', '0'*40), ('naming_tests', 18), ('native_files', 390),
                           ('LFS_pointers', False), ('preflight_sha256', '0'*64)]:
            with self.subTest(key=key):
                row = copy.deepcopy(self.receipt)
                row['qualified_final_naming_source'][key] = value
                with self.assertRaises(ValueError):
                    completed_naming_windows_receipt(row)

    def test_receipt_cannot_imply_full_suite_gameplay_or_another_GUI_run(self):
        for section, key in [('qualified_final_naming_source', 'full_Windows_suite_claimed'),
                             ('qualified_final_naming_source', 'exact_final_folder_GUI_rerun'),
                             (None, 'native_game_tested')]:
            row = copy.deepcopy(self.receipt)
            (row[section] if section else row)[key] = True
            with self.assertRaises(ValueError):
                completed_naming_windows_receipt(row)

    def test_different_edition_or_desktop_launcher_pin_rejects(self):
        row = copy.deepcopy(self.receipt)
        row['current_edition'] = '2026.10.31.7'
        with self.assertRaises(ValueError):
            completed_naming_windows_receipt(row)
        row = copy.deepcopy(self.receipt)
        row['desktop_current']['launcher_pin'] = 'e39441e0552e20cfdfa2eb29151af509b75e2e60'
        with self.assertRaises(ValueError):
            completed_naming_windows_receipt(row)
