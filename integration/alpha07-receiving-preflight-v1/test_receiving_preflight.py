"""Small synthetic Git receivers; no actual project source or native tools run."""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location('alpha07_preflight', Path(__file__).with_name('receiving_preflight.py'))
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class Receiver(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='alpha07-synthetic-')
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.root = self.home / 'source'
        self.scratch = self.home / 'scratch'
        self.root.mkdir()
        self.scratch.mkdir()
        self.env = os.environ.copy()
        self.env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME='Synthetic', GIT_AUTHOR_EMAIL='fixture@example.invalid',
                        GIT_COMMITTER_NAME='Synthetic', GIT_COMMITTER_EMAIL='fixture@example.invalid',
                        GIT_AUTHOR_DATE='2000-01-01T00:00:00+00:00',
                        GIT_COMMITTER_DATE='2000-01-01T00:00:00+00:00')
        self.cmd('init', '--quiet')
        self.cmd('config', 'core.hooksPath', str(self.home / 'no-hooks'))
        self.cmd('remote', 'add', 'origin', 'https://github.com/KingSav3ge/Deus-Lo-Vult.git')
        self.write('history.txt', b'one\n')
        first = self.commit()
        pointer = (b'version https://git-lfs.github.com/spec/v1\noid sha256:' +
                   hashlib.sha256(b'not an actual provider').hexdigest().encode() + b'\nsize 22\n')
        self.write('history.txt', b'two\n')
        self.write('historic-pointer.txt', pointer)
        second = self.commit()
        self.write('history.txt', b'three\n')
        profile = 'authoring/current-source36'
        self.native = {'data/native.txt': b'synthetic native\n', 'data/map.tga': b'synthetic raster'}
        files = {}
        for logical, raw in self.native.items():
            name = profile + '/' + logical
            self.write(name, raw)
            files[logical] = dict(repository_path=name, **api.pin(raw))
        route_name = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
        routes = {'targets': [{'runtime_target_path': 'data/native.txt',
                               'canonical_authoring_path': profile + '/data/native.txt',
                               'after': api.pin(self.native['data/native.txt'])}]}
        route_raw = self.json_raw(routes)
        self.write(route_name, route_raw)
        files[route_name] = dict(repository_path=route_name, **api.pin(route_raw))
        metadata = {'active_authoring_data': {n: api.pin(b) for n, b in self.native.items()}}
        controls = {}
        for name in ('CURRENT-SOURCE-BASELINE.json', 'CURRENT-BUILD.json',
                     'repository-manifest.json', 'manifest-standalone.json'):
            raw = self.json_raw(metadata)
            self.write(name, raw)
            controls[name] = api.pin(raw)
        manifest = 'reports/source36-sync/AUTHORING-INPUTS.json'
        package = 'PACKAGE-CONTENTS.json'
        raw = self.json_raw({'files': files})
        self.write(manifest, raw)
        controls[manifest] = api.pin(raw)
        raw = self.json_raw({'files': {n: {k: r[k] for k in ('bytes', 'sha256')} for n, r in files.items()}})
        self.write(package, raw)
        controls[package] = api.pin(raw)
        third = self.commit()
        histories = {}
        for commit, names in [(first, ['history.txt']), (second, ['history.txt', 'historic-pointer.txt']),
                              (third, ['history.txt'])]:
            rows = {}
            for name in names:
                raw = self.cmd('show', commit + ':' + name)
                match = api.POINTER.fullmatch(raw)
                rows[name] = {'git_blob': self.cmd('rev-parse', commit + ':' + name).decode().strip(),
                              'git_bytes': api.pin(raw),
                              'representation': 'lfs-pointer' if match else 'ordinary-blob',
                              'resolved_body': {'bytes': int(match[2]), 'sha256': match[1].decode()} if match else api.pin(raw)}
            histories[commit] = {'tree': self.cmd('rev-parse', commit + '^{tree}').decode().strip(), 'files': rows}
        pins = {n: {k: r[k] for k in ('bytes', 'sha256')} for n, r in files.items()}
        self.contract = {'schema': api.SCHEMA, 'base': third,
                         'origin': 'https://github.com/KingSav3ge/Deus-Lo-Vult.git',
                         'published_ref': 'refs/heads/codex/synthetic-no-remote-contact',
                         'tree': self.cmd('rev-parse', 'HEAD^{tree}').decode().strip(),
                         'profile': profile, 'controls': controls, 'manifest': manifest, 'package': package,
                         'source_files': len(files), 'source_bytes': sum(r['bytes'] for r in files.values()),
                         'logical_binding': hashlib.sha256(json.dumps(pins, sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
                         'native_files': 2, 'provider_routes': 1, 'historical': histories,
                         'native_binding': hashlib.sha256(json.dumps(metadata['active_authoring_data'], sort_keys=True, separators=(',', ':')).encode()).hexdigest(),
                         'provider_map_pin': api.pin(route_raw),
                         'scratch_policy': {'logical_view_copies': 12, 'minimum_allocation_unit': 65536,
                                            'reserve_bytes': 268435456, 'reserve_inodes': 4096}}
        self.capacity = {'bytes': 10**12, 'inodes': 10**8, 'unit': 4096,
                         'device': self.scratch.stat().st_dev}

    @staticmethod
    def json_raw(value):
        return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

    def write(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def cmd(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], env=self.env, stderr=subprocess.DEVNULL)

    def commit(self):
        self.cmd('add', '--all')
        self.cmd('commit', '--quiet', '-m', 'synthetic fixture')
        return self.cmd('rev-parse', 'HEAD').decode().strip()

    def repin_head(self):
        self.contract['base'] = self.commit()
        self.contract['tree'] = self.cmd('rev-parse', 'HEAD^{tree}').decode().strip()

    def inspect(self):
        with mock.patch.object(api, 'observe', return_value=self.capacity):
            return api.inspect(self.root, self.scratch, self.contract)

    def refuse(self, code):
        with self.assertRaisesRegex(api.Refused, code):
            self.inspect()

    def test_positive_exact_receiver(self):
        result = self.inspect()
        self.assertEqual(result['status'], 'PASS_BASE_SOURCE_PREFLIGHT_ONLY')
        self.assertEqual(result['historical_blob_rows'], 4)
        self.assertEqual(result['combined_admission'], 'HELD_FIVE_RECEIPTS_COMBINED_REVIEW_AND_ROOT_APPROVAL')
        self.assertFalse(result['publication_authorized'])

    def test_no_source_or_scratch_mutation(self):
        before = {str(p.relative_to(self.home)): p.read_bytes() for p in self.home.rglob('*') if p.is_file()}
        self.inspect()
        after = {str(p.relative_to(self.home)): p.read_bytes() for p in self.home.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_wrong_head(self):
        self.contract['base'] = '0' * 40
        self.refuse('WRONG_BASE_OR_TREE')

    def test_wrong_tree(self):
        self.contract['tree'] = '0' * 40
        self.refuse('WRONG_BASE_OR_TREE')

    def candidate(self):
        value = copy.deepcopy(self.contract)
        value.update(parent_base=self.contract['base'], parent_tree=self.contract['tree'])
        return value

    def test_candidate_separate_context_preserves_fixed_anchor(self):
        value = self.candidate()
        self.write('review-note.txt', b'synthetic evidence only\n')
        value['base'] = self.commit()
        value['tree'] = self.cmd('rev-parse', 'HEAD^{tree}').decode().strip()
        api.candidate_context(self.contract, value)
        self.contract = value
        self.assertTrue(self.inspect()['status'].startswith('PASS_'))

    def test_candidate_wrong_parent_refused(self):
        value = self.candidate()
        value['parent_base'] = '0' * 40
        with self.assertRaisesRegex(api.Refused, 'CANDIDATE_PARENT_ANCHOR'):
            api.candidate_context(self.contract, value)

    def test_candidate_policy_cannot_lower_space_floor(self):
        value = self.candidate()
        value['scratch_policy']['reserve_bytes'] = 0
        with self.assertRaisesRegex(api.Refused, 'CANDIDATE_IMMUTABLE_CONTEXT_DIFFERS'):
            api.candidate_context(self.contract, value)

    def test_candidate_cannot_change_native_binding(self):
        value = self.candidate()
        value['native_binding'] = '0' * 64
        with self.assertRaisesRegex(api.Refused, 'CANDIDATE_IMMUTABLE_CONTEXT_DIFFERS'):
            api.candidate_context(self.contract, value)

    def test_candidate_cannot_drop_historical_reference(self):
        value = self.candidate()
        value['historical'].pop(next(iter(value['historical'])))
        with self.assertRaisesRegex(api.Refused, 'CANDIDATE_IMMUTABLE_CONTEXT_DIFFERS'):
            api.candidate_context(self.contract, value)

    def test_candidate_cannot_drop_control_member(self):
        value = self.candidate()
        value['controls'].pop('CURRENT-BUILD.json')
        with self.assertRaisesRegex(api.Refused, 'CANDIDATE_CONTROL_MEMBERSHIP'):
            api.candidate_context(self.contract, value)

    def test_wrong_origin(self):
        self.cmd('remote', 'set-url', 'origin', 'https://example.invalid/wrong.git')
        self.refuse('WRONG_CANONICAL_ORIGIN')

    def test_missing_origin(self):
        self.cmd('remote', 'remove', 'origin')
        self.refuse('LOCAL_GIT_OBJECT_OR_CONTEXT_UNAVAILABLE')

    def test_dirty_tracked_source(self):
        self.write('history.txt', b'changed')
        self.refuse('DIRTY_SOURCE')

    def test_untracked_source(self):
        self.write('not-selected.txt', b'unknown')
        self.refuse('DIRTY_SOURCE')

    def test_staged_change(self):
        self.write('history.txt', b'changed')
        self.cmd('add', 'history.txt')
        self.refuse('DIRTY_SOURCE')

    def test_assume_unchanged_flag(self):
        self.cmd('update-index', '--assume-unchanged', 'history.txt')
        self.refuse('ASSUME_UNCHANGED_INDEX_FLAG')

    def test_required_skip_worktree_flag(self):
        self.cmd('update-index', '--skip-worktree', 'authoring/current-source36/data/native.txt')
        self.refuse('REQUIRED_INPUT_NOT_NORMAL_INDEX_ENTRY')

    def test_unselected_sparse_history_allowed(self):
        self.cmd('update-index', '--skip-worktree', 'history.txt')
        self.assertTrue(self.inspect()['status'].startswith('PASS_'))

    def test_promisor_refused_without_fetch(self):
        self.cmd('config', 'remote.origin.promisor', 'true')
        self.refuse('PROMISOR_CONTEXT_NOT_SUPPORTED_OFFLINE')

    def test_historical_missing_commit(self):
        row = self.contract['historical'].pop(next(iter(self.contract['historical'])))
        self.contract['historical']['0' * 40] = row
        self.refuse('LOCAL_GIT_OBJECT_OR_CONTEXT_UNAVAILABLE')

    def test_historical_wrong_tree(self):
        next(iter(self.contract['historical'].values()))['tree'] = '0' * 40
        self.refuse('HISTORICAL_TREE_DIFFERS')

    def test_actual_missing_historical_blob(self):
        row = self.historical_row()
        oid = row['git_blob']
        (self.root / '.git/objects' / oid[:2] / oid[2:]).unlink()
        self.refuse('LOCAL_GIT_OBJECT_OR_CONTEXT_UNAVAILABLE')

    def historical_row(self):
        return next(iter(next(iter(self.contract['historical'].values()))['files'].values()))

    def test_historical_wrong_blob(self):
        self.historical_row()['git_blob'] = '0' * 40
        self.refuse('HISTORICAL_BLOB_ID_DIFFERS')

    def test_historical_wrong_body(self):
        self.historical_row()['git_bytes']['bytes'] += 1
        self.refuse('HISTORICAL_BLOB_BODY_DIFFERS')

    def test_historical_wrong_representation(self):
        self.historical_row()['representation'] = 'unknown'
        self.refuse('HISTORICAL_REPRESENTATION_DIFFERS')

    def test_historical_wrong_lfs_oid(self):
        row = next(row for h in self.contract['historical'].values() for row in h['files'].values()
                   if row['representation'] == 'lfs-pointer')
        row['resolved_body']['sha256'] = '0' * 64
        self.refuse('HISTORICAL_LFS_DECLARATION_DIFFERS')

    def test_historical_bad_relative_path(self):
        h = next(iter(self.contract['historical'].values()))
        h['files']['../escape'] = h['files'].pop('history.txt')
        self.refuse('UNSAFE_HISTORICAL_PATH')

    def test_control_pin_changed(self):
        self.contract['controls']['CURRENT-BUILD.json']['bytes'] += 1
        self.refuse('CONTROL_PIN_DIFFERS')

    def test_source_body_drift(self):
        self.write('authoring/current-source36/data/native.txt', b'wrong\n')
        self.repin_head()
        self.refuse('SOURCE_PIN_DIFFERS')

    def test_unresolved_lfs_pointer(self):
        self.write('authoring/current-source36/data/map.tga',
                   b'version https://git-lfs.github.com/spec/v1\noid sha256:' + b'0' * 64 + b'\nsize 16\n')
        self.repin_head()
        self.refuse('UNRESOLVED_SOURCE_LFS_POINTER')

    def test_extra_native_path(self):
        self.write('authoring/current-source36/data/unknown.txt', b'extra')
        self.repin_head()
        self.refuse('EXTRA_OR_MISSING_PROFILE_PATH')

    def test_source_symlink(self):
        path = self.root / 'authoring/current-source36/data/native.txt'
        path.unlink()
        path.symlink_to(self.root / 'history.txt')
        self.repin_head()
        self.refuse('PATH_ALIAS_OR_REPARSE')

    def test_scratch_overlap(self):
        self.scratch = self.root
        self.refuse('SOURCE_SCRATCH_OVERLAP')

    def test_scratch_ancestor(self):
        self.scratch = self.home
        self.refuse('SOURCE_SCRATCH_OVERLAP')

    def test_scratch_alias(self):
        alias = self.home / 'scratch-alias'
        alias.symlink_to(self.scratch, target_is_directory=True)
        self.scratch = alias
        self.refuse('PATH_ALIAS_OR_REPARSE')

    def test_capacity_refusal_has_no_green_admission(self):
        self.capacity['bytes'] = 0
        result = self.inspect()
        self.assertEqual(result['status'], 'REFUSED_SCRATCH_CAPACITY')
        self.assertTrue(result['combined_admission'].startswith('HELD_'))

    def test_inode_refusal(self):
        self.capacity['inodes'] = 0
        self.assertEqual(self.inspect()['status'], 'REFUSED_SCRATCH_CAPACITY')

    def test_readonly_scratch_observation_refuses(self):
        flags = getattr(os, 'ST_RDONLY', 1)
        row = type('ReadonlyVolume', (), {'f_flag': flags})()
        with mock.patch.object(api.os, 'statvfs', return_value=row):
            with self.assertRaisesRegex(api.Refused, 'SCRATCH_READONLY_OR_NOT_ACCESSIBLE'):
                api.observe(self.scratch)

    def test_inaccessible_scratch_observation_refuses(self):
        row = type('WritableVolume', (), {'f_flag': 0})()
        with mock.patch.object(api.os, 'statvfs', return_value=row), mock.patch.object(api.os, 'access', return_value=False):
            with self.assertRaisesRegex(api.Refused, 'SCRATCH_READONLY_OR_NOT_ACCESSIBLE'):
                api.observe(self.scratch)

    def test_source_observation_does_not_need_write_permission(self):
        row = type('ReadonlyVolume', (), {'f_flag': getattr(os, 'ST_RDONLY', 1),
                                         'f_bavail': 2, 'f_frsize': 4096, 'f_favail': 7})()
        with mock.patch.object(api.os, 'statvfs', return_value=row), mock.patch.object(api.os, 'access', return_value=False):
            self.assertTrue(api.observe(self.root, writable=False)['read_only_flag'])

    def test_same_device_is_reported_not_double_counted(self):
        self.assertTrue(self.inspect()['source_and_scratch_same_device'])

    def test_budget_allocation_and_reserve(self):
        result = api.budget({'a/b': {'bytes': 1}}, self.contract['scratch_policy'], 4096)
        self.assertEqual(result['bytes'], 12 * 3 * 65536 + 268435456)
        self.assertEqual(result['inodes'], 12 * 3 + 4096)

    def test_windows_drive_relative_refused(self):
        for name in ('C:relative', 'C:/absolute', '../escape', '/absolute', 'a//b', 'a/./b', 'a\\b'):
            with self.subTest(name=name), self.assertRaises(api.Refused):
                api.source_path(self.root, name)

    def test_duplicate_json_refused(self):
        with self.assertRaisesRegex(api.Refused, 'DUPLICATE_JSON_KEY'):
            api.unique(b'{"a":1,"a":2}')

    def test_outer_git_environment_does_not_select_wrong_repository(self):
        with mock.patch.dict(os.environ, {'GIT_DIR': str(self.home / 'absent'),
                                         'GIT_WORK_TREE': str(self.home / 'absent')}):
            self.assertTrue(self.inspect()['status'].startswith('PASS_'))

    def test_reviewed_contract_file_hash_is_enforced_before_source(self):
        tool = self.home / 'tool'
        tool.mkdir()
        script = Path(__file__).with_name('receiving_preflight.py')
        shutil.copyfile(script, tool / script.name)
        (tool / 'BASE-CONTRACT.json').write_bytes(b'{}\n')
        result = subprocess.run([sys.executable, '-I', '-S', '-B', str(tool / script.name), '--root', str(self.root),
                                 '--temp-root', str(self.scratch)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['reason'], 'REVIEWED_CONTRACT_PIN_DIFFERS')

    def test_nonisolated_cli_refuses_before_adjacent_module_import(self):
        tool = self.home / 'tool'
        tool.mkdir()
        script = Path(__file__).with_name('receiving_preflight.py')
        shutil.copyfile(script, tool / script.name)
        (tool / 'json.py').write_text('raise RuntimeError("UNSEALED_MODULE_MUST_NOT_LOAD")\n')
        result = subprocess.run([sys.executable, '-B', str(tool / script.name), '--root', str(self.root),
                                 '--temp-root', str(self.scratch)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['reason'], 'REQUIRE_PYTHON_I_S_B')
        self.assertNotIn('UNSEALED_MODULE_MUST_NOT_LOAD', result.stderr)

    def test_isolated_cli_does_not_import_adjacent_shadow_module(self):
        tool = self.home / 'tool'
        tool.mkdir()
        script = Path(__file__).with_name('receiving_preflight.py')
        shutil.copyfile(script, tool / script.name)
        (tool / 'BASE-CONTRACT.json').write_bytes(b'{}\n')
        (tool / 'json.py').write_text('raise RuntimeError("UNSEALED_MODULE_MUST_NOT_LOAD")\n')
        result = subprocess.run([sys.executable, '-I', '-S', '-B', str(tool / script.name), '--root', str(self.root),
                                 '--temp-root', str(self.scratch)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout)['reason'], 'REVIEWED_CONTRACT_PIN_DIFFERS')
        self.assertNotIn('UNSEALED_MODULE_MUST_NOT_LOAD', result.stderr)


if __name__ == '__main__':
    unittest.main()
