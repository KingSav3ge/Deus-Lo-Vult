"""Scope, byte integrity and fail-closed tests for the native hypothesis handoff."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from prepare_faction_status_experiment import SCENARIO, prepare


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class FactionStatusExperiment(unittest.TestCase):
    def symlink_or_skip(self, link, target, *, target_is_directory=False):
        try:
            link.symlink_to(target, target_is_directory=target_is_directory)
        except OSError as error:
            if getattr(error, 'winerror', None) == 1314:
                self.skipTest('symlink fixture privilege unavailable; link protection not exercised here')
            raise

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / 'source'
        self.root.mkdir()
        self.overlay = self.root / 'runtime-overlay'
        self.files = self.overlay / 'files'
        self.output = self.base / 'candidate'
        self.source = (
            b'; preserved comment\r\ncampaign imperial_campaign\r\n'
            b'faction empty_lf, balanced smith\nai_label asc_empty\ndenari 10000\n\n'
            b'faction empty_crlf, balanced smith\r\nai_label asc_empty2\r\ndenari 10000\r\n\r\n'
            b'faction occupied, balanced smith\nai_label asc_occupied\ndenari 10000\n'
            b'settlement\n{\nregion Original_Owner_Region\n}\n'
            b'character\tAl\xe9n, named character, male, leader\narmy\nunit Bodyguard exp 1\n'
            b'faction character_only, balanced smith\nai_label asc_character\ndenari 10000\n'
            b'character\tPreserve, named character, male, leader\n'
            b'faction units_only, balanced smith\nai_label asc_units\ndenari 10000\nunit Bodyguard exp 1\n'
            b'faction slave, balanced smith\nai_label slave_faction\ndenari 10000\n'
        )
        self.write_overlay(self.source)
        fixture = self.root / 'data/editor-fixture.txt'
        fixture.parent.mkdir()
        fixture.write_bytes(b'original owners and editor fixture\r\n')

    def write_overlay(self, scenario):
        contents = {SCENARIO: scenario, 'data/dependency.txt': b'immutable overlay dependency\r\n'}
        manifest = {'files': {}}
        for relative, raw in contents.items():
            path = self.files / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            manifest['files'][relative] = {'bytes': len(raw), 'sha256': sha(raw)}
        (self.overlay / 'OVERLAY.json').write_text(json.dumps(manifest))

    def snapshot(self):
        return {str(p.relative_to(self.root)): p.read_bytes()
                for p in self.root.rglob('*') if p.is_file()}

    def test_exact_additions_preserve_live_ownership_fixture_and_source_bytes(self):
        original = self.snapshot()
        receipt = prepare(self.root, self.output)
        candidate = (self.output / SCENARIO).read_bytes()
        expected = self.source.replace(
            b'ai_label asc_empty\ndenari 10000\n',
            b'ai_label asc_empty\ndead_until_resurrected\ndenari 10000\n').replace(
            b'ai_label asc_empty2\r\ndenari 10000\r\n',
            b'ai_label asc_empty2\r\ndead_until_resurrected\r\ndenari 10000\r\n')
        self.assertEqual(candidate, expected)
        restored = candidate.replace(b'dead_until_resurrected\r\n', b'').replace(b'dead_until_resurrected\n', b'')
        self.assertEqual(restored, self.source)
        self.assertEqual(self.snapshot(), original)
        self.assertEqual([c['faction'] for c in receipt['changes']], ['empty_lf', 'empty_crlf'])
        self.assertEqual(receipt['source_scenario']['sha256'], sha(self.source))
        self.assertEqual(receipt['candidate_scenario']['sha256'], sha(candidate))
        self.assertFalse(receipt['native_tested'])
        self.assertFalse(receipt['campaign_start_verified'])
        self.assertTrue(receipt['exact_inverse_restoration_verified'])
        self.assertIn('UNTESTED_NATIVE_HYPOTHESIS', receipt['status'])
        self.assertEqual({p.relative_to(self.output).as_posix() for p in self.output.rglob('*') if p.is_file()},
                         {SCENARIO, 'EXPERIMENT.json'})

    def test_settlement_only_actor_is_not_marked_dormant(self):
        source = self.source.replace(b'character\tAl\xe9n, named character, male, leader\narmy\nunit Bodyguard exp 1\n', b'')
        self.write_overlay(source)
        receipt = prepare(self.root, self.output)
        self.assertNotIn('occupied', [c['faction'] for c in receipt['changes']])
        self.assertIn(b'region Original_Owner_Region', (self.output / SCENARIO).read_bytes())

    def test_native_faction_behavior_options_are_preserved(self):
        source = self.source.replace(b'faction empty_lf, balanced smith', b'faction empty_lf, religious caesar').replace(
            b'faction occupied, balanced smith', b'faction occupied, fortified genghis')
        self.write_overlay(source)
        prepare(self.root, self.output)
        candidate = (self.output / SCENARIO).read_bytes()
        self.assertIn(b'faction empty_lf, religious caesar\n', candidate)
        self.assertIn(b'faction occupied, fortified genghis\n', candidate)
        self.assertEqual(candidate.replace(b'dead_until_resurrected\r\n', b'').replace(b'dead_until_resurrected\n', b''), source)

    def test_refuses_hash_mismatch_in_any_overlay_file_before_writing(self):
        for relative in [SCENARIO, 'data/dependency.txt']:
            with self.subTest(relative=relative):
                self.write_overlay(self.source)
                (self.files / relative).write_bytes(b'tampered')
                with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                    prepare(self.root, self.output)
                self.assertFalse(self.output.exists())

    def test_refuses_missing_scenario_manifest_entry_and_lfs_pointer(self):
        path = self.overlay / 'OVERLAY.json'
        manifest = json.loads(path.read_text())
        del manifest['files'][SCENARIO]
        path.write_text(json.dumps(manifest))
        with self.assertRaisesRegex(ValueError, 'scenario must be present'):
            prepare(self.root, self.output)
        self.assertFalse(self.output.exists())
        self.write_overlay(b'version https://git-lfs.github.com/spec/v1\noid sha256:' + b'0' * 64 + b'\nsize 1\n')
        with self.assertRaisesRegex(ValueError, 'Git LFS pointer'):
            prepare(self.root, self.output)
        self.assertFalse(self.output.exists())

    def test_refuses_malformed_or_ambiguous_scenario_without_output(self):
        variants = [
            self.source.replace(b'faction empty_crlf,', b'faction empty_lf,'),
            self.source.replace(b'faction empty_lf,', b'faction empty_lf'),
            self.source.replace(b'denari 10000\n\n', b'denari 10000\ndenari 1\n\n', 1),
            self.source.replace(b'denari 10000\n\n', b'ai_label missing_denari\n\n', 1),
            self.source.replace(b'denari 10000\n\n', b'denari 10000\ndead_until_resurrected\n\n', 1),
            self.source.replace(b'denari 10000\n\n', b'denari 10000\nrelative Unknown, Other\n\n', 1),
            self.source.replace(b'region Original_Owner_Region\n}', b'region Original_Owner_Region\n'),
            self.source.replace(b'settlement\n{\nregion Original_Owner_Region\n}', b'settlement\nregion Original_Owner_Region'),
            self.source.replace(b'region Original_Owner_Region', b'character\tIllegal, named character'),
            self.source.replace(b'campaign imperial_campaign', b'campaign other'),
        ]
        for index, source in enumerate(variants):
            with self.subTest(variant=index):
                self.write_overlay(source)
                with self.assertRaises(ValueError):
                    prepare(self.root, self.output)
                self.assertFalse(self.output.exists())

    def test_refuses_existing_output_or_source_overlap_and_preserves_sentinel(self):
        self.output.mkdir()
        sentinel = self.output / 'keep.txt'
        sentinel.write_bytes(b'preserve')
        for output in [self.output, self.root, self.root / 'candidate', self.base]:
            with self.subTest(output=output), self.assertRaises(ValueError):
                prepare(self.root, output)
        self.assertEqual(sentinel.read_bytes(), b'preserve')
        self.assertFalse((self.root / 'candidate').exists())

    def test_refuses_output_symlinks_including_dangling_links(self):
        outside = self.base / 'outside'
        outside.mkdir()
        link = self.base / 'link'
        self.symlink_or_skip(link, outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            prepare(self.root, link / 'candidate')
        self.assertFalse((outside / 'candidate').exists())
        link.unlink()
        self.symlink_or_skip(link, self.base / 'missing', target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            prepare(self.root, link / 'candidate')

    def test_refuses_source_file_and_parent_symlinks(self):
        dependency = self.files / 'data/dependency.txt'
        outside = self.base / 'dependency.txt'
        outside.write_bytes(dependency.read_bytes())
        dependency.unlink()
        self.symlink_or_skip(dependency, outside)
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            prepare(self.root, self.output)
        self.assertFalse(self.output.exists())
        dependency.unlink()
        dependency.write_bytes(outside.read_bytes())
        original = self.files / 'data'
        renamed = self.files / 'source-data'
        original.rename(renamed)
        self.symlink_or_skip(original, renamed, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            prepare(self.root, self.output)
        self.assertFalse(self.output.exists())

    def test_refuses_manifest_path_traversal(self):
        path = self.overlay / 'OVERLAY.json'
        for bad in ['../outside', '/absolute', 'C:/outside', r'C:\outside', r'\\server\share']:
            with self.subTest(path=bad):
                self.write_overlay(self.source)
                manifest = json.loads(path.read_text())
                manifest['files'][bad] = {'bytes': 1, 'sha256': '0' * 64}
                path.write_text(json.dumps(manifest))
                with self.assertRaises(ValueError):
                    prepare(self.root, self.output)
                self.assertFalse(self.output.exists())

    def test_write_failure_leaves_explicit_incomplete_marker_without_touching_source(self):
        original = self.snapshot()
        real_open = Path.open

        def fail_receipt(path, *args, **kwargs):
            if path == self.output / 'EXPERIMENT.json':
                raise OSError('simulated disk write failure')
            return real_open(path, *args, **kwargs)

        with mock.patch.object(Path, 'open', fail_receipt):
            with self.assertRaisesRegex(OSError, 'simulated disk'):
                prepare(self.root, self.output)
        self.assertTrue((self.output / 'PREPARATION-INCOMPLETE.txt').is_file())
        self.assertFalse((self.output / 'EXPERIMENT.json').exists())
        self.assertEqual(self.snapshot(), original)


if __name__ == '__main__':
    unittest.main()
