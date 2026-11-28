"""Regression checks for stale and inconsistent matrix delivery detection."""
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_current_matrix import INPUTS, MATRIX, verify


class CurrentMatrixVerification(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-matrix-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in (*INPUTS, 'Ascendance_AI/matrix/create_matrix.py'):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)
        shutil.copytree(ROOT / MATRIX, self.root / MATRIX)

    def test_current_export_passes_without_git_metadata(self):
        result = verify(self.root)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(result['counts']['Faction Matrix'], 93)
        self.assertEqual(result['counts']['Registry Links'], 366)
        self.assertEqual(result['counts']['Historical Phases'], 42)
        self.assertEqual(result['counts']['Historical Sources'], 110)
        self.assertFalse((self.root / '.git').exists())

    def test_historical_verification_opens_the_receipt_once(self):
        receipt = self.root / MATRIX / 'SOURCE_RECEIPT.json'
        original_open = Path.open
        receipt_opens = []

        def track_open(path, *args, **kwargs):
            if path == receipt:
                receipt_opens.append(path)
            return original_open(path, *args, **kwargs)

        with patch.object(Path, 'open', track_open):
            result = verify(self.root, retained_history=True)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(receipt_opens, [receipt])

        receipt.write_bytes(b'{')
        receipt_opens.clear()
        with patch.object(Path, 'open', track_open):
            result = verify(self.root, retained_history=True)
        self.assertEqual(result['status'], 'FAIL', result)
        self.assertEqual(receipt_opens, [receipt])
        self.assertEqual(result['details']['all_required_data_readable'],
                         'Historical replay requires the retained editor matrix source receipt')

    def test_historical_cli_pins_receipt_and_refuses_matrix_override(self):
        command = [
            sys.executable, '-B', str(ROOT / 'tools/verify_current_matrix.py'),
            '--historical-root', str(self.root),
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report['source_scope'], 'retained_historical_editor_matrix')
        self.assertTrue(all(report['checks'].values()))

        receipt = self.root / MATRIX / 'SOURCE_RECEIPT.json'
        receipt.write_bytes(receipt.read_bytes() + b'\n')
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('retained editor matrix source receipt',
                      json.loads(result.stdout)['details']['all_required_data_readable'])

        result = subprocess.run([*command, '--matrix', str(self.root / MATRIX)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn('cannot take --matrix', result.stderr)

    def test_stale_registry_input_is_rejected(self):
        path = self.root / 'historical-registry/tables/sources.csv'
        path.write_bytes(path.read_bytes() + b'\n')
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['all_input_fingerprints_current'])

    def test_directed_preference_corruption_is_rejected(self):
        path = self.root / MATRIX / 'directed_relations.csv'
        with path.open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        rows[0]['preference'] = 'UNCONDITIONAL_WAR'
        with path.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['all_directed_preferences_match_source'])

    def test_matching_directed_scope_corruption_is_rejected(self):
        matrix = self.root / MATRIX
        csv_path = matrix / 'directed_relations.csv'
        with csv_path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            rows = list(reader)
        row = rows[0]
        wrong_scope = 'all_profiles; stance/strength/truce/alliance guards are advisory'
        workbook_path = matrix / 'Ascendance_Current_Personality_Matrix.xlsx'
        workbook = load_workbook(workbook_path)
        try:
            scope_cell = workbook['Directed Relations'].cell(2, fields.index('scope') + 1)
            self.assertEqual(scope_cell.value, row['scope'])
            scope_cell.value = row['scope'] = wrong_scope
            workbook.save(workbook_path)
        finally:
            workbook.close()
        with csv_path.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL', result)
        self.assertTrue(result['checks']['every_workbook_data_cell_matches_csv'])
        self.assertEqual([name for name, good in result['checks'].items() if not good],
                         ['all_directed_preferences_match_source'])
        self.assertEqual(result['details']['all_directed_preferences_match_source'],
                         [[row['observer_id'], row['target_id']]])

    def test_workbook_cell_corruption_is_rejected(self):
        path = self.root / MATRIX / 'Ascendance_Current_Personality_Matrix.xlsx'
        workbook = load_workbook(path)
        workbook['Faction Matrix']['B2'] = 'Unrelated replacement'
        workbook.save(path)
        workbook.close()
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['every_workbook_data_cell_matches_csv'])

    def test_dropped_input_fingerprint_is_rejected(self):
        path = self.root / MATRIX / 'SOURCE_RECEIPT.json'
        receipt = json.loads(path.read_text())
        del receipt['files']['historical-registry/faction-registry.json']
        path.write_text(json.dumps(receipt))
        result = verify(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['all_input_fingerprints_current'])


if __name__ == '__main__':
    unittest.main()
