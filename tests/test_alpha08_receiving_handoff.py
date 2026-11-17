"""Exact Alpha08 current-context controls plus original transport refusal tests."""
from pathlib import Path
import importlib.util
import json
import os
import unittest

ROOT = Path(os.environ.get('DLVA_CURRENT_ROOT', Path(__file__).resolve().parents[1]))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


api = module('alpha08_current_review', ROOT / 'tools/alpha08_review.py')
transport_tests = module('alpha08_original_transport_tests', ROOT / 'integration/alpha08-receiving-handoff-v1/test_handoff_v1.py')
Transport = transport_tests.HandoffTests


class CurrentReview(unittest.TestCase):
    def setUp(self):
        self.metadata = json.loads((ROOT / 'CURRENT-SOURCE-BASELINE.json').read_bytes())
        index = json.loads((ROOT / 'CURRENT-REVIEW-ITERATION.json').read_bytes())
        names = {'CURRENT-REVIEW-ITERATION.json', 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'}
        names.update(index['integration_files'])
        for row in index['lane_receipts'].values():
            names.add(row['path'])
            names.update(json.loads((ROOT / row['path']).read_bytes())['files'])
        self.payload = {name: (ROOT / name).read_bytes() for name in names}

    def test_current_exact_five_previews_keep_native_epoch(self):
        result = api.review(self.metadata, self.payload)
        self.assertEqual((result['lanes'], result['lane_files'], result['native_changes']), (5, 17, 0))
        self.assertFalse(result['publication_authorized'])

    def test_unknown_or_mixed_dispatch_refused(self):
        self.metadata['review_iteration']['base'] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'dispatch'):
            api.review(self.metadata, self.payload)

    def test_runtime_elevation_refused(self):
        index = json.loads(self.payload['CURRENT-REVIEW-ITERATION.json'])
        index['runtime_change_selected'] = True
        self.payload['CURRENT-REVIEW-ITERATION.json'] = json.dumps(index).encode()
        with self.assertRaisesRegex(ValueError, 'authority'):
            api.review(self.metadata, self.payload)

    def test_native_pin_drift_refused(self):
        name = next(iter(self.metadata['active_authoring_data']))
        self.metadata['active_authoring_data'][name]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'binding'):
            api.review(self.metadata, self.payload)

    def test_provider_drift_refused(self):
        self.payload['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'] += b'\n'
        with self.assertRaisesRegex(ValueError, 'binding'):
            api.review(self.metadata, self.payload)

    def test_each_code_or_receipt_tamper_refused(self):
        for name in self.payload:
            if name in ('CURRENT-REVIEW-ITERATION.json', 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'):
                continue
            altered = self.payload.copy()
            altered[name] += b'\n'
            with self.subTest(path=name), self.assertRaises(ValueError):
                api.review(self.metadata, altered)
