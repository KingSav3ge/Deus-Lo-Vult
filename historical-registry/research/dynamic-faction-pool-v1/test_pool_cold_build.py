"""Cold generation and full verification must not inherit a Windows text locale."""
from contextlib import contextmanager, redirect_stdout
import gc
import io
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest
from unittest.mock import patch

from openpyxl import load_workbook

from verify_pool import ROOT, read, verify


@contextmanager
def cold_inputs():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        shutil.copytree(ROOT / 'source_inputs', root / 'source_inputs')
        shutil.copytree(ROOT / 'evidence_excerpts', root / 'evidence_excerpts')
        shutil.copyfile(ROOT / 'new_sources.json', root / 'new_sources.json')
        shutil.copyfile(ROOT / 'build_pool.py', root / 'build_pool.py')
        try:
            yield root
        finally:
            gc.collect()


@contextmanager
def windows_text_defaults():
    original_open = Path.open

    def windows_open(path, mode='r', buffering=-1, encoding=None, errors=None, newline=None):
        if 'b' not in mode:
            if encoding in (None, 'locale'):
                encoding = 'cp1252'
            if 'w' in mode and newline is None:
                newline = '\r\n'
        return original_open(path, mode=mode, buffering=buffering, encoding=encoding,
                             errors=errors, newline=newline)

    with patch.object(Path, 'open', windows_open):
        yield


def build_cold(root):
    with redirect_stdout(io.StringIO()):
        runpy.run_path(str(root / 'build_pool.py'), run_name='__main__')


class ColdBuildTests(unittest.TestCase):
    def test_cold_cp1252_build_then_full_verify_preserves_generated_data(self):
        with cold_inputs() as root:
            self.assertEqual(['new_sources.json'], sorted(p.name for p in root.glob('*.json')))
            self.assertFalse((root / 'DLVA_Dynamic_Faction_Pool_Research_v1.xlsx').exists())
            inputs = {p.relative_to(root): p.read_bytes() for p in root.rglob('*') if p.is_file()}
            with windows_text_defaults():
                build_cold(root)
                report = verify(root)
            self.assertEqual(('PASS', 33, 33),
                             (report['status'], report['checks_passed'], report['checks_total']))
            for relative, raw in inputs.items():
                self.assertEqual(raw, (root / relative).read_bytes(), str(relative))
            generated_text = [p for p in root.iterdir() if p.suffix in ('.json', '.csv')
                              and p.name != 'new_sources.json']
            self.assertTrue(generated_text)
            for path in generated_text:
                if path.suffix == '.json':
                    self.assertEqual(read(ROOT / path.name), read(path), path.name)
                else:
                    self.assertEqual((ROOT / path.name).read_bytes(), path.read_bytes(), path.name)
            claim = next(c for c in read(root / 'new_claims.json') if c['claim_id'] == 'FPR-C03')
            self.assertEqual('comprò l’autonomia da Carlo IV nel 1369', claim['excerpt'])
            original = load_workbook(ROOT / 'DLVA_Dynamic_Faction_Pool_Research_v1.xlsx', read_only=True)
            generated = load_workbook(root / 'DLVA_Dynamic_Faction_Pool_Research_v1.xlsx', read_only=True)
            try:
                self.assertEqual(original.sheetnames, generated.sheetnames)
                for title in original.sheetnames:
                    self.assertEqual(list(original[title].values), list(generated[title].values), title)
            finally:
                original.close()
                generated.close()

    def test_cold_build_does_not_bypass_hash_or_completeness_checks(self):
        with cold_inputs() as root:
            with windows_text_defaults():
                build_cold(root)
                source = root / 'source_inputs/repository-manifest.json'
                raw = source.read_bytes()
                source.write_bytes(raw + b' ')
                report = verify(root)
                self.assertEqual('FAIL', report['status'])
                self.assertFalse(report['checks']['downloaded_source_matches_git_blob_and_sha256_receipts'])
                source.write_bytes(raw)
                (root / 'registry_outside_start_rosters.json').unlink()
                with self.assertRaises(FileNotFoundError):
                    verify(root)

    def test_cold_builder_rejects_altered_source_excerpt(self):
        with cold_inputs() as root:
            source = root / 'evidence_excerpts/FPR-04.txt'
            source.write_text(source.read_text(encoding='utf-8').replace(
                'comprò l’autonomia da Carlo IV nel 1369', 'deliberately altered historical excerpt'),
                encoding='utf-8')
            with windows_text_defaults():
                with self.assertRaisesRegex(AssertionError, 'FPR-C03'):
                    build_cold(root)
            self.assertFalse((root / 'DLVA_Dynamic_Faction_Pool_Research_v1.xlsx').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
