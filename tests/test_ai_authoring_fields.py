"""Reject malformed AI authoring controls before generating native XML."""
import copy
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('ai_authoring_builder', ROOT / 'Ascendance_AI/build.py')
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


class AuthoringFieldTests(unittest.TestCase):
    def setUp(self):
        self.profiles = json.loads((ROOT / 'Ascendance_AI/personalities.json').read_text(encoding='utf-8'))

    def rejected(self, field, value, message):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            profiles = copy.deepcopy(self.profiles)
            profiles['england'][field] = value
            (root / 'personalities.json').write_text(json.dumps(profiles), encoding='utf-8')
            strat = root / 'scenario.txt'
            raw = b'campaign authoring_probe\nstart_date 1180 summer\nfaction england, balanced smith\nai_label default\n'
            strat.write_bytes(raw)
            with patch.object(BUILDER, 'HERE', root):
                with self.assertRaisesRegex(ValueError, message):
                    BUILDER.build(strat, ROOT / 'Ascendance_AI/source/descr_campaign_ai_db_ex.xml', root / 'output')
            self.assertFalse((root / 'output').exists())
            self.assertEqual(raw, strat.read_bytes())

    def test_all_current_controls_validate(self):
        BUILDER.validate_profile_references(self.profiles)

    def test_authoring_archetypes_are_not_eight_native_templates(self):
        self.assertEqual({'default', 'papal_faction'}, set(BUILDER.STYLE_TEMPLATES.values()))
        self.assertEqual('papal_faction', BUILDER.STYLE_TEMPLATES['papal'])
        self.assertEqual('default', BUILDER.STYLE_TEMPLATES['commercial'])

    def test_misspelled_papal_style_is_rejected(self):
        self.rejected('style', 'papla', 'Unknown authoring style: england / papla')

    def test_native_invasion_enum_is_not_an_authoring_style(self):
        self.rejected('style', 'invade_buildup', 'Unknown authoring style')

    def test_non_string_style_is_rejected(self):
        for value in (None, True, ['papal']):
            with self.subTest(value=value):
                self.rejected('style', value, 'Unknown authoring style')

    def test_nonfinite_ratio_values_never_reach_xml(self):
        for field in BUILDER.RATIO_FIELDS:
            for value in (float('nan'), float('inf'), float('-inf')):
                with self.subTest(field=field, value=value):
                    self.rejected(field, value, field + ' must be a finite number')

    def test_ratio_controls_reject_boolean_string_and_null(self):
        for field in BUILDER.RATIO_FIELDS:
            for value in (True, False, '1.5', None):
                with self.subTest(field=field, value=value):
                    self.rejected(field, value, field + ' must be a finite number')

    def test_integer_controls_reject_boolean_fraction_string_and_null(self):
        for field in BUILDER.INTEGER_FIELDS:
            for value in (True, 1.5, '8', None):
                with self.subTest(field=field, value=value):
                    self.rejected(field, value, field + ' must be an integer')

    def test_missing_control_fails_before_output(self):
        del self.profiles['england']['truce_turns']
        with self.assertRaisesRegex(ValueError, 'truce_turns must be an integer: england'):
            BUILDER.validate_profile_references(self.profiles)

    def test_descriptive_metadata_remains_metadata(self):
        self.profiles['england']['adaptive_behaviour'] = 'Attributed design inference, not an engine field.'
        self.profiles['england']['research_extension'] = {'confidence': 'unassessed'}
        BUILDER.validate_profile_references(self.profiles)


