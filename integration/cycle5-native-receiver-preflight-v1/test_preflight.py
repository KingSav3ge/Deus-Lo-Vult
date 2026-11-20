import contextlib
import copy
import ctypes
import io
import json
from pathlib import Path, PureWindowsPath
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parent))
import preflight as p

PLAN_PIN = 'a' * 64
SCENE = {
    'game': r'C:\Receiver\Game',
    'mod': r'C:\Receiver\Game\mods\DLVA_Test',
    'cache': r'C:\Receiver\Game\mods\DLVA_Test\data\world\maps\base',
    'saves': r'C:\Receiver\Game\mods\DLVA_Test\saves',
    'staged': r'C:\Proof\After',
    'backup': r'C:\Proof\Before',
    'protected_game': r'C:\Protected\Game',
    'protected_saves': r'C:\Protected\Saves',
}


class Fixture:
    def __init__(self, plan):
        self.markers = set()
        self.chains = {}
        self.files = {}
        self.stable = True
        paths = {role: PureWindowsPath(path) for role, path in plan['roots'].items()}
        for role, path in paths.items():
            self.chains[path] = tuple(str(part).lower() for part in (*reversed(path.parents), path))
        for row in plan['launch_files']:
            self.files[PureWindowsPath(row['path'])] = {key: row[key] for key in ('bytes', 'sha256')}
        for role, pin in (('mod', p.BEFORE), ('staged', p.AFTER), ('backup', p.BEFORE)):
            for target in p.TARGETS:
                self.files[paths[role] / target] = dict(pin)
        self.identities = {path: i for i, path in enumerate(self.files)}
        self.paths = paths

    def directory(self, path):
        return self.chains[path]

    def present(self, path):
        return path in self.markers

    def file(self, path, size):
        return self.identities[path], self.files[path]

    def verify_unchanged(self):
        p.require(self.stable, 'RECEIVER_CHANGED_DURING_CHECK')


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.plan = {
            'schema': 'dlva-cycle5-selector-receiver/1',
            'base': {'commit': p.BASE, 'tree': p.TREE},
            'roots': dict(SCENE),
            'launch_files': [
                {'path': SCENE['game'] + r'\M2EX.exe', 'bytes': 7, 'sha256': '1' * 64},
                {'path': SCENE['mod'] + r'\dlva.cfg', 'bytes': 8, 'sha256': '2' * 64},
                {'path': SCENE['game'] + r'\module.dll', 'bytes': 9, 'sha256': '3' * 64},
            ]
        }
        self.fs = Fixture(self.plan)
        self.result = {'status': 'HOLD', 'native': 'NOT_RUN', 'execution_authorized': False}

    def inspect(self, receipt=None, env=()):
        p.inspect(self.plan, PLAN_PIN, self.fs, env, receipt, self.result)

    def valid_boundary(self):
        with self.assertRaisesRegex(p.Hold, 'WRITE_BOUNDARY_UNKNOWN'):
            self.inspect()
        return {'schema': 'dlva-cycle5-write-boundary/1', 'plan_sha256': PLAN_PIN,
                'measurement_sha256': self.result['measurement_sha256'], 'scope': dict(p.BOUNDARY_SCOPES)}

    def test_exact_prerequisites_with_independent_fixture_receipt(self):
        self.inspect(self.valid_boundary())
        self.assertEqual(self.result['status'], 'BOUNDARY_RECEIPT_MATCHES_READ_ONLY_CHECKS')
        self.assertFalse(self.result['execution_authorized'])
        self.assertEqual(self.result['native'], 'NOT_RUN')

    def test_clean_pins_alone_hold(self):
        self.valid_boundary()
        self.assertEqual(self.result['status'], 'HOLD')
        self.assertEqual(self.result['pins'], 'EXACT_CONTROL_POSTIMAGES_AND_ROLLBACK')

    def test_stale_boundary_measurement_holds(self):
        receipt = self.valid_boundary()
        path = self.fs.paths['game'] / 'M2EX.exe'
        self.fs.identities[path] = 99
        with self.assertRaisesRegex(p.Hold, 'WRITE_BOUNDARY_UNVERIFIED_OR_STALE'):
            self.inspect(receipt)

    def test_stale_plan_or_unenforced_boundary_holds(self):
        receipt = self.valid_boundary()
        for update in ({'plan_sha256': 'b' * 64}, {'scope': {'launcher_and_child_processes': 'UNKNOWN'}}):
            with self.subTest(update=update), self.assertRaisesRegex(p.Hold, 'WRITE_BOUNDARY_UNVERIFIED_OR_STALE'):
                self.inspect(dict(receipt, **update))

    def test_wrong_source_baseline_holds(self):
        self.plan['base']['commit'] = 'a' * 40
        with self.assertRaisesRegex(p.Hold, 'PLAN_BASE'):
            self.inspect()

    def test_ambiguous_windows_spellings_hold(self):
        for path in (r'C:relative', r'C:\A\..\B', r'C:\A\B.', r'C:\A\B:stream',
                     r'C:\A\AUX.txt', r'C:\A\~1', r'C:\\A', r'\\server\share\path',
                     r'\\?\C:\A', 'C:/A/B', 'C:\\'):
            with self.subTest(path=path), self.assertRaises(p.Hold):
                p.local_path(path)

    def test_nested_save_inside_cache_holds(self):
        self.plan['roots']['saves'] = SCENE['cache'] + r'\saves'
        with self.assertRaisesRegex(p.Hold, 'RECEIVER_ROOT_TOPOLOGY'):
            self.inspect()

    def test_protected_overlap_is_case_insensitive(self):
        self.plan['roots']['protected_game'] = SCENE['game'].lower()
        with self.assertRaisesRegex(p.Hold, 'PROTECTED_OR_STAGING_ROOT_OVERLAP'):
            self.inspect()

    def test_wrong_mod_route_holds(self):
        self.plan['roots']['mod'] = r'C:\Other\DLVA_Test'
        with self.assertRaisesRegex(p.Hold, 'RECEIVER_ROOT_TOPOLOGY'):
            self.inspect()

    def test_protected_directory_identity_alias_holds(self):
        protected = self.fs.paths['protected_game']
        stage = self.fs.paths['staged']
        self.fs.chains[stage] = self.fs.chains[stage][:-1] + (self.fs.chains[protected][-1],)
        with self.assertRaisesRegex(p.Hold, 'ROOT_IDENTITY_ALIAS'):
            self.inspect()

    def test_protected_ancestor_identity_alias_holds(self):
        game = self.fs.paths['game']
        protected_save = self.fs.paths['protected_saves']
        self.fs.chains[protected_save] = self.fs.chains[protected_save][:-1] + (
            self.fs.chains[game][-1], 'unexpected-child')
        with self.assertRaisesRegex(p.Hold, 'ROOT_IDENTITY_ALIAS'):
            self.inspect()

    def test_missing_engine_pin_and_extra_executable_hold(self):
        original = copy.deepcopy(self.plan['launch_files'])
        self.plan['launch_files'] = original[1:]
        with self.assertRaisesRegex(p.Hold, 'ENGINE_OR_CFG_PIN_MISSING'):
            self.inspect()
        self.plan['launch_files'] = original + [dict(original[0], path=SCENE['game'] + r'\Other.exe')]
        with self.assertRaisesRegex(p.Hold, 'LAUNCH_FILE_SCOPE'):
            self.inspect()

    def test_ambient_steam_signals_hold(self):
        with self.assertRaisesRegex(p.Hold, 'OBSERVED_STEAM_REDIRECT_SIGNAL'):
            self.inspect(env={'sTeAmAppId': ''})
        for role in ('mod', 'game'):
            with self.subTest(role=role), self.assertRaisesRegex(p.Hold, 'OBSERVED_STEAM_REDIRECT_SIGNAL'):
                self.fs.markers = {self.fs.paths[role] / 'steam_appid.txt'}
                self.inspect()

    def test_loose_compiled_provider_holds(self):
        for suffix in ('.strings.bin', '.txt.strings.bin'):
            for target in p.TARGETS:
                with self.subTest(suffix=suffix, target=target), self.assertRaisesRegex(p.Hold, 'LOOSE_COMPILED_SELECTOR_PRESENT'):
                    self.fs.markers = {(self.fs.paths['mod'] / target).with_suffix(suffix)}
                    self.inspect()

    def test_control_postimages_backup_and_launch_pins_all_checked(self):
        for path in list(self.fs.files):
            with self.subTest(path=str(path)), self.assertRaisesRegex(p.Hold, 'FILE_PIN_MISMATCH'):
                before = self.fs.files[path]
                self.fs.files[path] = dict(before, sha256='0' * 64)
                try:
                    self.inspect()
                finally:
                    self.fs.files[path] = before

    def test_mixed_control_pair_holds(self):
        self.fs.files[self.fs.paths['mod'] / p.TARGETS[1]] = p.AFTER
        with self.assertRaisesRegex(p.Hold, 'FILE_PIN_MISMATCH'):
            self.inspect()

    def test_aliased_backup_file_holds(self):
        control = self.fs.paths['mod'] / p.TARGETS[0]
        backup = self.fs.paths['backup'] / p.TARGETS[0]
        self.fs.identities[backup] = self.fs.identities[control]
        with self.assertRaisesRegex(p.Hold, 'FILE_IDENTITY_ALIAS'):
            self.inspect()

    def test_drift_during_check_holds(self):
        self.fs.stable = False
        with self.assertRaisesRegex(p.Hold, 'RECEIVER_CHANGED_DURING_CHECK'):
            self.inspect()


