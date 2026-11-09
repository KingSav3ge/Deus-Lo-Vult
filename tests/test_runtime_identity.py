"""Small read-only identity fixtures; no Windows/game installation is used."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'tools'
sys.path.insert(0, str(TOOLS))
from capture_runtime_identity import capture


SCENARIO = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'


def metadata(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def put(root, name, raw):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def write_json(root, name, value):
    return put(root, name, (json.dumps(value, indent=2) + '\n').encode())


class RuntimeIdentity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.source = self.base / 'source'
        self.mod = self.base / 'mod'
        self.exe = self.base / 'native-bin' / 'M2EX.exe'
        self.output = self.base / 'evidence'
        self.source.mkdir()
        self.mod.mkdir()
        # It would create a sentinel if executed. Capture only reads its bytes.
        self.raw_exe = ('#!/bin/sh\ntouch "' + str(self.base / 'LAUNCHED') + '"\n').encode()
        put(self.exe.parent, self.exe.name, self.raw_exe)
        self.exe.chmod(0o755)
        native = {'native.txt': b'canonical data',
                  'world/maps/campaign/imperial_campaign/descr_strat.txt': b'editor fixture'}
        for name, raw in native.items():
            put(self.source / 'data', name, raw)
        self.scenario = b'campaign imperial_campaign\nfaction spain, balanced smith\ndenari 1000\n'
        overlay = {SCENARIO: self.scenario, 'dlva.cfg': b'[features]\nmod=dlv_ascendance\n'}
        for name, raw in overlay.items():
            put(self.source / 'runtime-overlay/files', name, raw)
        self.donors = {
            'data/models/unit.cas': {'donor': 'DLV', 'source_relative': 'models/unit.cas',
                                     **metadata(b'donor model')},
            SCENARIO: {'donor': 'KU', 'source_relative': 'scenario.txt',
                       **metadata(b'intermediate scenario')},
        }
        write_json(self.source, 'CURRENT-BUILD.json', {
            'edition': '2026.10.30.2', 'checkpoint': 'test-source',
            'qualification': 'source_editor_checkpoint',
            'source_commit': 'a' * 40,
            'native_data': {name: metadata(raw) for name, raw in native.items()},
            'runtime_overlay': 'runtime-overlay/OVERLAY.json',
        })
        write_json(self.source, 'runtime-overlay/ASSET-DEPENDENCIES.json', {'files': self.donors})
        write_json(self.source, 'runtime-overlay/OVERLAY.json', {
            'files': {name: metadata(raw) for name, raw in overlay.items()}})
        write_json(self.source, 'config/runtime-target.json', {
            'original_executable_sha256': metadata(self.raw_exe)['sha256'],
            'tested_64_MiB_stack_copy_sha256': metadata(b'approved separate copy')['sha256'],
        })
        put(self.mod, 'data/native.txt', native['native.txt'])
        put(self.mod, 'data/models/unit.cas', b'donor model')
        for name, raw in overlay.items():
            put(self.mod, name, raw)

    def run_capture(self, output=None):
        return capture(self.source, self.mod, self.exe, output or self.output)

    def rewrite_manifest(self, name, transform):
        path = self.source / name
        document = json.loads(path.read_text())
        transform(document)
        write_json(self.source, name, document)

    def test_matches_effective_layer_order_without_git_or_native_execution(self):
        protected = {str(p): p.read_bytes() for root in (self.source, self.mod, self.exe.parent)
                     for p in root.rglob('*') if p.is_file()}
        result, report = self.run_capture()
        self.assertEqual(result['status'], 'CAPTURED_MATCHING_DECLARED_FILES')
        self.assertEqual(result['effective_expected_files'][SCENARIO]['source_layer'], 'runtime_overlay')
        self.assertEqual(result['effective_expected_files'][SCENARIO]['sha256'], metadata(self.scenario)['sha256'])
        self.assertEqual(result['executable']['identity'], ['recorded_original'])
        self.assertEqual(result['comparison']['missing'], [])
        self.assertEqual(result['comparison']['mismatched'], {})
        self.assertFalse(result['native_executed'])
        self.assertFalse(result['runtime_qualified'])
        self.assertEqual(set(result['native_gates'].values()), {'not_run'})
        self.assertIn('Git is not required', result['source']['identity_method'])
        self.assertEqual(json.loads(report.read_text())['installed']['inventory'], result['installed']['inventory'])
        self.assertFalse((self.base / 'LAUNCHED').exists())
        self.assertEqual(protected, {str(p): p.read_bytes()
                         for root in (self.source, self.mod, self.exe.parent)
                         for p in root.rglob('*') if p.is_file()})

    def test_wrong_scenario_and_missing_donor_are_distinct_diagnostics(self):
        put(self.mod, SCENARIO, b'wrong scenario')
        (self.mod / 'data/models/unit.cas').unlink()
        result, report = self.run_capture()
        self.assertEqual(result['status'], 'CAPTURED_WITH_DIFFERENCES')
        self.assertEqual(result['comparison']['missing'], ['data/models/unit.cas'])
        self.assertEqual(set(result['comparison']['mismatched']), {SCENARIO})
        self.assertEqual(result['comparison']['mismatched'][SCENARIO]['actual']['sha256'], metadata(b'wrong scenario')['sha256'])
        self.assertFalse(result['comparison']['expected_files_match'])
        self.assertTrue(report.is_file())

    def test_unexpected_cache_and_config_are_hashed_but_not_freshness_evidence(self):
        put(self.mod, 'data/world/maps/base/map.rwm', b'old cache bytes')
        put(self.mod, 'personal.ini', b'personal settings retained')
        result, _ = self.run_capture()
        self.assertEqual(result['status'], 'CAPTURED_WITH_DIFFERENCES')
        self.assertTrue(result['comparison']['expected_files_match'])
        self.assertEqual(set(result['comparison']['unexpected']),
                         {'data/world/maps/base/map.rwm', 'personal.ini'})
        cache = result['caches']['data/world/maps/base/map.rwm']
        self.assertEqual(cache['sha256'], metadata(b'old cache bytes')['sha256'])
        self.assertIn('mtime_ns', cache)
        self.assertIn('not_established', result['cache_freshness_and_loading'])
        self.assertIn('personal.ini', result['configuration_files'])

    def test_unknown_executable_is_diagnostic_and_never_qualified(self):
        self.exe.write_bytes(b'unregistered executable')
        result, _ = self.run_capture()
        self.assertEqual(result['executable']['identity'], ['unknown'])
        self.assertFalse(result['executable']['recognized'])
        self.assertFalse(result['executable']['runtime_qualified'])
        self.assertEqual(result['comparison']['status'], 'MATCH')
        self.assertEqual(result['status'], 'CAPTURED_WITH_DIFFERENCES')

    def test_recorded_separate_copy_is_identified_without_execution(self):
        self.exe.write_bytes(b'approved separate copy')
        result, _ = self.run_capture()
        self.assertEqual(result['executable']['identity'], ['recorded_64_MiB_stack_copy'])
        self.assertFalse(result['native_executed'])

    def test_existing_or_overlapping_output_is_preserved(self):
        self.output.mkdir()
        sentinel = put(self.output, 'keep.txt', b'preserve')
        for output in (self.output, self.source / 'capture', self.mod / 'capture',
                       self.exe.parent / 'capture'):
            with self.subTest(output=output), self.assertRaises(ValueError):
                self.run_capture(output)
        self.assertEqual(sentinel.read_bytes(), b'preserve')

    def test_output_parent_traversal_and_missing_parent_are_rejected(self):
        for output in (self.base / 'new' / 'evidence', self.base / 'source' / '..' / 'evidence'):
            with self.subTest(output=output), self.assertRaises(ValueError):
                self.run_capture(output)
        self.assertFalse(self.output.exists())

    def test_selected_tree_and_output_symlinks_are_rejected(self):
        outside = put(self.base, 'outside.txt', b'do not follow me')
        try:
            (self.mod / 'linked.txt').symlink_to(outside)
        except OSError as exc:
            if getattr(exc, "winerror", None) == 1314:
                self.skipTest("Windows symlink privilege unavailable; no security settings changed")
            raise
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            self.run_capture()
        self.assertFalse(self.output.exists())
        (self.mod / 'linked.txt').unlink()
        linked = self.base / 'linked-output-parent'
        linked.symlink_to(self.exe.parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            self.run_capture(linked / 'capture')

    def test_source_native_tampering_or_undeclared_file_rejected_before_output(self):
        put(self.source / 'data', 'native.txt', b'tampered')
        with self.assertRaisesRegex(ValueError, 'Source hash mismatch'):
            self.run_capture()
        self.assertFalse(self.output.exists())
        put(self.source / 'data', 'native.txt', b'canonical data')
        put(self.source / 'data', 'undeclared.txt', b'not declared')
        with self.assertRaisesRegex(ValueError, 'inventory differs'):
            self.run_capture()

    def test_source_overlay_tampering_rejected_before_output(self):
        put(self.source / 'runtime-overlay/files', SCENARIO, b'changed source overlay')
        with self.assertRaisesRegex(ValueError, 'Source hash mismatch'):
            self.run_capture()
        self.assertFalse(self.output.exists())

    def test_unsafe_manifest_path_or_duplicate_key_is_rejected(self):
        self.rewrite_manifest('runtime-overlay/ASSET-DEPENDENCIES.json',
                              lambda s: s['files'].update({'../outside': self.donors[SCENARIO]}))
        with self.assertRaisesRegex(ValueError, 'Unsafe'):
            self.run_capture()
        write_json(self.source, 'runtime-overlay/ASSET-DEPENDENCIES.json', {'files': self.donors})
        put(self.source, 'runtime-overlay/OVERLAY.json', b'{"files":{},"files":{}}')
        with self.assertRaisesRegex(ValueError, 'Duplicate JSON'):
            self.run_capture()

    def test_cross_layer_windows_case_collision_is_rejected(self):
        self.rewrite_manifest('runtime-overlay/ASSET-DEPENDENCIES.json',
                              lambda s: s['files'].update({'DATA/native.txt': {
                                  'donor': 'DLV', 'source_relative': 'native.txt',
                                  **metadata(b'canonical data')}}))
        with self.assertRaisesRegex(ValueError, 'Case-colliding'):
            self.run_capture()

    def test_cli_reports_compact_summary_and_differences_exit_code(self):
        put(self.mod, SCENARIO, b'wrong scenario')
        result = subprocess.run([sys.executable, '-B', str(TOOLS / 'capture_runtime_identity.py'),
                                 '--source-root', str(self.source), '--mod-root', str(self.mod),
                                 '--executable', str(self.exe), '--output', str(self.output)],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary['mismatched'], 1)
        self.assertNotIn('inventory', summary)
        self.assertLess(len(result.stdout), 1000)
        self.assertFalse((self.base / 'LAUNCHED').exists())


if __name__ == '__main__':
    unittest.main()
