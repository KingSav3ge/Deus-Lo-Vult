import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from itertools import islice
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from openpyxl.worksheet._read_only import ReadOnlyWorksheet

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verify_selected_matrix_export as verifier

matrix = verifier.matrix
SHEET_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def rewrite_first_worksheet(workbook, edit):
    archive = io.BytesIO()
    with ZipFile(io.BytesIO(workbook)) as original, ZipFile(archive, 'w') as altered:
        for name in original.namelist():
            body = original.read(name)
            if name == 'xl/worksheets/sheet1.xml':
                doc = ET.fromstring(body)
                edit(doc)
                body = ET.tostring(doc)
            altered.writestr(name, body)
    return archive.getvalue()


class SelectedMatrixVerifier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix='dlva-matrix-verifier-tests-')
        cls.addClassCleanup(temp.cleanup)
        cls.orig = Path(temp.name) / 'exported'
        matrix.export(ROOT, cls.orig)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='dlva-matrix-verifier-case-')
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / 'matrix'
        shutil.copytree(self.orig, self.out)
        self.receipt_path = self.out / matrix.RECEIPT

    def receipt(self):
        return json.loads(self.receipt_path.read_bytes())

    def write_receipt(self, value):
        self.receipt_path.write_text(json.dumps(value), encoding='utf-8')

    def repin_output(self, name):
        receipt = self.receipt()
        receipt['output_pins'][name] = verifier.pin((self.out / name).read_bytes())
        self.write_receipt(receipt)

    def test_verifies_genuine_export_without_writing_to_it(self):
        before = {p.name: p.read_bytes() for p in self.out.iterdir()}
        result = verifier.verify(ROOT, self.out)
        self.assertEqual(result['status'], 'PASS_SELECTED_MATRIX_EXPORT_VERIFIED_ONLY')
        self.assertEqual(result['output_files_verified'], 11)
        self.assertEqual(result['sheet_counts']['Current Holdings'], 1613)
        self.assertEqual(result['completion_receipt'], verifier.pin(before[matrix.RECEIPT]))
        self.assertFalse(result['runtime_verified'])
        self.assertEqual({p.name: p.read_bytes() for p in self.out.iterdir()}, before)

    def test_cli_does_not_write_when_tmpdir_is_source_or_export(self):
        def directory_state(path):
            info = path.stat()
            return (info.st_dev, info.st_ino, info.st_mode, info.st_mtime_ns, info.st_ctime_ns,
                    sorted(entry.name for entry in path.iterdir()))

        for temp_root in (ROOT, self.out):
            with self.subTest(tmpdir=temp_root):
                before = {p: directory_state(p) for p in (ROOT, self.out)}
                run = subprocess.run(
                    [sys.executable, '-B', str(ROOT / 'tools/verify_selected_matrix_export.py'),
                     '--root', str(ROOT), '--output', str(self.out)],
                    env={**os.environ, 'TMPDIR': str(temp_root)},
                    capture_output=True, text=True,
                )
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertEqual(json.loads(run.stdout)['status'], 'PASS_SELECTED_MATRIX_EXPORT_VERIFIED_ONLY')
                self.assertEqual({p: directory_state(p) for p in (ROOT, self.out)}, before)

    def test_requires_a_completion_receipt(self):
        self.receipt_path.unlink()
        with self.assertRaisesRegex(ValueError, 'Completion receipt is missing'):
            verifier.verify(ROOT, self.out)

    def test_refuses_missing_or_foreign_directory_entries(self):
        file = self.out / 'current_holdings.csv'
        saved = file.read_bytes()
        file.unlink()
        with self.assertRaisesRegex(ValueError, 'Export directory entries differ'):
            verifier.verify(ROOT, self.out)
        file.write_bytes(saved)
        (self.out / 'foreign.txt').write_text('foreign', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Export directory entries differ'):
            verifier.verify(ROOT, self.out)

    def test_refuses_unexpected_receipt_paths_and_stale_authority(self):
        for field, value in (('source_epoch', 'historical_editor'),
                             ('exporter_sha256', '0' * 64),
                             ('runtime_verified', 0)):
            with self.subTest(field=field):
                receipt = json.loads((self.orig / matrix.RECEIPT).read_bytes())
                receipt[field] = value
                self.write_receipt(receipt)
                with self.assertRaisesRegex(ValueError, 'Completion receipt differs: ' + field):
                    verifier.verify(ROOT, self.out)
        receipt = json.loads((self.orig / matrix.RECEIPT).read_bytes())
        receipt['output_pins']['../foreign.csv'] = receipt['output_pins'].pop('current_holdings.csv')
        self.write_receipt(receipt)
        with self.assertRaisesRegex(ValueError, 'Completion receipt output paths differ'):
            verifier.verify(ROOT, self.out)

    def test_refuses_an_altered_or_merely_repinned_csv(self):
        name = 'current_holdings.csv'
        path = self.out / name
        body = path.read_bytes()
        self.assertIn(b'Shropshire_Province', body)
        path.write_bytes(body.replace(b'Shropshire_Province', b'Shropshire_Provinzz', 1))
        with self.assertRaisesRegex(ValueError, 'Export hash differs: ' + name):
            verifier.verify(ROOT, self.out)
        self.repin_output(name)
        with self.assertRaisesRegex(ValueError, 'CSV values differ: Current Holdings'):
            verifier.verify(ROOT, self.out)

    def test_refuses_a_repinned_formula_in_the_workbook(self):
        path = self.out / matrix.WORKBOOK

        def add_formula(doc):
            cell = doc.find(f".//{SHEET_NS}c[@r='A2']")
            cell.clear()
            cell.set('r', 'A2')
            ET.SubElement(cell, SHEET_NS + 'f').text = '1'

        path.write_bytes(rewrite_first_worksheet(path.read_bytes(), add_formula))
        self.repin_output(matrix.WORKBOOK)
        with self.assertRaisesRegex(ValueError, 'Workbook value differs: Faction Matrix row 2'):
            verifier.verify(ROOT, self.out)

    def test_refuses_a_symlink_in_place_of_a_pinned_payload(self):
        name = 'current_holdings.csv'
        path = self.out / name
        path.unlink()
        path.symlink_to(self.orig / name)
        with self.assertRaises(OSError):
            verifier.verify(ROOT, self.out)


class WorkbookGridVerification(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='dlva-worksheet-test-')
        self.addCleanup(temp.cleanup)
        stage = Path(temp.name)
        self.tables = {'Example': [{'actor': 'england', 'note': 'first'},
                                   {'actor': 'france', 'note': ''}]}
        matrix.write_tables(stage, self.tables)
        self.payload = {p.name: p.read_bytes() for p in stage.iterdir()}

    def check_grid_refusal(self, edit, reason):
        def edit_grid(doc):
            dimension = doc.find(SHEET_NS + 'dimension')
            self.assertEqual(dimension.attrib, {'ref': 'A1:B3'})
            edit(doc.find(SHEET_NS + 'sheetData'))
            self.assertEqual(dimension.attrib, {'ref': 'A1:B3'})

        altered = rewrite_first_worksheet(self.payload[matrix.WORKBOOK], edit_grid)
        payload = {**self.payload, matrix.WORKBOOK: altered}
        with self.assertRaisesRegex(ValueError, reason):
            verifier.verify_captured_tables(payload, self.tables)

    def test_genuine_grid_includes_an_empty_cell(self):
        verifier.verify_captured_tables(self.payload, self.tables)

    def test_shortened_worksheet_is_refused(self):
        self.check_grid_refusal(lambda grid: grid.remove(grid[-1]), 'Workbook row count differs: Example')

    def test_shortened_decoded_iterator_is_refused(self):
        iter_rows = ReadOnlyWorksheet.iter_rows

        def truncated(sheet, **bounds):
            self.assertEqual(bounds, {'min_row': 1, 'max_row': 3, 'min_col': 1, 'max_col': 2})
            return islice(iter_rows(sheet, **bounds), 2)

        with patch.object(ReadOnlyWorksheet, 'iter_rows', truncated):
            with self.assertRaisesRegex(ValueError, 'Workbook decoded row width differs: Example row 3'):
                verifier.verify_captured_tables(self.payload, self.tables)

    def test_extra_row_beyond_declared_dimension_is_refused(self):
        def append(grid):
            row = ET.SubElement(grid, SHEET_NS + 'row', {'r': '4'})
            ET.SubElement(row, SHEET_NS + 'c', {'r': 'A4', 't': 'inlineStr'})
            ET.SubElement(row, SHEET_NS + 'c', {'r': 'B4', 't': 'inlineStr'})

        self.check_grid_refusal(append, 'Workbook row differs: Example row 4')

    def test_shortened_row_is_refused_even_when_missing_cell_is_empty(self):
        self.check_grid_refusal(lambda grid: grid[-1].remove(grid[-1][-1]),
                                'Workbook cell count differs: Example row 3')

    def test_extra_cell_beyond_declared_dimension_is_refused(self):
        self.check_grid_refusal(
            lambda grid: ET.SubElement(grid[-1], SHEET_NS + 'c', {'r': 'C3', 't': 'inlineStr'}),
            'Workbook cell differs: Example row 3 column 3',
        )


if __name__ == '__main__':
    unittest.main()
