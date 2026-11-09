"""Exact source admission only; no relaxation of runtime identity checks."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_unified_source import POST_PORTABILITY_SOURCE_ADMISSIONS, portability_source_record

class RuntimeSymlinkAdmission(unittest.TestCase):
    def test_exact_current_test_and_preserved_historical_pin(self):
        name = 'tests/test_runtime_identity.py'
        row = POST_PORTABILITY_SOURCE_ADMISSIONS[name]
        declared = json.loads((ROOT / 'integration/coordinator/UNIFIED-SOURCE-MANIFEST.json').read_bytes())['source_portability_correction']['unchanged_capture_files'][name]
        raw = (ROOT / name).read_bytes()
        actual = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        self.assertEqual(declared, row['before'])
        self.assertEqual(actual, row['after'])
        self.assertEqual(portability_source_record(name, declared, actual), 'source-patch:'+row['source_patch_sha256'])
        self.assertEqual(hashlib.sha256((ROOT / row['source_patch_path']).read_bytes()).hexdigest(), row['source_patch_sha256'])

    def test_changed_current_bytes_reject(self):
        name = 'tests/test_runtime_identity.py'
        row = POST_PORTABILITY_SOURCE_ADMISSIONS[name]
        with self.assertRaisesRegex(ValueError, 'file bytes differ'):
            portability_source_record(name, row['before'], dict(row['after'], sha256='0'*64))

    def test_rewritten_historical_pin_reject(self):
        name = 'tests/test_runtime_identity.py'
        row = POST_PORTABILITY_SOURCE_ADMISSIONS[name]
        with self.assertRaisesRegex(ValueError, 'historical correction pin'):
            portability_source_record(name, row['after'], row['after'])
