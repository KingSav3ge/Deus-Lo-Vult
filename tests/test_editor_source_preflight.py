"""Editor preflight detects incomplete exports without editing real source."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import preflight_editor_source as preflight


class EditorPreflightTests(unittest.TestCase):
    def fixture(self, base):
        names = set(preflight.REQUIRED)
        names.update('fixture/%03d.txt' % n for n in range(391 - len(names)))
        manifest = {}
        for name in names:
            raw = b'fixture'
            p = base / 'data' / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(raw)
            manifest[name] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
        (base / 'CURRENT-BUILD.json').write_text(json.dumps(dict(native_data=manifest)), encoding='utf-8')
        return manifest

    def test_current_real_source_native_and_editor_assets(self):
        result = preflight.verify(ROOT)
        self.assertEqual(result['status'], 'PASS', result)
        self.assertEqual(result['details']['native_files'], 391)
        self.assertFalse(result['editor_render_observed'])

    def test_pointer_export_is_rejected_before_image_parsing(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            self.fixture(base)
            (base / 'data/world/maps/base/map_regions.tga').write_bytes(
                b'version https://git-lfs.github.com/spec/v1\noid sha256:' + b'a' * 64 + b'\nsize 20\n')
            result = preflight.verify(base)
            self.assertEqual(result['status'], 'FAIL')
            self.assertIn('Git LFS pointer', result['error'])

    def test_missing_faction_definitions_reject(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            self.fixture(base)
            (base / 'data/descr_sm_factions.txt').unlink()
            result = preflight.verify(base)
            self.assertEqual(result['status'], 'FAIL')
            self.assertIn('file set differs', result['error'])

    def test_unsafe_manifest_path_rejects_before_read(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            manifest = self.fixture(base)
            manifest['../outside'] = manifest.pop(next(iter(manifest)))
            (base / 'CURRENT-BUILD.json').write_text(json.dumps(dict(native_data=manifest)), encoding='utf-8')
            result = preflight.verify(base)
            self.assertEqual(result['status'], 'FAIL')
            self.assertIn('Unsafe', result['error'])

    def test_changed_native_bytes_reject(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            self.fixture(base)
            (base / 'data/descr_sm_factions.txt').write_bytes(b'changed')
            result = preflight.verify(base)
            self.assertEqual(result['status'], 'FAIL')
            self.assertIn('Native hash/size mismatch', result['error'])

    def test_cli_refuses_report_inside_source_before_writing(self):
        target = ROOT / 'should-not-be-created.json'
        self.assertFalse(target.exists())
        p = subprocess.run([sys.executable, '-B', str(ROOT / 'tools/preflight_editor_source.py'),
                            '--root', str(ROOT), '--output', str(target)], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('outside the source tree', p.stderr)
        self.assertFalse(target.exists())
