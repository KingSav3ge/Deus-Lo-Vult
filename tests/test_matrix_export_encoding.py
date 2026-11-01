"""Cold export must preserve UTF-8 input bytes and portable receipt path keys."""
import contextlib
import hashlib
import io
import json
from pathlib import Path, PureWindowsPath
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
        original_relative = Path.relative_to
        native_paths = {
            ROOT/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt',
            ROOT/'data/descr_campaign_ai_db_ex.xml',
        }
        native_before = {path: path.read_bytes() for path in native_paths}
        windows_relative_paths = set()
        def windows_relative(path, *args, **kwargs):
            relative = original_relative(path, *args, **kwargs)
            if path in native_paths:
                windows_relative_paths.add(path)
                # Exercise Windows str(path) on every host; actual file access
                # continues through the existing concrete source Paths.
                return PureWindowsPath(relative.as_posix())
            return relative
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
                 patch.object(Path, 'relative_to', windows_relative), \
                 contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(str(ROOT/'Ascendance_AI/matrix/create_matrix.py'), run_name='__main__')
            receipt = json.loads((output/'SOURCE_RECEIPT.json').read_bytes())
            self.assertEqual(default_reads, [])
            self.assertEqual(windows_relative_paths, native_paths)
            self.assertTrue(all('\\' not in name for name in receipt['files']))
            for path, before in native_before.items():
                self.assertEqual(receipt['files'][original_relative(path, ROOT).as_posix()],
                                 hashlib.sha256(before).hexdigest())
            self.assertEqual(receipt['files']['historical-registry/faction-registry.json'],
                             hashlib.sha256(raw).hexdigest())
            self.assertEqual(receipt['counts']['Faction Matrix'], 93)
            self.assertFalse(receipt['runtime_verified'])
            sys.path.insert(0, str(ROOT/'tools'))
            from verify_current_matrix import verify
            report = verify(ROOT, output)
            self.assertEqual(report['status'], 'PASS', report)
            receipt_path = output/'SOURCE_RECEIPT.json'
            receipt_bytes = receipt_path.read_bytes()
            keys = sorted(original_relative(path, ROOT).as_posix() for path in native_paths)
            for wrong_keys in ([keys[0]], [keys[1]], keys):
                changed = dict(receipt, files=dict(receipt['files']))
                for key in wrong_keys:
                    changed['files'][key.replace('/', '\\')] = changed['files'].pop(key)
                receipt_path.write_text(json.dumps(changed), encoding='utf-8', newline='\n')
                rejected = verify(ROOT, output)
                self.assertEqual(rejected['status'], 'FAIL')
                self.assertEqual([key for key, good in rejected['checks'].items() if not good],
                                 ['all_input_fingerprints_current'])
            receipt_path.write_bytes(receipt_bytes)
            for name in ('SOURCE_RECEIPT.json', 'RECONCILIATION.json', 'README.md'):
                self.assertNotIn(b'\r\n', (output/name).read_bytes())
        self.assertEqual(registry.read_bytes(), raw)
        for path, before in native_before.items():
            self.assertEqual(path.read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
