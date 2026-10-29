"""Regression checks for the unresolved LFS files behind the editor error."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from verify_v8 import lfs_pointer_paths
from repack_v8 import build_inventory

POINTER = (b'version https://git-lfs.github.com/spec/v1\n'
           b'oid sha256:' + b'0' * 64 + b'\nsize 12594764\n')


class EditorDownloadSafety(unittest.TestCase):
    def test_worktree_git_metadata_file_is_excluded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / '.git').write_text('gitdir: /workspace/private-path')
            self.assertEqual(build_inventory(root), {})

    def test_nested_received_inventory_is_included_in_package_inventory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'PACKAGE-CONTENTS.json').write_text('{}')
            received = root / 'reference-only/received/PACKAGE-CONTENTS.json'
            received.parent.mkdir(parents=True)
            received.write_text('{"received": true}')
            inventory = build_inventory(root)
            self.assertEqual(set(inventory), {'reference-only/received/PACKAGE-CONTENTS.json'})
            self.assertEqual(inventory['reference-only/received/PACKAGE-CONTENTS.json']['bytes'], received.stat().st_size)

    def test_placeholder_explains_the_reported_editor_error(self):
        self.assertEqual((POINTER[2], POINTER[16]), (114, 103))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'data/world/maps/base/map_regions.tga'
            path.parent.mkdir(parents=True)
            path.write_bytes(POINTER)
            self.assertEqual(lfs_pointer_paths(root), ['data/world/maps/base/map_regions.tga'])

    def test_placeholder_download_is_detected_before_zip_parsing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'downloads/ascendance-geography-factions-v8.zip'
            path.parent.mkdir()
            path.write_bytes(POINTER)
            self.assertEqual(lfs_pointer_paths(root), ['downloads/ascendance-geography-factions-v8.zip'])

    def test_real_tga_is_not_reported_as_a_placeholder(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'data/map_regions.tga'
            path.parent.mkdir()
            path.write_bytes(struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, 1, 1, 24, 0) + bytes(3))
            self.assertEqual(lfs_pointer_paths(root), [])


if __name__ == '__main__':
    unittest.main()