class PrimitiveTest(unittest.TestCase):
    def test_reparse_bits_hold_before_filesystem_traversal(self):
        files = object.__new__(p.WindowsFiles)
        files.attrs = lambda path: p.REPARSE_POINT | 0x10
        with self.assertRaisesRegex(p.Hold, 'REPARSE_POINT_OR_JUNCTION'):
            files.attributes(PureWindowsPath(r'C:\Doe\Junction'))

    def test_missing_versus_unobservable_attribute(self):
        files = object.__new__(p.WindowsFiles)
        files.attrs = lambda path: 0xffffffff
        path = PureWindowsPath(r'C:\Doe\marker')
        for error in (2, 3, 5):
            files.ctypes = SimpleNamespace(get_last_error=lambda: error)
            if error == 2:
                self.assertIsNone(files.attributes(path, allow_missing=True))
            else:
                with self.assertRaisesRegex(p.Hold, 'WINDOWS_ATTRIBUTES_UNAVAILABLE'):
                    files.attributes(path, allow_missing=True)

    def test_fixed_volume_mapping_and_alias_refusal(self):
        files = object.__new__(p.WindowsFiles)
        files.ctypes = ctypes
        files.drive_type = lambda anchor: 3
        for target in (r'\Device\HarddiskVolume7', r'\??\C:\Protected', r'\Device\Mup\share'):
            def query(drive, buffer, count):
                buffer.value = target
                return len(target)
            files.device = query
            if target.endswith('Volume7'):
                self.assertEqual(files.drive_binding('C:' + chr(92)), target.lower())
            else:
                with self.subTest(target=target), self.assertRaisesRegex(p.Hold, 'FIXED_UNALIASED_DRIVE_REQUIRED'):
                    files.drive_binding('C:' + chr(92))

    def test_read_error_returns_hold_with_no_positive_status(self):
        with patch.object(p, 'WindowsFiles'), patch.object(p, 'read_binding'), contextlib.redirect_stdout(io.StringIO()) as raw:
            with patch.object(p, 'inspect', side_effect=OSError('simulated read or close failure')):
                self.assertEqual(p.main(['--plan', 'unused', '--plan-sha256', 'unused']), 2)
        self.assertEqual(json.loads(raw.getvalue()), {
            'status': 'HOLD', 'reason': 'OSError', 'native': 'NOT_RUN', 'execution_authorized': False,
        })

    def test_read_handle_hash_exact_and_link_rejected(self):
        files = object.__new__(p.WindowsFiles)
        files.chain = lambda path, file: (['fixture-root', 'file'], path.stat())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'file'
            path.write_bytes(b'exact')
            self.assertEqual(files.file(path, 5)[1], {'bytes': 5, 'sha256': p.digest(b'exact')})
            (Path(tmp) / 'alias').hardlink_to(path)
            with self.assertRaisesRegex(p.Hold, 'FILE_LINK_COUNT_OR_SIZE'):
                files.file(path, 5)

    def test_read_handle_identity_mismatch(self):
        files = object.__new__(p.WindowsFiles)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            actual, wrong = root / 'actual', root / 'wrong'
            actual.write_bytes(b'exact')
            wrong.write_bytes(b'exact')
            files.chain = lambda path, file: (['stale'], wrong.stat())
            with self.assertRaisesRegex(p.Hold, 'FILE_HANDLE_IDENTITY_MISMATCH'):
                files.file(actual, 5)

    def test_pins_seal_json_bytes_and_duplicate_keys_hold(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'binding.json'
            raw = b'{"exact": true}'
            path.write_bytes(raw)
            self.assertEqual(p.read_binding(path, p.digest(raw)), {'exact': True})
            with self.assertRaisesRegex(p.Hold, 'BINDING_BYTES_MISMATCH'):
                p.read_binding(path, '0' * 64)
            invalid = b'{"scope": true,"scope": false}'
            path.write_bytes(invalid)
            with self.assertRaisesRegex(p.Hold, 'DUPLICATE_JSON_KEY'):
                p.read_binding(path, p.digest(invalid))

    @unittest.skipIf(p.os.name == 'nt', 'unsupported-platform path is Linux-only')
    def test_non_windows_cli_refuses_before_input_io(self):
        read = Mock(side_effect=AssertionError('unexpected I/O'))
        with patch.object(p, 'read_binding', read), contextlib.redirect_stdout(io.StringIO()) as raw:
            self.assertEqual(p.main(['--plan', 'unused', '--plan-sha256', 'unused']), 2)
        read.assert_not_called()
        self.assertEqual(json.loads(raw.getvalue()), {
            'status': 'HOLD', 'reason': 'WINDOWS_RECEIVER_REQUIRED',
            'native': 'NOT_RUN', 'execution_authorized': False
        })


if __name__ == '__main__':
    unittest.main()
