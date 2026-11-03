"""Retained historical scenarios must not count as additional selected starts."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from verify_unified_source import selected_pending_scenarios
from verify_unified_source import POST_PORTABILITY_SOURCE_ADMISSIONS, portability_source_record


class UnifiedCampaignSelection(unittest.TestCase):
    def setUp(self):
        self.selection = json.loads((ROOT / 'config/campaign-bookmarks.json').read_bytes())
        self.files = {p.relative_to(ROOT).as_posix(): json.loads(p.read_bytes())
                      for p in (ROOT / 'campaigns/scenarios').glob('*.json')}

    def run_selection(self):
        return selected_pending_scenarios(self.selection, self.files.__getitem__)

    def test_retained_research_does_not_add_selected_campaigns(self):
        self.assertGreater(len(self.files), 9)
        selected = self.run_selection()
        self.assertEqual([x['year'] for x in selected],
                         [1060, 1100, 1180, 1225, 1280, 1330, 1380, 1428, 1444])
        self.assertEqual(sum(len(x['starting_state']) for x in selected), 54)

    def test_duplicate_selection_is_rejected(self):
        self.selection['selected_bookmarks'][1] = copy.deepcopy(self.selection['selected_bookmarks'][0])
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.run_selection()

    def test_unsafe_identity_is_rejected_before_read(self):
        self.selection['selected_bookmarks'][0]['id'] = '../campaign_1060'
        with self.assertRaisesRegex(ValueError, 'identity'):
            self.run_selection()

    def test_selected_file_cannot_be_missing(self):
        del self.files['campaigns/scenarios/campaign_1180.json']
        with self.assertRaises(KeyError):
            self.run_selection()

    def test_selected_native_activation_or_known_date_rejects(self):
        path = 'campaigns/scenarios/campaign_1180.json'
        for field, value in [('native_ready', True), ('exact_start_date', '1180-06-01'),
                             ('engine_start_season', 'summer')]:
            original = self.files[path][field]
            self.files[path][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'undecided'):
                self.run_selection()
            self.files[path][field] = original

    def test_wrong_scenario_identity_rejects(self):
        self.files['campaigns/scenarios/campaign_1180.json']['year'] = 1185
        with self.assertRaisesRegex(ValueError, 'identity'):
            self.run_selection()

    def test_missing_explicit_unknown_date_or_season_rejects(self):
        row = self.files['campaigns/scenarios/campaign_1180.json']
        for field in ('exact_start_date', 'engine_start_season'):
            value = row.pop(field)
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'undecided'):
                self.run_selection()
            row[field] = value

    def test_relabelled_unknown_state_field_rejects(self):
        state = self.files['campaigns/scenarios/campaign_1180.json']['starting_state']
        state['invented'] = state.pop('rulers')
        with self.assertRaisesRegex(ValueError, 'undecided'):
            self.run_selection()


class PortabilitySourceAdmissions(unittest.TestCase):
    def test_exact_reviewed_writing_successor_keeps_historical_pin(self):
        name = 'tests/test_campaign_portable_receipts.py'
        row = POST_PORTABILITY_SOURCE_ADMISSIONS[name]
        later = row['subsequent'][0]
        self.assertEqual(portability_source_record(name, row['before'], later['fingerprint']),
                         'source-patch:'+later['source_patch_sha256'])
        with self.assertRaisesRegex(ValueError, 'historical correction pin'):
            portability_source_record(name, later['fingerprint'], later['fingerprint'])

    def test_original_pins_and_reviewed_later_source_both_pass(self):
        for name, row in POST_PORTABILITY_SOURCE_ADMISSIONS.items():
            with self.subTest(path=name):
                self.assertIsNone(portability_source_record(name, row['before'], row['before']))
                expected = row.get('commit') or 'source-patch:'+row['source_patch_sha256']
                self.assertEqual(portability_source_record(name, row['before'], row['after']), expected)

    def test_current_profile_gate_has_only_its_exact_reviewed_fingerprint(self):
        name = 'tools/verify_current.py'
        row = POST_PORTABILITY_SOURCE_ADMISSIONS[name]
        raw = (ROOT / name).read_bytes()
        actual = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        self.assertEqual(actual, row['after'])
        self.assertEqual(portability_source_record(name, row['before'], actual),
                         'source-patch:'+row['source_patch_sha256'])
        changed = dict(actual, sha256=hashlib.sha256(raw+b'\n').hexdigest())
        with self.assertRaisesRegex(ValueError, 'file bytes differ'):
            portability_source_record(name, row['before'], changed)
        with self.assertRaisesRegex(ValueError, 'historical correction pin'):
            portability_source_record(name, actual, actual)

    def test_unreviewed_source_bytes_reject(self):
        for name, row in POST_PORTABILITY_SOURCE_ADMISSIONS.items():
            changed = dict(row['after'], sha256='0'*64)
            with self.subTest(path=name), self.assertRaisesRegex(ValueError, 'file bytes differ'):
                portability_source_record(name, row['before'], changed)

    def test_refreshing_historical_pin_rejects(self):
        for name, row in POST_PORTABILITY_SOURCE_ADMISSIONS.items():
            with self.subTest(path=name), self.assertRaisesRegex(ValueError, 'historical correction pin'):
                portability_source_record(name, row['after'], row['after'])

    def test_unrelated_paths_keep_exact_match_requirement(self):
        row = {'bytes': 1, 'sha256': '1'*64}
        self.assertIsNone(portability_source_record('unrelated.py', row, row))
        with self.assertRaisesRegex(ValueError, 'file bytes differ'):
            portability_source_record('unrelated.py', row, dict(row, bytes=2))


if __name__ == '__main__':
    unittest.main()