class NativeDatabaseProviderTests(unittest.TestCase):
    active = ROOT / 'authoring/current-source36/data'
    scene = active / 'world/maps/campaign/imperial_campaign/descr_strat.txt'
    selected_database = active / 'descr_campaign_ai_db_ex.xml'
    donor_database = ROOT / 'Ascendance_AI/source/descr_campaign_ai_db_ex.xml'
    catalogue = ROOT / 'config/faction-native-standard-v2.json'
    mapping = ROOT / 'Ascendance_AI/canonical_mapping.json'
    donor_scene = ROOT / 'profiles/1180-observed/payload/data/world/maps/campaign/imperial_campaign/descr_strat.txt'
    archived_database = ROOT / 'data/descr_campaign_ai_db_ex.xml'
    archived_scene = ROOT / 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt'
    database_path = Path('data/descr_campaign_ai_db_ex.xml')
    standard = 'standard_1180_v2'
    donor = 'donor_1180_v1'

    def build(self, output, epoch=None, *, database=None, scene=None, mapping=None):
        args = [
            sys.executable, '-B', str(ROOT / 'Ascendance_AI/build.py'),
            '--strat', str(scene or self.scene), '--output', str(output),
        ]
        if epoch is not None:
            args.extend(('--native-faction-catalogue', str(self.catalogue), '--database-input-epoch', epoch))
            if mapping is None:
                mapping = self.mapping
        if mapping is not None:
            args.extend(('--mapping', str(mapping)))
        if database is not None:
            args.extend(('--database', str(database)))
        return subprocess.run(args, capture_output=True, text=True)

    def test_both_modern_reserved_spellings_require_explicit_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # The selected scene supplies the modern roster. This copy models
            # the MSI reserved spelling without claiming installed scene bytes.
            msi_shaped = root / 'msi-shaped-scene.txt'
            msi_shaped.write_bytes(re.sub(rb'\bindependents\b', b'slave', self.scene.read_bytes()))
            for name, scene in (('selected', self.scene), ('msi-shaped', msi_shaped)):
                with self.subTest(scene=name):
                    output = root / name
                    run = self.build(output, scene=scene, mapping=self.mapping)
                    self.assertEqual(run.returncode, 1, run.stdout)
                    self.assertIn('requires --native-faction-catalogue and --database-input-epoch', run.stderr)
                    self.assertFalse(output.exists())

            # This guard does not add the installed namespace to the v2 builder.
            output = root / 'msi-shaped-explicit-v2'
            run = self.build(output, self.standard, scene=msi_shaped)
            self.assertEqual(run.returncode, 1, run.stdout)
            self.assertIn('Native v2 roster differs or contains mixed epochs', run.stderr)
            self.assertFalse(output.exists())

    def test_genuine_legacy_scene_keeps_default_and_explicit_donor_outputs_equal(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            default, explicit = root / 'legacy-default', root / 'legacy-explicit'
            for output, database in ((default, None), (explicit, self.donor_database)):
                with self.subTest(database=database):
                    run = self.build(output, scene=self.donor_scene, database=database)
                    self.assertEqual(run.returncode, 0, run.stderr)
            for path in ('descr_strat.txt', self.database_path, 'build_report.json'):
                self.assertEqual((default / path).read_bytes(), (explicit / path).read_bytes())

    def test_standard_default_builds_selected_database_and_keeps_distinct_targets(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'standard-default'
            run = self.build(output, self.standard)
            self.assertEqual(run.returncode, 0, run.stderr)
            database = output / self.database_path
            self.assertEqual(database.read_bytes(), self.selected_database.read_bytes())
            self.assertEqual((output / 'descr_strat.txt').read_bytes(), self.scene.read_bytes())

            tree = ET.parse(database)
            declared = set(re.findall(rb'(?m)^faction[ \t]+([a-z0-9_]+)',
                                      (self.active / 'descr_sm_factions.txt').read_bytes()))
            targets = {node.get('target_faction').encode() for node in tree.iter()
                       if 'target_faction' in node.attrib}
            self.assertIn(b'independents', targets)
            self.assertNotIn(b'slave', targets)
            self.assertLessEqual(targets, declared)
            for label, expected, forbidden in (
                ('asc_aragon', 'castile', 'spain'), ('asc_england_1550', 'spain', 'castile'),
            ):
                rules = tree.findall(f".//faction_ai_label[@name='{label}']/invasion_decisions//min_entry")
                target_keys = {rule.get('target_faction') for rule in rules}
                self.assertIn(expected, target_keys)
                self.assertNotIn(forbidden, target_keys)

    def test_explicit_selected_and_donor_provider_controls_keep_existing_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            for epoch, provider in ((self.standard, self.selected_database), (self.donor, self.donor_database)):
                with self.subTest(epoch=epoch):
                    output = Path(directory) / epoch
                    run = self.build(output, epoch, database=provider)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertEqual((output / self.database_path).read_bytes(), self.selected_database.read_bytes())
                    self.assertEqual((output / 'descr_strat.txt').read_bytes(), self.scene.read_bytes())

    def test_swapped_epochs_archived_db_and_collision_refuse_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            colliding = root / 'colliding.xml'
            raw = self.selected_database.read_bytes()
            old = b'<min_entry target_faction="spain" />'
            self.assertEqual(raw.count(old), 1)
            colliding.write_bytes(raw.replace(old, b'<min_entry target_faction="castile" />'))
            # Source-only exports omit the root-era database. Always exercise an
            # existing XML body with a legacy operand as well as any real archive.
            mixed = root / 'mixed-epoch.xml'
            standardized = b'target_faction="independents"'
            self.assertIn(standardized, raw)
            mixed.write_bytes(raw.replace(standardized, b'target_faction="slave"', 1))
            controls = [
                (self.standard, self.donor_database),
                (self.donor, self.selected_database),
                (self.standard, mixed),
                (self.standard, colliding),
            ]
            if self.archived_database.is_file():
                controls.append((self.standard, self.archived_database))
            for i, (epoch, provider) in enumerate(controls):
                with self.subTest(epoch=epoch, provider=provider):
                    output = root / f'no-output-{i}'
                    run = self.build(output, epoch, database=provider)
                    self.assertEqual(run.returncode, 1, run.stdout)
                    self.assertIn('AI database provider differs for ' + epoch, run.stderr)
                    self.assertFalse(output.exists())

    def test_archived_scene_refuses_before_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            donor_scene = root / 'donor-roster.txt'
            rows = json.loads(self.catalogue.read_bytes())['factions']
            donor_keys = [row['legacy_native_id'] for row in rows]
            self.assertEqual(len(donor_keys), 93)
            self.assertEqual(len(set(donor_keys)), 93)
            header = 'campaign archive_probe\nstart_date 1180 summer\n'
            factions = ''.join(f'faction {key}, balanced smith\n' for key in donor_keys)
            donor_scene.write_bytes((header + factions).encode('ascii'))
            scenes = [donor_scene]
            if self.archived_scene.is_file():
                scenes.append(self.archived_scene)
            for i, scene in enumerate(scenes):
                with self.subTest(scene=scene):
                    output = root / f'no-output-{i}'
                    run = self.build(output, self.standard, scene=scene)
                    self.assertEqual(run.returncode, 1, run.stdout)
                    self.assertIn('Native v2 roster differs or contains mixed epochs', run.stderr)
                    self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
