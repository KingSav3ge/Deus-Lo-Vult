"""Cold matrix generation must decode owned metadata independently of locale."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class MatrixExportEncoding(unittest.TestCase):
    def test_cold_export_handles_actual_utf8_registry_under_cp1252_default(self):
        registry = ROOT/'historical-registry/faction-registry.json'
        raw = registry.read_bytes()
        self.assertIn(b'\x81', raw)
        with self.assertRaises(UnicodeDecodeError):
            raw.decode('cp1252')
        original = Path.read_text
        default_reads = []
        def cp1252_default(path, *args, **kwargs):
            if path.is_relative_to(ROOT) and not args and kwargs.get('encoding') is None:
                default_reads.append(path.relative_to(ROOT).as_posix())
                kwargs['encoding'] = 'cp1252'
            return original(path, *args, **kwargs)
        with tempfile.TemporaryDirectory(prefix='dlva-matrix-cold-') as temp:
            output = Path(temp)/'new'
            with patch.object(sys, 'argv', ['create_matrix.py', '--source', str(ROOT),
                                           '--output', str(output)]), \
                 patch.object(Path, 'read_text', cp1252_default), \
                 contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(ROOT/'Ascendance_AI/matrix/create_matrix.py'), run_name='__main__')
            receipt = json.loads((output/'SOURCE_RECEIPT.json').read_bytes())
            self.assertEqual(default_reads, [])
            self.assertEqual(receipt['files']['historical-registry/faction-registry.json'],
                             hashlib.sha256(raw).hexdigest())
            self.assertEqual(receipt['counts']['Faction Matrix'], 93)
            self.assertFalse(receipt['runtime_verified'])
            sys.path.insert(0, str(ROOT/'tools'))
            from verify_current_matrix import verify
            report = verify(ROOT, output)
            self.assertEqual(report['status'], 'PASS', report)
            for name in ('SOURCE_RECEIPT.json', 'RECONCILIATION.json', 'README.md'):
                self.assertNotIn(b'\r\n', (output/name).read_bytes())
        self.assertEqual(registry.read_bytes(), raw)


if __name__ == '__main__':
    unittest.main()
