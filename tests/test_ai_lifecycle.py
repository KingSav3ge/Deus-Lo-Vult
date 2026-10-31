"""Regression checks for evidence that must not silently omit lifecycle facts."""
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'Ascendance_AI'))
from audit_lifecycle import (
    DEPENDENCIES, EDITOR, INPUTS, PUBLISHED, RUNTIME, audit, fingerprint,
    scenario_details, write_evidence,
)

BASELINE = '72bd500173a0ba7ca828a62d027c1e27ee9acbf6'


class LifecycleAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dlva-ai-lifecycle-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in (*INPUTS, *DEPENDENCIES):
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

    def report(self):
        return audit(self.root, BASELINE)

    def read_json(self, name):
        return json.loads((self.root / name).read_bytes())

    def write_json(self, name, value):
        (self.root / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')

    def change_runtime(self, transform, refresh=False):
        path = self.root / RUNTIME
        path.write_bytes(transform(path.read_bytes()))
        if refresh:
            # Deliberately qualify the altered fixture so semantic checks, rather
            # than the immutable production receipt, must catch the regression.
            overlay = self.read_json('runtime-overlay/OVERLAY.json')
            receipt = fingerprint(path.read_bytes())
            overlay['files'][RUNTIME.removeprefix('runtime-overlay/files/')] = {
                key: receipt[key] for key in ('bytes', 'sha256')}
            self.write_json('runtime-overlay/OVERLAY.json', overlay)
            prior = self.read_json(PUBLISHED)
            for name in (RUNTIME, 'runtime-overlay/OVERLAY.json'):
                actual = fingerprint((self.root / name).read_bytes())
                prior['inputs'][name] = {key: actual[key] for key in ('bytes', 'sha256')}
            self.write_json(PUBLISHED, prior)

    def test_current_source_audit_retains_observation_limits_and_read_only_inputs(self):
        before = {name: (self.root / name).read_bytes() for name in INPUTS}
        result = self.report()
        self.assertEqual(result['status'], 'PASS', result['details'])
        self.assertEqual(len(result['actors']), 93)
        self.assertEqual(result['observations']['counts']['runtime_characters'], 65)
        self.assertEqual(result['observations']['counts']['runtime_heirs'], 0)
        self.assertEqual(result['observations']['counts']['actors_with_removed_lifecycle_flags'], 46)
        self.assertFalse(result['native_cause_inferred'])
        self.assertFalse(result['runtime_verified'])
        self.assertEqual(before, {name: (self.root / name).read_bytes() for name in INPUTS})
        for receipt in result['inputs'].values():
            self.assertRegex(receipt['git_blob_sha1'], r'^[0-9a-f]{40}$')

    def test_heir_flag_age_gender_and_coordinates_survive_source_parser_supplement(self):
        raw = b'character\tAda, named character, female, heir, age 23, x 101, y 202\n'
        characters, _ = scenario_details(b'faction england, balanced smith\n' + raw)
        self.assertEqual(characters['england'], [{
            'line': 2, 'name': 'Ada', 'leader': False, 'heir': True,
            'age': 23, 'gender': 'female', 'game_xy': [101, 202],
        }])

    def test_relationship_absence_is_scenario_scoped_and_comments_do_not_count(self):
        path = self.root / EDITOR
        path.write_bytes(path.read_bytes() + b'\n; relative Hidden, HiddenSpouse, end\n')
        result = self.report()
        observation = result['observations'][EDITOR]
        self.assertFalse(observation['relationship_declarations_present'])
        self.assertIn('this scenario file', observation['relationship_scan_scope'])
        self.assertIn('does not establish absence of engine', observation['capability_limit'])
        _, declarations = scenario_details(b'faction england, balanced smith\nrelative Ada, Bob, end\n')
        self.assertEqual(declarations, [{'line': 2, 'actor': 'england', 'record': 'relative Ada, Bob, end'}])

    def test_leader_cannot_also_be_the_heir_even_when_source_receipts_are_updated(self):
        self.change_runtime(lambda raw: raw.replace(b', leader, age ', b', leader, heir, age ', 1), refresh=True)
        result = self.report()
        self.assertFalse(result['checks']['heir_markers_are_unique_and_distinct_from_leader'])
        self.assertTrue(result['checks']['read_overlay_inputs_match_recorded_manifest'])
        self.assertEqual(sum(c['heir'] for actor in result['actors'] for c in actor['runtime_characters']), 1)

    def test_missing_leader_is_found_independently_of_character_count(self):
        self.change_runtime(lambda raw: raw.replace(b', leader, age ', b', age ', 1), refresh=True)
        result = self.report()
        self.assertFalse(result['checks']['live_non_rebel_actors_have_one_leader'])
        self.assertFalse(result['checks']['published_actor_inventory_agrees'])
        self.assertEqual(result['observations']['counts']['runtime_characters'], 65)

    def test_second_leader_fails_with_otherwise_valid_character_syntax(self):
        def duplicate(raw):
            match = re.search(br'(?m)^character\t[^\r\n]+', raw)
            extra = match[0].replace(b'character\t', b'character\tExtra_', 1)
            return raw[:match.end()] + b'\n' + extra + raw[match.end():]
        self.change_runtime(duplicate, refresh=True)
        result = self.report()
        self.assertFalse(result['checks']['live_non_rebel_actors_have_one_leader'])
        self.assertFalse(result['checks']['published_actor_inventory_agrees'])

    def test_tampered_published_inventory_is_not_trusted(self):
        prior = self.read_json(PUBLISHED)
        prior['details']['actors'][0]['leaders'] = 17
        prior['details']['observed_counts']['characters'] = 900
        self.write_json(PUBLISHED, prior)
        result = self.report()
        self.assertFalse(result['checks']['published_actor_inventory_agrees'])
        self.assertFalse(result['checks']['published_aggregate_inventory_agrees'])
        self.assertTrue(result['checks']['live_non_rebel_actors_have_one_leader'])

    def test_published_boolean_or_float_leader_count_is_not_an_integer_observation(self):
        prior = self.read_json(PUBLISHED)
        for invalid in (True, 1.0):
            with self.subTest(invalid=invalid, scalar_type=type(invalid).__name__):
                changed = json.loads(json.dumps(prior))
                actor = next(row for row in changed['details']['actors'] if row['id'] == 'abbasids')
                self.assertEqual(actor['leaders'], 1)
                actor['leaders'] = invalid
                self.write_json(PUBLISHED, changed)
                result = self.report()
                self.assertEqual(result['status'], 'FAIL')
                self.assertFalse(result['checks']['published_actor_inventory_agrees'])
                self.assertTrue(result['checks']['live_non_rebel_actors_have_one_leader'])

    def test_published_aggregate_count_types_are_preserved_recursively(self):
        prior = self.read_json(PUBLISHED)
        for nested in (False, True):
            with self.subTest(nested=nested):
                changed = json.loads(json.dumps(prior))
                counts = changed['details']['observed_counts']
                if nested:
                    self.assertEqual(counts['runtime_selection_counts']['unlockable'], 0)
                    counts['runtime_selection_counts']['unlockable'] = False
                else:
                    counts['characters'] = float(counts['characters'])
                self.write_json(PUBLISHED, changed)
                result = self.report()
                self.assertEqual(result['status'], 'FAIL')
                self.assertFalse(result['checks']['published_aggregate_inventory_agrees'])

    def test_published_fingerprint_byte_count_must_remain_an_integer(self):
        prior = self.read_json(PUBLISHED)
        original = prior['inputs']['FACTION-ROSTER.csv']['bytes']
        self.assertIs(type(original), int)
        prior['inputs']['FACTION-ROSTER.csv']['bytes'] = float(original)
        self.write_json(PUBLISHED, prior)
        result = self.report()
        self.assertEqual(result['status'], 'FAIL')
        self.assertFalse(result['checks']['read_inputs_match_published_inventory_fingerprints'])

    def test_native_and_overlay_changes_fail_fingerprints_even_if_syntax_unchanged(self):
        path = self.root / 'data/descr_sm_factions.txt'
        path.write_bytes(path.read_bytes() + b'\n; unexpected bytes\n')
        self.change_runtime(lambda raw: raw + b'\n; unexpected bytes\n')
        result = self.report()
        self.assertFalse(result['checks']['read_native_inputs_match_current_build'])
        self.assertFalse(result['checks']['read_overlay_inputs_match_recorded_manifest'])
        self.assertFalse(result['checks']['read_inputs_match_published_inventory_fingerprints'])
        self.assertTrue(result['checks']['published_actor_inventory_agrees'])

    def test_wrong_profile_binding_fails_even_if_label_is_defined(self):
        mapping = self.read_json('Ascendance_AI/canonical_mapping.json')
        mapping['england'] = 'france'
        self.write_json('Ascendance_AI/canonical_mapping.json', mapping)
        result = self.report()
        self.assertFalse(result['checks']['all_profile_bindings_resolve'])

    def test_baseline_is_required_and_evidence_cannot_target_native_source(self):
        self.assertEqual(audit(self.root, 'main')['status'], 'FAIL')
        with self.assertRaisesRegex(ValueError, 'Ascendance_AI/audits'):
            write_evidence(self.root, self.root / 'data', self.report())


if __name__ == '__main__':
    unittest.main()
