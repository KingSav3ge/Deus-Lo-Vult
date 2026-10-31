"""Cross-platform receipt bytes must not depend on path spelling or locale."""
import json
from pathlib import Path, PureWindowsPath
import unittest
from unittest import mock

import test_campaign_build_provenance as provenance
import test_campaign_candidates as base

b = base.b
a = provenance.a
original_open = Path.open
original_relative = Path.relative_to


def cp1252_open(path, mode='r', buffering=-1, encoding=None, errors=None, newline=None):
    if 'b' not in mode and encoding is None:
        encoding = 'cp1252'
    return original_open(path, mode, buffering, encoding, errors, newline)


def windows_relative(path, *args, **kwargs):
    return PureWindowsPath(*original_relative(path, *args, **kwargs).parts)


class PortableCampaignReceipts(unittest.TestCase):
    setUp = base.CampaignTests.setUp
    tearDown = base.CampaignTests.tearDown

    def test_unicode_bundle_uses_utf8_under_cp1252_defaults(self):
        output = Path(self.tmp.name)/'cp1252'
        with mock.patch.object(Path, 'open', cp1252_open):
            self.assertEqual(b.build(self.root, output), (9, 22))
            self.assertEqual(a.verify(self.root, output), {'inputs': 36, 'outputs': 9})
        data = (output/'campaign_1444/scenario-inputs.json').read_bytes()
        self.assertIn('\u0142'.encode('utf-8'), data)
        json.loads(data.decode('utf-8'))
        self.assertNotIn(b'\r\n', data)

    def test_windows_relative_names_and_locale_preserve_exact_receipt_bytes(self):
        posix = Path(self.tmp.name)/'posix'
        windows = Path(self.tmp.name)/'windows'
        b.build(self.root, posix)
        with mock.patch.object(Path, 'relative_to', windows_relative), mock.patch.object(Path, 'open', cp1252_open):
            self.assertEqual(b.build(self.root, windows), (9, 22))
            self.assertEqual(a.verify(self.root, windows), {'inputs': 36, 'outputs': 9})
        def files(root):
            return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob('*.json')}
        self.assertEqual(len(files(posix)), 10)
        self.assertEqual(files(posix), files(windows))
        receipt = json.loads((windows/'BUILD.json').read_bytes())
        self.assertEqual(len(receipt['inputs']), 36)
        self.assertTrue(all('\\' not in path for path in receipt['inputs'] | receipt['outputs']))


if __name__ == '__main__':
    unittest.main()
