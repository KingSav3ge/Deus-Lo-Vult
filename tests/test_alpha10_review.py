"""Alpha10 controls and byte-exact historical Alpha09/08 controls."""
from pathlib import Path
import importlib.util
import json
import os
import subprocess
import unittest

ROOT = Path(os.environ.get('DLVA_CURRENT_ROOT', Path(__file__).resolve().parents[1]))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


api = module('alpha10_current_review', ROOT / 'tools/alpha10_review.py')
old = module('alpha09_historical_controls', ROOT / 'tests/test_alpha09_review.py')
Transport = old.Transport


def original(name):
    env = os.environ.copy()
    env.update(GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0')
    tree = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', api.BASE + '^{tree}'], env=env).decode().strip()
    if tree != api.TREE:
        raise ValueError('Wrong exact historical Alpha09 tree')
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', api.BASE + ':' + name], env=env)


HistoricalAlpha08 = old.HistoricalAlpha08


class HistoricalAlpha09(old.CurrentReview):
    """Run all eight unchanged old assertions against their named historical context."""
    def setUp(self):
        self.metadata = json.loads(original('CURRENT-SOURCE-BASELINE.json'))
        raw = original('CURRENT-REVIEW-ITERATION.json')
        index = json.loads(raw)
        names = {'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'} | set(index['integration_files'])
        for entry in index['lane_receipts'].values():
            names.add(entry['path'])
            names.update(json.loads((ROOT / entry['path']).read_bytes())['files'])
        self.payload = {n: (ROOT / n).read_bytes() for n in names}
        self.payload['CURRENT-REVIEW-ITERATION.json'] = raw


class CurrentReview(unittest.TestCase):
    def setUp(self):
        self.metadata = json.loads((ROOT / 'CURRENT-SOURCE-BASELINE.json').read_bytes())
        index = json.loads((ROOT / 'CURRENT-REVIEW-ITERATION.json').read_bytes())
        names = {'CURRENT-REVIEW-ITERATION.json', 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'}
        names.update(index['integration_files'])
        for entry in index['lane_receipts'].values():
            names.add(entry['path'])
            names.update(json.loads((ROOT / entry['path']).read_bytes())['files'])
        self.payload = {n: (ROOT / n).read_bytes() for n in names}

    def test_current_exact_six_items_keep_native_epoch(self):
        result = api.review(self.metadata, self.payload)
        self.assertEqual((result['lanes'], result['lane_files'], result['native_changes']), (5, 15, 0))
        self.assertFalse(result['publication_authorized'])

    def test_unknown_or_mixed_dispatch_refused(self):
        self.metadata['review_iteration']['base'] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'dispatch'):
            api.review(self.metadata, self.payload)

    def altered_index(self, key, value):
        index = json.loads(self.payload['CURRENT-REVIEW-ITERATION.json'])
        index[key] = value
        self.payload['CURRENT-REVIEW-ITERATION.json'] = json.dumps(index).encode()

    def test_runtime_elevation_refused(self):
        self.altered_index('runtime_change_selected', True)
        with self.assertRaisesRegex(ValueError, 'authority'):
            api.review(self.metadata, self.payload)

    def test_additional_save_cannot_become_a_new_user_requirement(self):
        self.altered_index('additional_post_turn_save_is_user_requirement', True)
        with self.assertRaisesRegex(ValueError, 'milestone'):
            api.review(self.metadata, self.payload)

    def test_exact_identified_save_must_reload(self):
        self.altered_index('native_milestones', ['launch', 'fresh_campaign', 'save', 'end_turn', 'reload_any_save'])
        with self.assertRaisesRegex(ValueError, 'milestone'):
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

    def test_physical_authority_cannot_be_enabled(self):
        self.altered_index('physical_enabled', True)
        with self.assertRaises(ValueError):
            api.review(self.metadata, self.payload)

    def test_cross_lane_path_swap_refused_even_with_repin(self):
        index = json.loads(self.payload['CURRENT-REVIEW-ITERATION.json'])
        entry = index['lane_receipts']['Map']
        receipt = json.loads(self.payload[entry['path']])
        name = next(iter(receipt['files']))
        receipt['files']['tools/unselected.py'] = receipt['files'].pop(name)
        self.payload[entry['path']] = json.dumps(receipt).encode()
        entry['pin'] = api.pin(self.payload[entry['path']])
        self.payload['CURRENT-REVIEW-ITERATION.json'] = json.dumps(index).encode()
        with self.assertRaisesRegex(ValueError, 'allowlist'):
            api.review(self.metadata, self.payload)
