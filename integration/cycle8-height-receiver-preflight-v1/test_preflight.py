"""Synthetic tests. These never open Windows game paths or start a child process."""

from contextlib import redirect_stdout
from copy import deepcopy
from datetime import datetime, timezone
from io import StringIO
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

code = runpy.run_path(str(Path(__file__).with_name('preflight.py')))
Hold = code['Hold']
NOW = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
D = '1' * 64
E = '2' * 64
F = '3' * 64


class FakeFiles:
    def __init__(self, files):
        self.pins = files
        self.warm = set()
        self.aliases = {}
        self.closed = False
        self.fail_final_readback = False

    def directory(self, path):
        return [self.aliases.get(part, str(part).lower())
                for part in (*reversed(path.parents), path)]

    def present(self, path):
        return path.name in self.warm

    def file(self, path, size):
        return self.aliases.get(path, str(path).lower()), self.pins[path]

    def verify_unchanged(self):
        if self.fail_final_readback:
            raise Hold('RECEIVER_CHANGED_DURING_CHECK')
        self.closed = True


class ReceiverTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.helper = code['files_helper']()

    def setUp(self):
        steam = r'V:\Steam'
        library = r'V:\Test Library'
        game = library + r'\steamapps\common\Medieval II'
        mod = game + r'\mods\Height Control'
        profile = r'V:\QAProfile'
        self.plan = {
            'schema': code['PLAN_SCHEMA'], 'base': code['BASE'], 'availability': 'EXISTING_SPARE',
            'receiver_kind': 'EXISTING_WINDOWS_VM', 'm2ex_version': code['ENGINE_VERSION'],
            'context': dict.fromkeys(code['CONTEXT'], E),
            'roots': {
                'steam': steam, 'library': library, 'game': game, 'mod': mod, 'profile': profile,
                'userdata': steam + r'\userdata', 'saves': mod + r'\saves',
                'logs': mod + r'\logs', 'temp': profile + r'\Temp',
            },
            'files': [
                {'path': game + r'\M2EX.exe', 'bytes': 20, 'sha256': code['ENGINE_SHA256']},
                {'path': game + r'\mss64.dll', 'bytes': 23, 'sha256': E},
                {'path': mod + r'\dlva.cfg', 'bytes': 24, 'sha256': F},
                {'path': steam + r'\steam.exe', 'bytes': 25, 'sha256': E},
            ],
        }
        self.roots, self.files = code['check_paths'](self.plan, self.helper)
        self.fs = FakeFiles(deepcopy(self.files))
        self.environment = {}
        self.boundary = {
            'schema': code['BOUNDARY_SCHEMA'], 'plan_sha256': D,
            'context': deepcopy(self.plan['context']), 'observed_at': '2026-11-20T11:58:00Z',
            'valid_until': '2026-11-20T12:03:00Z',
            'scopes': {scope: {'result': expected, 'evidence_sha256': E}
                       for scope, expected in code['SCOPES'].items()},
            'local_measurement_sha256': self.measure(),
        }
        self.fs.closed = False

    def measure(self):
        return code['measure'](self.roots, self.files, self.helper, self.fs, self.environment)

    def inspect(self):
        return code['inspect'](self.plan, D, self.boundary, NOW, lambda: self.helper,
                               lambda helper: self.fs, self.environment)

    def held(self, reason):
        with self.assertRaisesRegex(Hold, reason):
            self.inspect()

    def test_complete_vm_evidence_binds_after_readback(self):
        self.assertEqual(self.inspect(), self.boundary['local_measurement_sha256'])
        self.assertTrue(self.fs.closed)

    def test_existing_dedicated_host_requires_same_evidence(self):
        self.plan['receiver_kind'] = 'EXISTING_DEDICATED_WINDOWS_HOST'
        self.assertEqual(self.inspect(), self.boundary['local_measurement_sha256'])
        self.boundary['scopes']['receiver_mounts_and_hosts']['result'] = 'PRODUCTION_SMB_MOUNT'
        self.held('UNPROVEN_RECEIVER_MOUNTS_AND_HOSTS')

    def test_primary_steam_library_can_be_same_root(self):
        old = self.plan['roots']['library']
        new = self.plan['roots']['steam']
        self.plan['roots'] = {role: value.replace(old, new) for role, value in self.plan['roots'].items()}
        for row in self.plan['files']:
            row['path'] = row['path'].replace(old, new)
        self.roots, self.files = code['check_paths'](self.plan, self.helper)
        self.fs = FakeFiles(self.files)
        self.boundary['local_measurement_sha256'] = self.measure()
        self.assertEqual(self.inspect(), self.boundary['local_measurement_sha256'])

    def test_owner_handoff_and_uncontained_spare_never_open_paths(self):
        for state in sorted(code['ABSENT']):
            with self.subTest(state=state):
                plan = {key: self.plan[key] for key in code['PLAN_HEADER']}
                plan['availability'] = state
                with self.assertRaisesRegex(Hold, state):
                    code['inspect'](plan, D, None, NOW, lambda: self.fail('opened helper'),
                                    lambda _: self.fail('opened receiver paths'), {})

    def test_unbound_status_cannot_include_receiver_paths(self):
        self.plan['availability'] = 'AVAILABLE_NOT_ISOLATED'
        self.held('UNBOUND_RECEIVER_MUST_NOT_SUPPLY_PATHS')

    def test_same_host_folder_copy_is_not_a_receiver(self):
        self.plan['receiver_kind'] = 'FOLDER_COPY'
        self.held('UNSUPPORTED_RECEIVER_KIND')

    def test_boundary_required_before_probe(self):
        with self.assertRaisesRegex(Hold, 'BOUNDARY_REVIEW_REQUIRED'):
            code['inspect'](self.plan, D, None, NOW, lambda: self.fail('opened helper'),
                            lambda _: self.fail('opened receiver paths'), {})

    def test_boundary_tied_to_both_plan_and_boot(self):
        for name, value in (('plan_sha256', F), ('context', dict.fromkeys(code['CONTEXT'], F))):
            with self.subTest(name=name):
                original = self.boundary[name]
                self.boundary[name] = value
                self.held('BOUNDARY_CONTEXT_MISMATCH')
                self.boundary[name] = original

    def test_every_scope_requires_an_exact_result_and_evidence_pin(self):
        for scope in code['SCOPES']:
            with self.subTest(scope=scope):
                original = self.boundary['scopes'][scope]
                self.boundary['scopes'][scope] = dict(original, evidence_sha256='pending')
                self.held('UNPROVEN_' + scope.upper())
                self.boundary['scopes'][scope] = dict(original, result='UNKNOWN')
                self.held('UNPROVEN_' + scope.upper())
                self.boundary['scopes'][scope] = original

    def test_actual_steam_cloud_write_route_must_be_denied(self):
        self.boundary['scopes']['production_steam_and_cloud']['result'] = 'LIVE_CLOUD_REACHABLE'
        self.held('UNPROVEN_PRODUCTION_STEAM_AND_CLOUD')

    def test_missing_scope_fails(self):
        del self.boundary['scopes']['shadow_and_redirect_routes']
        self.held('BOUNDARY_SCOPE_INCOMPLETE')

    def test_expired_and_future_receipts_fail(self):
        window = ('observed_at', 'valid_until')
        for capture, expiry in (('11:50:00', '12:00:00'), ('12:00:01', '12:05:00')):
            for name, clock in zip(window, (capture, expiry)):
                self.boundary[name] = f'2026-11-20T{clock}Z'
            self.held('BOUNDARY_REVIEW_STALE_OR_FUTURE')

    def test_wrong_version_and_engine_hash_fail(self):
        self.plan['m2ex_version'] = '1.5.3'
        self.held('M2EX_VERSION_MISMATCH')
        self.plan['m2ex_version'] = code['ENGINE_VERSION']
        self.plan['files'][0]['sha256'] = E
        self.held('M2EX_ENGINE_CONFIG_OR_STEAM_PIN_MISMATCH')

    def test_cfg_and_dependency_members_must_be_bound(self):
        self.plan['files'][2]['path'] = self.plan['files'][2]['path'].replace('dlva.cfg', 'other.cfg')
        self.held('LAUNCH_FILE_OUTSIDE_REVIEW_SCOPE')
        self.plan['files'][2]['path'] = self.plan['files'][2]['path'].replace('other.cfg', 'dlva.cfg')
        del self.plan['files'][1]
        self.held('LAUNCH_STACK_REQUIRED')

    def test_cfg_identity_drift_detected(self):
        cfg = next(path for path in self.files if path.name == 'dlva.cfg')
        self.fs.pins[cfg]['sha256'] = D
        self.held('LOCAL_LAUNCH_FILE_PIN_MISMATCH')

    def test_no_network_or_shadow_paths(self):
        for path in (r'\\Server\Share\Steam', r'V:\Steam\..\Other', r'V:\Steam:stream', r'V:\Steam\NUL'):
            with self.subTest(path=path):
                self.plan['roots']['steam'] = path
                self.held('LOCAL_ABSOLUTE_WINDOWS_PATH_REQUIRED|NONCANONICAL_PATH_COMPONENT')

    def test_nested_profile_and_overlapping_outputs_fail(self):
        original = self.plan['roots']['profile']
        self.plan['roots']['profile'] = self.plan['roots']['steam'] + r'\Profile'
        self.held('RECEIVER_ROOT_OVERLAP')
        self.plan['roots']['profile'] = original
        self.plan['roots']['logs'] = self.plan['roots']['saves'] + r'\logs'
        self.held('OUTPUT_ROUTE_OVERLAP')

    def test_save_redirect_and_cache_overlap_are_rejected(self):
        self.plan['roots']['saves'] = r'C:\Protected\Saves'
        self.held('OUTPUT_ROUTE_OUTSIDE_TEST_MOD_OR_PROFILE')
        self.plan['roots']['saves'] = self.plan['roots']['mod'] + r'\data'
        self.held('OUTPUT_ROUTE_OVERLAPS_MAP_CACHE')

    def test_root_alias_or_probe_failure_fails_closed(self):
        self.fs.aliases[self.roots['profile']] = str(self.roots['game']).lower()
        self.held('ROOT_IDENTITY_ALIAS')
        with patch.object(self.fs, 'directory', side_effect=Hold('REPARSE_POINT_OR_JUNCTION')):
            self.held('REPARSE_POINT_OR_JUNCTION')

    def test_ambient_steam_and_known_fallback_cache_hold(self):
        self.environment['SteamAppId'] = 'unbound'
        self.held('AMBIENT_STEAM_CONTEXT')
        self.environment.clear()
        for marker in ('map.rwm', 'steam_appid.txt'):
            self.fs.warm = {marker}
            self.held('WARM_CACHE_OR_STEAM_OVERRIDE')

    def test_alias_and_replaced_files_do_not_pass(self):
        cfg, engine = (next(p for p in self.files if p.name == name) for name in ('dlva.cfg', 'M2EX.exe'))
        self.fs.aliases[cfg] = str(engine).lower()
        self.held('LOCAL_LAUNCH_FILE_ALIAS')
        self.fs.aliases[cfg] = 'new-path-incarnation'
        self.held('REVIEWED_LOCAL_IDENTITIES_CHANGED')

    def test_final_readback_failure_blocks_matching_receipt(self):
        self.fs.fail_final_readback = True
        self.held('RECEIVER_CHANGED_DURING_CHECK')
        self.assertFalse(self.fs.closed)

    def test_unpinned_or_duplicate_json_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'plan.json'
            raw = b'{"schema":"a","schema":"b"}'
            path.write_bytes(raw)
            with self.assertRaisesRegex(Hold, 'DOCUMENT_PIN_MISMATCH'):
                code['read_pinned'](path, D)
            with self.assertRaisesRegex(Hold, 'DUPLICATE_JSON_KEY'):
                code['read_pinned'](path, code['digest'](raw))

    def test_default_cli_holds_and_cannot_authorize_launch(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(code['main']([]), 2)
        self.assertEqual(json.loads(out.getvalue()), {
            'status': 'HOLD', 'reason': 'OWNER_ACTION_REQUIRED',
            'execution_authorized': False, 'native': 'NOT_RUN',
        })


if __name__ == '__main__':
    unittest.main()
