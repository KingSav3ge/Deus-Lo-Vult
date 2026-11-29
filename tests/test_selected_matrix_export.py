import csv
import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import export_selected_matrix as matrix


class SelectedMatrixExport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        contract, cls.inputs = matrix.selected.load_readset(ROOT)
        cls.preflight = matrix.selected.inspect_readset(contract, cls.inputs)
        cls.registry = matrix.read_registry(ROOT)
        cls.tables, _ = matrix.datasets(cls.preflight, cls.inputs, cls.registry)

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='dlva-matrix-export-')
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / 'new'

    def test_full_export_reproduces_semantics_and_cell_agreement(self):
        link = matrix.os.link
        seals = []

        def observe(src, name, **kwargs):
            if name == matrix.RECEIPT:
                staged = json.loads(Path(src).read_bytes())
                expected = staged['output_pins']
                self.assertEqual({p.name for p in self.out.iterdir()}, set(expected))
                self.assertEqual({n: matrix.pin((self.out / n).read_bytes()) for n in expected}, expected)
                seals.append(name)
            return link(src, name, **kwargs)

        with patch.object(matrix.os, 'link', observe):
            receipt = matrix.export(ROOT, self.out)
        self.assertEqual(seals, [matrix.RECEIPT])
        second = self.out.with_name('second')
        again = matrix.export(ROOT, second)
        self.assertEqual(receipt['semantic_sha256'], again['semantic_sha256'])
        self.assertEqual(receipt['input_pins'], again['input_pins'])
        self.assertEqual(receipt['selected_preflight']['profile_joins'], 92)
        self.assertEqual(receipt['registry']['actor_reference_links'], 119)
        self.assertEqual(receipt['registry']['reviewed_legacy_link_rows'], 15)
        self.assertEqual(receipt['sheet_counts']['Current Holdings'], 1613)
        self.assertEqual(receipt['sheet_counts']['Directed Relations'], 8556)
        self.assertEqual(len(receipt['sheet_counts']), 10)
        self.assertEqual(json.loads((self.out / 'SOURCE_RECEIPT.json').read_bytes()), receipt)
        for name, expected in receipt['output_pins'].items():
            self.assertEqual(matrix.pin((self.out / name).read_bytes()), expected)
        for table in self.tables:
            name = matrix.filename(table)
            self.assertEqual((self.out / name).read_bytes(), (second / name).read_bytes())
        matrix.verify_tables(self.out, self.tables)
        matrix.verify_tables(second, self.tables)

    def test_selected_actor_ownership_and_unlinked_phase_scope(self):
        actors = {row['canonical_id']: row for row in self.tables['Faction Matrix']}
        for original, legacy, formed, formed_family in (
            ('castile', 'spain', 'spain', 'dlva_spain_formed'),
            ('novgorod', 'russia', 'russia', 'dlva_russia_formed'),
            ('georgia', 'timurids', 'timurids', 'dlva_timurid_empire'),
        ):
            with self.subTest(formed=formed):
                self.assertEqual(actors[original]['profile_family'], legacy)
                self.assertEqual(actors[formed]['profile_family'], formed_family)
        self.assertEqual(actors['castile']['registry_entity_ids'], 'DLVA-0003; DLVA-0004')
        self.assertEqual(actors['spain']['registry_entity_ids'], 'DLVA-0019')
        self.assertEqual(actors['independents']['ai_label'], 'slave_faction')
        self.assertEqual(actors['independents']['owned_regions'], 1152)
        holdings = {row['region_id']: row['canonical_id'] for row in self.tables['Current Holdings']}
        self.assertEqual(holdings['Shropshire_Province'], 'england')
        phase = next(row for row in self.tables['Historical Phases'] if row['phase_id'] == 'BH-0015')
        self.assertEqual(phase['linked_editor_factions'], '')
        self.assertEqual(phase['implementation_status'], 'historical_design_only')

    def test_crosswalk_collision_refuses_complete_export_before_writes(self):
        rows = matrix.csv_rows(self.registry[matrix.LINKS])
        next(r for r in rows if r['entity_id'] == 'DLVA-0003')['editor_faction_ids'] = '["spain"]'
        stream = io.StringIO(newline='')
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        wrong = {**self.registry, matrix.LINKS: stream.getvalue().encode()}
        with patch.object(matrix, 'read_registry', return_value=wrong):
            with self.assertRaisesRegex(ValueError, r"DLVA-0003: expected \['castile'\], got \['spain'\]"):
                matrix.export(ROOT, self.out)
        self.assertFalse(self.out.exists())

    def test_retained_review_requires_the_import_receipt(self):
        receipt = json.loads(self.registry[matrix.IMPORT])
        receipt['editor_reference_links_sha256'] = '0' * 64
        wrong = {**self.registry, matrix.IMPORT: json.dumps(receipt).encode()}
        with self.assertRaisesRegex(ValueError, 'Registry reviewed-link import receipt differs'):
            matrix.datasets(self.preflight, self.inputs, wrong)

    def test_ai_xml_target_keeps_the_selected_profile_association(self):
        root = ET.fromstring(self.inputs[matrix.selected.AI_XML])
        rules = root.findall("./faction_ai_label[@name='asc_england']/invasion_decisions/decision_entry")
        rival = next(rule for rule in rules if rule.find('faction_attitude').get('continue') == 'true')
        for field in ('min_entry', 'max_entry'):
            rival.find(field).set('target_faction', 'spain')
        wrong = {**self.inputs, matrix.selected.AI_XML: ET.tostring(root)}
        with self.assertRaisesRegex(ValueError, 'Profile XML targets differ: england rivals'):
            matrix.datasets(self.preflight, wrong, self.registry)

    def test_existing_and_in_source_destinations_are_refused(self):
        self.out.mkdir()
        marker = self.out / 'keep'
        marker.write_bytes(b'untouched')
        with self.assertRaisesRegex(ValueError, 'Output destination must be fresh'):
            matrix.export(ROOT, self.out)
        self.assertEqual(list(self.out.iterdir()), [marker])
        self.assertEqual(marker.read_bytes(), b'untouched')
        with self.assertRaisesRegex(ValueError, 'outside the source tree'):
            matrix.export(ROOT, ROOT / 'unwritten_selected_matrix_test')

    def test_workbook_cell_disagreement_is_refused(self):
        tables = {'Current Holdings': [self.tables['Current Holdings'][0]]}
        self.out.mkdir()
        matrix.write_tables(self.out, tables)
        path = self.out / matrix.WORKBOOK
        wb = load_workbook(path)
        try:
            wb['Current Holdings']['A2'] = 'unrelated_actor'
            wb.save(path)
        finally:
            wb.close()
        with self.assertRaisesRegex(ValueError, 'Workbook value differs: Current Holdings row 2'):
            matrix.verify_tables(self.out, tables)


