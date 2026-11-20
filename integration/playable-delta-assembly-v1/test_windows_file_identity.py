"""Exercise the path and file-handle stamp views without a Windows receiver."""

from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import assemble


class FileIdentityTests(unittest.TestCase):
    body = b"exact synthetic receiver input"

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.path = Path(root.name)/"receiver.txt"
        self.path.write_bytes(self.body)
        actual = self.path.lstat()
        self.before = {
            "st_dev": actual.st_dev, "st_ino": actual.st_ino,
            "st_mode": actual.st_mode, "st_nlink": actual.st_nlink,
            "st_size": actual.st_size, "st_mtime_ns": actual.st_mtime_ns,
            "st_ctime_ns": 200, "st_birthtime_ns": 100,
        }
        self.opened = self.before | {"st_ctime_ns": 300}

    def read(self, *, path_after=None, opened=None, handle_after=None,
             windows=True, expected=None, content=True):
        before = SimpleNamespace(**self.before)
        path_stamps = iter((before, SimpleNamespace(**(path_after or self.before))))
        actual_lstat = Path.lstat

        def lstat(path):
            return next(path_stamps) if path == self.path else actual_lstat(path)

        initial = opened or self.opened
        handle_stamps = [SimpleNamespace(**initial), SimpleNamespace(**(handle_after or initial))]
        with patch.object(assemble, "WINDOWS", windows), patch.object(Path, "lstat", lstat), patch.object(
            assemble.os, "fstat", side_effect=handle_stamps
        ):
            return assemble.read(self.path, expected or assemble.pin(self.body), content=content)

    def test_windows_accepts_only_cross_view_ctime_difference(self):
        self.assertEqual(self.read(), self.body)
        self.assertEqual(self.read(content=False), assemble.pin(self.body))
        for field in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_birthtime_ns"):
            with self.subTest(field=field):
                changed = self.opened | {field: self.opened[field]+1}
                with self.assertRaisesRegex(ValueError, "opened with a different identity"):
                    self.read(opened=changed)

    def test_windows_preserves_full_stamp_within_each_view(self):
        for field in ("st_ctime_ns", "st_birthtime_ns"):
            with self.subTest(field=field):
                changed = self.opened | {field: self.opened[field]+1}
                with self.assertRaisesRegex(ValueError, "changed while reading"):
                    self.read(handle_after=changed)
                changed = self.before | {field: self.before[field]+1}
                with self.assertRaisesRegex(ValueError, "changed while closing"):
                    self.read(path_after=changed)

    def test_windows_missing_birthtime_refuses(self):
        opened = dict(self.opened)
        del opened["st_birthtime_ns"]
        with self.assertRaisesRegex(ValueError, "requires nanosecond birthtime"):
            self.read(opened=opened)

    def test_linux_still_compares_cross_view_ctime(self):
        with self.assertRaisesRegex(ValueError, "opened with a different identity"):
            self.read(windows=False)
        self.assertEqual(self.read(windows=False, opened=self.before), self.body)

    def test_windows_ctime_allowance_still_rejects_wrong_sha(self):
        expected = {"bytes": len(self.body), "sha256": "0" * 64}
        with self.assertRaisesRegex(ValueError, "Input SHA-256 differs"):
            self.read(expected=expected)
