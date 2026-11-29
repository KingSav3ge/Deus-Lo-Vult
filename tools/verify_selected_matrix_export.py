"""Reopen a completed selected Imperial matrix and verify its source and output."""
import argparse
import csv
import hashlib
import io
import json
import os
import stat
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import BadZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.utils.cell import get_column_letter
from openpyxl.xml.constants import SHEET_MAIN_NS

import export_selected_matrix as matrix
from current_authoring import canonical, load, pin, require, resolve
from faction_authoring_v2 import unique_json

EXPORTER = 'tools/export_selected_matrix.py'
WORKSHEET, SHEET_DATA, ROW, CELL = (
    f'{{{SHEET_MAIN_NS}}}{name}' for name in ('worksheet', 'sheetData', 'row', 'c')
)
READ_DIRECTORY = (hasattr(os, 'O_DIRECTORY') and hasattr(os, 'O_NOFOLLOW')
                  and os.open in os.supports_dir_fd and os.stat in os.supports_dir_fd
                  and os.stat in os.supports_follow_symlinks and os.listdir in os.supports_fd)


def expected_cohort(root):
    contract, inputs = matrix.selected.load_readset(root)
    selection = matrix.selected.inspect_readset(contract, inputs)
    registry = matrix.read_registry(root)
    tables, facts = matrix.datasets(selection, inputs, registry)
    root, _, manifest = load(root)
    exporter = resolve(root, EXPORTER, manifest['files'][EXPORTER])
    require(exporter == Path(matrix.__file__).read_bytes(), 'Loaded exporter differs from the selected source')
    expected = {
        'schema': 'dlva-selected-imperial-matrix-export/1',
        'source_epoch': selection['source_epoch'],
        'native_faction_epoch': selection['native_faction_epoch'],
        'selected_preflight': selection['counts'],
        'registry': facts,
        'input_pins': {name: pin(body) for name, body in {**inputs, **registry}.items()},
        'owner_context_contract': matrix.selected.CONTRACT_PIN,
        'exporter_sha256': hashlib.sha256(exporter).hexdigest(),
        'sheet_counts': {name: len(rows) for name, rows in tables.items()},
        'semantic_sha256': hashlib.sha256(canonical(
            [(name, [list(row.items()) for row in rows]) for name, rows in tables.items()]
        )).hexdigest(),
        'runtime_verified': False,
        'historical_ownership_certified': False,
    }
    return tables, expected


def read_member(directory, name, size=None):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(name, flags, dir_fd=directory), 'rb') as stream:
        initial = os.fstat(stream.fileno())
        require(stat.S_ISREG(initial.st_mode), 'Export member is not a regular file: ' + name)
        require(size is None or initial.st_size == size, 'Export byte count differs: ' + name)
        raw = stream.read(initial.st_size + 1)
        state = matrix.file_state(initial)
        require(len(raw) == initial.st_size and matrix.file_state(os.fstat(stream.fileno())) == state,
                'Export member changed while reading: ' + name)
    return raw, state


def verify_physical_grid(sheet, height, width):
    """Check physical records before openpyxl can pad or clip the grid."""
    columns = [get_column_letter(i) for i in range(1, width + 1)]
    stack = []
    seen_grid = False
    row = col = 0
    with sheet._get_source() as xml:
        for event, element in ET.iterparse(xml, events=('start', 'end')):
            if event == 'start':
                parent = stack[-1].tag if stack else None
                if element.tag == SHEET_DATA:
                    require(parent == WORKSHEET and not seen_grid,
                            'Workbook sheet data differs: ' + sheet.title)
                    seen_grid = True
                elif element.tag == ROW or parent == SHEET_DATA:
                    row += 1
                    col = 0
                    require(parent == SHEET_DATA and element.tag == ROW
                            and row <= height and element.get('r') == str(row),
                            f'Workbook row differs: {sheet.title} row {row}')
                elif element.tag == CELL or parent == ROW:
                    col += 1
                    require(parent == ROW and element.tag == CELL and col <= width
                            and element.get('r') == f'{columns[col - 1]}{row}',
                            f'Workbook cell differs: {sheet.title} row {row} column {col}')
                stack.append(element)
            else:
                if element.tag == ROW:
                    require(col == width, f'Workbook cell count differs: {sheet.title} row {row}')
                stack.pop()
                if stack:
                    stack[-1].remove(element)
    require(seen_grid and row == height, 'Workbook row count differs: ' + sheet.title)


