"""Focused literal-repair and truthful-readiness regressions; no engine calls."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

TOOL = Path(__file__).resolve().parents[1] / 'tools/stage_title_case_bindings_1180.py'
spec = importlib.util.spec_from_file_location('title_stage', TOOL)
stage = importlib.util.module_from_spec(spec); spec.loader.exec_module(stage)


def native_region(name='A', town='Town', legion=True):
    return (name + '\n' + ('legion: L' + name + '\n' if legion else '') + town +
            '\nengland\nRebels\n1 2 3\nnone\n5\n1\nreligions { catholic 100 }\n').encode()


class FormatTests(unittest.TestCase):
    def test_native_comment_and_encoding_rules(self):
        self.assertEqual(stage.active('Image "one;two" ; comment'), 'Image "one;two"')
        self.assertEqual(stage.decode('title'.encode('utf-16')), 'title')
        self.assertEqual(stage.decode(b'\x96'), '\u2013')

    def test_duplicate_json_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON'):
            json.loads('{"x":1,"x":2}', object_pairs_hook=stage.unique)

    def test_record_duplicates_and_original_byte_boundaries_preserved(self):
        raw = (b'; header\r\r\nAncillary A\r\r\nType office\r\r\n'
               b'Trigger same ; first\r\r\nAcquireAncillary A chance 100\r\r\n'
               b'Trigger same\r\r\nAcquireAncillary A chance 50\r\r\n')
        result = stage.records(raw)
        self.assertEqual([(x['kind'], x['name'], x['occurrence']) for x in result],
                         [('Ancillary', 'A', 1), ('Trigger', 'same', 1), ('Trigger', 'same', 2)])
        self.assertEqual(b''.join(x['raw'] for x in result), raw[result[0]['start']:])

    def test_ambiguous_ancillary_definition_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous ancillary'):
            stage.records(b'Ancillary A\nType office\nAncillary A\nType office\n')

    def test_native_regions_with_and_without_legion_and_wasteland(self):
        raw = native_region() + native_region('B', 'Other', False) + b'Wasteland\nwasteland\n4 5 6\n'
        self.assertEqual(stage.region_names(raw), {'A': 'Town', 'B': 'Other'})

    def test_unknown_region_format_and_duplicate_identity_rejected(self):
        for raw in [native_region() + b'unknown\n', native_region() * 2]:
            with self.subTest(raw=raw[-20:]), self.assertRaises(ValueError):
                stage.region_names(raw)

    def test_scenario_unknown_or_duplicate_region_rejected(self):
        for raw in [b'region Missing\n', b'region A\nregion A\n']:
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, 'Scenario'):
                stage.scenario_bindings(raw, {'A': 'Town'})

    def test_asset_extension_is_literal_and_metadata_is_not_physical_proof(self):
        titles = {'A': {'code': 'Image crown.tga'}}
        entry = {'operation': 'copy', 'bytes': 4, 'sha256': 'a' * 64,
                 'source': {'provider': 'original_donor_backup', 'path': 'blobs/a',
                            'bytes': 4, 'sha256': 'a' * 64}}
        result = stage.title_asset_declarations(titles, {'data/ui/Ancillaries/crown.tga': entry})
        self.assertEqual(len(result), 1)
        self.assertFalse(result[0]['physical_source_bytes_verified'])
        with self.assertRaisesRegex(ValueError, 'Missing/ambiguous'):
            stage.title_asset_declarations(titles, {'data/ui/Ancillaries/crown.tga.tga': entry})
        with self.assertRaisesRegex(ValueError, 'Missing/ambiguous'):
            stage.title_asset_declarations(titles, {'data/ui/Ancillaries/crown.tga': entry,
                                                   'data/ui/ancillaries/CROWN.TGA': entry})


class RealSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        name = os.environ.get('DLVA_TITLE_BINDING_FIXTURE')
        if not name:
            raise unittest.SkipTest('Explicit private source paths absent; set DLVA_TITLE_BINDING_FIXTURE')
        cls.paths = json.loads(Path(name).read_text(encoding='utf-8-sig'))
        if set(cls.paths) != {'repository', 'ancillaries'}:
            raise ValueError('Invalid private input contract')
        cls.repository = Path(cls.paths['repository'])
        cls.ancillaries = Path(cls.paths['ancillaries'])
        cls.raw = cls.ancillaries.read_bytes()
        cls.regions = stage.region_names((cls.repository /
            'profiles/1180-observed/payload/data/world/maps/base/descr_regions.txt').read_bytes())
        cls.owned, _ = stage.scenario_bindings((cls.repository /
            'profiles/1180-observed/payload/data/world/maps/campaign/imperial_campaign/descr_strat.txt').read_bytes(), cls.regions)

    def build(self, output):
        return stage.build(self.repository, self.ancillaries, output)

    def test_exact_two_case_bytes_and_all_definitions_preserved(self):
        result, evidence = stage.repair(self.raw, self.regions, self.owned)
        self.assertEqual(stage.sha(result), stage.RESULT_SHA)
        self.assertEqual(len(result), 938257)
        self.assertEqual(sum(a != b for a, b in zip(self.raw, result)), 2)
        self.assertEqual([(x['old'], x['new'], x['region']) for x in evidence],
                         [('badajoz', 'Badajoz', 'Badajoz_Province'), ('acre', 'Acre', 'Acre_Province')])
        before = [x['raw'] for x in stage.records(self.raw) if x['kind'] == 'Ancillary']
        after = [x['raw'] for x in stage.records(result) if x['kind'] == 'Ancillary']
        self.assertEqual(len(before), 700); self.assertEqual(before, after)

    def test_ambiguous_case_target_rejected(self):
        changed = dict(self.regions); changed['Duplicate'] = 'badajoz'
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            stage.repair(self.raw, changed, self.owned)

    def test_inactive_target_rejected(self):
        with self.assertRaisesRegex(ValueError, 'inactive'):
            stage.repair(self.raw, self.regions, self.owned - {'Acre_Province'})

    def test_changed_ancillary_preimage_rejected(self):
        with self.assertRaisesRegex(ValueError, 'preimage changed'):
            stage.repair(self.raw + b'\n', self.regions, self.owned)

    def test_actual_profile_readiness_is_not_activation(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'stage'; report = self.build(output)
            self.assertEqual(report['title_definitions'], 370)
            self.assertEqual(report['ancillary_definitions_preserved'], 700)
            self.assertEqual(report['trigger_occurrences_preserved'], 1616)
            self.assertEqual(report['title_assignment_occurrences'], 431)
            self.assertEqual(report['localization_keys_verified'], 1108)
            self.assertEqual(len(report['title_assets']), 254)
            self.assertEqual(len(report['unresolved_settlement_names']), 89)
            self.assertNotIn('acre', report['unresolved_settlement_names'])
            self.assertNotIn('badajoz', report['unresolved_settlement_names'])
            self.assertEqual(report['defined_but_inactive_settlement_names'], ['Aberdeen', 'Adana', 'Caen', 'Edessa'])
            self.assertFalse(report['physical_title_assets_verified'])
            self.assertFalse(report['profile_contains_rebased_required_traits'])
            self.assertEqual(report['profile_native_campaign_scripts'], [])
            self.assertTrue(report['mandatory_titles']); self.assertTrue(report['mandatory_education'])
            self.assertFalse(report['player_core_toggles'])
            self.assertFalse(report['beta_mechanics_ready']); self.assertFalse(report['native_activation'])
            self.assertEqual(report['native_tests'], 'not_run')
            self.assertEqual(report, json.loads((output / 'TITLE-BINDINGS-RECEIPT.json').read_text()))

    def test_existing_output_and_repository_protected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'Output must be new'):
                self.build(folder)
        target = self.repository / 'UNCREATED-title-stage-test'
        self.assertFalse(target.exists())
        with self.assertRaisesRegex(ValueError, 'outside'):
            self.build(target)
        self.assertFalse(target.exists())

    def test_payload_truncation_prevents_receipt_and_retains_partial(self):
        original = Path.write_bytes
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'stage'; target = output / stage.OUTPUT
            def truncate(path, raw):
                if path == target:
                    original(path, raw[:-1]); return len(raw)
                return original(path, raw)
            with mock.patch.object(Path, 'write_bytes', new=truncate):
                with self.assertRaisesRegex(ValueError, 'Emitted title payload differs'):
                    self.build(output)
            self.assertEqual(target.stat().st_size, 938256)
            self.assertFalse((output / 'TITLE-BINDINGS-RECEIPT.json').exists())

    def test_corrupt_receipt_never_published(self):
        original = Path.write_bytes
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'stage'; pending = output / 'TITLE-BINDINGS-RECEIPT.pending.json'
            def corrupt(path, raw):
                return original(path, raw[:-1] if path == pending else raw)
            with mock.patch.object(Path, 'write_bytes', new=corrupt):
                with self.assertRaisesRegex(ValueError, 'Receipt readback differs'):
                    self.build(output)
            self.assertTrue(pending.is_file())
            self.assertFalse((output / 'TITLE-BINDINGS-RECEIPT.json').exists())

    def test_final_payload_corruption_quarantines_receipt(self):
        original_write, original_rename = Path.write_bytes, Path.rename
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'stage'; pending = output / 'TITLE-BINDINGS-RECEIPT.pending.json'; target = output / stage.OUTPUT
            def corrupt(path, destination):
                result = original_rename(path, destination)
                if path == pending:
                    original_write(target, target.read_bytes()[:-1])
                return result
            with mock.patch.object(Path, 'rename', new=corrupt):
                with self.assertRaisesRegex(ValueError, 'Final title readback differs'):
                    self.build(output)
            self.assertFalse((output / 'TITLE-BINDINGS-RECEIPT.json').exists())
            self.assertTrue((output / 'FAILED-TITLE-BINDINGS-RECEIPT.json').is_file())

    def test_actual_cli_and_changed_source_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); output = root / 'stage'
            args = [sys.executable, '-I', '-S', '-B', str(TOOL), '--repository', str(self.repository),
                    '--ancillaries', str(self.ancillaries), '--output', str(output)]
            good = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertFalse(json.loads(good.stdout)['native_activation'])
            altered = root / 'input/changed.txt'; altered.parent.mkdir(); altered.write_bytes(self.raw + b'\n')
            args[args.index('--ancillaries') + 1] = str(altered)
            args[args.index('--output') + 1] = str(root / 'bad-stage')
            bad = subprocess.run(args, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 2); self.assertFalse((root / 'bad-stage').exists())


if __name__ == '__main__':
    unittest.main()
