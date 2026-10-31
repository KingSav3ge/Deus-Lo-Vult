"""The active source workflow must neither emit ZIPs nor admit image pointers."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import verify_current


class SourceOnlyDistribution(unittest.TestCase):
    def test_archive_command_stops_before_creating_any_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'CURRENT-BUILD.json').write_text('{}', encoding='utf-8')
            result = subprocess.run([sys.executable, '-B', str(ROOT/'tools/package_current.py'),
                                     '--root', str(root)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Archive creation is retired', result.stderr)
            self.assertEqual([p.name for p in root.iterdir()], ['CURRENT-BUILD.json'])

    def test_retained_archive_pointer_never_exempts_required_map_pointers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'CURRENT-BUILD.json').write_text(json.dumps({
                'source_distribution': {'kind': 'hydrated_git_checkout'}}), encoding='utf-8')
            pointer = b'version https://git-lfs.github.com/spec/v1\noid sha256:'+b'0'*64+b'\nsize 123\n'
            for name in [verify_current.RETAINED_OPTIONAL_ARCHIVE, 'data/world/maps/base/map_regions.tga']:
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(pointer)
            result = verify_current.verify(root)
            self.assertEqual(result['status'], 'FAIL')
            self.assertEqual(result['details']['all_delivery_bytes_materialized_no_LFS_pointers'],
                             ['data/world/maps/base/map_regions.tga'])


if __name__ == '__main__':
    unittest.main()