class MatrixCompletion(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='dlva-matrix-completion-')
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / 'new'
        self.stage = Path(temp.name) / 'stage'
        self.stage.mkdir()
        for name, body in [('matrix.csv', b'csv body'), (matrix.WORKBOOK, b'workbook body')]:
            (self.stage / name).write_bytes(body)
        self.receipt = {'output_pins': {p.name: matrix.pin(p.read_bytes()) for p in self.stage.iterdir()}}

    def test_cancellation_leaves_partial_output_without_receipt(self):
        link = matrix.os.link

        def cancel(src, name, **kwargs):
            if any(self.out.iterdir()):
                raise KeyboardInterrupt()
            link(src, name, **kwargs)

        with patch.object(matrix.os, 'link', cancel):
            with self.assertRaises(KeyboardInterrupt):
                matrix.publish(self.stage, self.out, self.receipt)
        self.assertEqual(len(list(self.out.iterdir())), 1)
        self.assertFalse((self.out / matrix.RECEIPT).exists())

    def test_io_failure_at_completion_leaves_data_without_receipt(self):
        link = matrix.os.link

        def fail(src, name, **kwargs):
            if name == matrix.RECEIPT:
                raise OSError('injected completion I/O failure')
            link(src, name, **kwargs)

        with patch.object(matrix.os, 'link', fail):
            with self.assertRaisesRegex(OSError, 'injected completion I/O failure'):
                matrix.publish(self.stage, self.out, self.receipt)
        self.assertEqual({p.name for p in self.out.iterdir()}, set(self.receipt['output_pins']))

    def test_readback_mismatch_prevents_completion(self):
        link = matrix.os.link

        def alter(src, name, **kwargs):
            link(src, name, **kwargs)
            if name == 'matrix.csv':
                (self.out / name).write_bytes(b'wrong bytes')

        with patch.object(matrix.os, 'link', alter):
            with self.assertRaisesRegex(ValueError, 'Output readback differs: matrix.csv'):
                matrix.publish(self.stage, self.out, self.receipt)
        self.assertFalse((self.out / matrix.RECEIPT).exists())

    def test_completion_name_cannot_replace_an_existing_entry(self):
        link = matrix.os.link

        def occupy(src, name, **kwargs):
            if name == matrix.RECEIPT:
                (self.out / name).write_bytes(b'existing receipt path')
            link(src, name, **kwargs)

        with patch.object(matrix.os, 'link', occupy):
            with self.assertRaises(FileExistsError):
                matrix.publish(self.stage, self.out, self.receipt)
        self.assertEqual((self.out / matrix.RECEIPT).read_bytes(), b'existing receipt path')

    def test_replaced_destination_stays_untouched(self):
        link = matrix.os.link
        displaced = self.out.with_name('displaced')

        def swap(src, name, **kwargs):
            link(src, name, **kwargs)
            if name == 'matrix.csv':
                self.out.rename(displaced)
                self.out.mkdir()
                (self.out / 'foreign').write_bytes(b'replacement directory')

        with patch.object(matrix.os, 'link', swap):
            with self.assertRaisesRegex(ValueError, 'Output directory identity changed'):
                matrix.publish(self.stage, self.out, self.receipt)
        self.assertEqual(list(self.out.iterdir()), [self.out / 'foreign'])
        self.assertEqual((self.out / 'foreign').read_bytes(), b'replacement directory')
        self.assertFalse((displaced / matrix.RECEIPT).exists())


if __name__ == '__main__':
    unittest.main()