def verify_captured_tables(payload, tables):
    with io.BytesIO(payload[matrix.WORKBOOK]) as binary:
        workbook = load_workbook(binary, read_only=True, data_only=False)
        try:
            require(workbook.sheetnames == list(tables), 'Workbook sheet order or coverage differs')
            for name, rows in tables.items():
                plain = [matrix.text_row(row) for row in rows]
                require(matrix.csv_rows(payload[matrix.filename(name)]) == plain,
                        'CSV values differ: ' + name)
                sheet = workbook[name]
                headers = list(plain[0])
                height, width = len(rows) + 1, len(headers)
                require((sheet.max_row, sheet.max_column) == (height, width), 'Workbook dimensions differ: ' + name)
                verify_physical_grid(sheet, height, width)
                cells = iter(sheet.iter_rows(min_row=1, max_row=height, min_col=1, max_col=width))
                require([cell.value for cell in next(cells, ())] == headers, 'Workbook headers differ: ' + name)
                for number, row in enumerate(plain, 2):
                    cells_row = next(cells, ())
                    require(len(cells_row) == width, f'Workbook decoded row width differs: {name} row {number}')
                    require(all(matrix.workbook_value_matches(cell, row[field])
                                for cell, field in zip(cells_row, headers)),
                            f'Workbook value differs: {name} row {number}')
                require(next(cells, None) is None, 'Workbook decoded row count differs: ' + name)
        finally:
            workbook.close()


def verify(root, output):
    root = Path(root).resolve()
    output = Path(output)
    require(not output.is_symlink(), 'Export directory symlink refused')
    output = output.resolve()
    require(root != output and root not in output.parents and output not in root.parents,
            'Export directory must be separate from the source tree')
    require(READ_DIRECTORY, 'Directory-relative export verification is unavailable')
    directory = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        initial = os.fstat(directory)
        require(matrix.RECEIPT in os.listdir(directory), 'Completion receipt is missing')
        receipt_raw, receipt_state = read_member(directory, matrix.RECEIPT)
        receipt = unique_json(receipt_raw)
        tables, expected = expected_cohort(root)
        require(type(receipt) is dict and set(receipt) == set(expected) | {'output_pins'},
                'Completion receipt fields differ')
        for name, value in expected.items():
            require(canonical(receipt[name]) == canonical(value), 'Completion receipt differs: ' + name)
        names = {matrix.filename(sheet) for sheet in tables} | {matrix.WORKBOOK}
        output_pins = receipt['output_pins']
        require(type(output_pins) is dict and set(output_pins) == names, 'Completion receipt output paths differ')
        require(set(os.listdir(directory)) == names | {matrix.RECEIPT}, 'Export directory entries differ')

        states = {matrix.RECEIPT: receipt_state}
        payload = {}
        for name in sorted(names):
            declared = output_pins[name]
            require(type(declared) is dict and set(declared) == {'bytes', 'sha256'}
                    and type(declared['bytes']) is int and declared['bytes'] > 0,
                    'Invalid output pin: ' + name)
            raw, states[name] = read_member(directory, name, declared['bytes'])
            require(pin(raw) == declared, 'Export hash differs: ' + name)
            payload[name] = raw
        verify_captured_tables(payload, tables)

        for name, state in states.items():
            current = os.stat(name, dir_fd=directory, follow_symlinks=False)
            require(matrix.file_state(current) == state, 'Export entry changed during verification: ' + name)
        require(set(os.listdir(directory)) == names | {matrix.RECEIPT}, 'Export directory entries changed')
        require(os.path.samestat(initial, output.lstat()), 'Export directory identity changed')
    finally:
        os.close(directory)
    return {
        'status': 'PASS_SELECTED_MATRIX_EXPORT_VERIFIED_ONLY',
        'source_epoch': expected['source_epoch'],
        'semantic_sha256': expected['semantic_sha256'],
        'completion_receipt': pin(receipt_raw),
        'output_files_verified': len(names),
        'sheet_counts': expected['sheet_counts'],
        'runtime_verified': False,
        'historical_ownership_certified': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=matrix.selected.ROOT)
    parser.add_argument('--output', type=Path, required=True, help='separate completed exporter output directory')
    args = parser.parse_args()
    try:
        report = verify(args.root, args.output)
    except (OSError, ValueError, KeyError, IndexError, TypeError, csv.Error, ET.ParseError,
            BadZipFile, InvalidFileException) as error:
        print(json.dumps({'status': 'FAIL_SELECTED_MATRIX_EXPORT_VERIFICATION', 'reason': str(error)}))
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
