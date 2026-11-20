from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from stuttgart_stage import (
    A_NAME, STAGED_NAME, STUTTGART, WORKSPACE, Probe, path_snapshot, read_verified, stage,
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def stat_with(info, **changes):
    fields = {name: getattr(info, name) for name in dir(info) if name.startswith('st_')}
    return SimpleNamespace(**(fields | changes))


class StuttgartStageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.workspace = self.root / WORKSPACE
        self.scratch = self.workspace / 'scratch'
        self.scratch.mkdir(parents=True)
        self.source = self.root / A_NAME
        self.a = struct.pack('<II4f', 2, 2, 100, 200, 110, 90)
        self.r = struct.pack('<II4f', 2, 2, 100, 110, 110, 90)
        self.source.write_bytes(self.a)
        self.probe = Probe(2, 2, 12, sha256(self.a), sha256(self.r),
                           self.a[12:16], self.r[12:16])

    def run_stage(self, *, source=None, run_id='forward', mode='stage', probe=None, workspace=None):
        return stage(workspace or self.workspace, source or self.source, run_id,
                     mode=mode, probe=probe or self.probe)

    def assert_refusal(self, reason, **kwargs):
        before = sorted(self.scratch.iterdir())
        with self.assertRaisesRegex(ValueError, reason):
            self.run_stage(**kwargs)
        self.assertEqual(sorted(self.scratch.iterdir()), before)

    def test_pinned_probe_identity(self):
        self.assertEqual(STUTTGART.size, 83815532)
        self.assertEqual(STUTTGART.header, struct.pack('<II', 6801, 3081))
        self.assertEqual(STUTTGART.offset, 59079896)
        self.assertEqual(STUTTGART.before.hex(), '008c0244')
        self.assertEqual(STUTTGART.after.hex(), 'b671f243')

    def test_forward_and_inverse_fresh_copies(self):
        forward = self.run_stage()
        output = Path(forward['output'])
        self.assertEqual(output, self.scratch / 'forward' / STAGED_NAME)
        self.assertEqual(output.read_bytes(), self.r)
        self.assertEqual(self.source.read_bytes(), self.a)
        self.assertEqual(forward['output_sha256'], sha256(self.r))
        self.assertEqual(forward['inverse_sha256'], sha256(self.a))
        self.assertFalse(forward['native_qualified'])
        inverse = self.run_stage(source=output, run_id='restore', mode='inverse')
        self.assertEqual(Path(inverse['output']).read_bytes(), self.a)
        self.assertEqual(output.read_bytes(), self.r)
        self.assertEqual(inverse['output_sha256'], sha256(self.a))

    def test_same_file_and_existing_run_refused(self):
        forward = self.run_stage()
        output = Path(forward['output'])
        self.assert_refusal('same input and output', source=output, mode='inverse')
        self.assert_refusal('already exists')
        self.assertEqual(output.read_bytes(), self.r)

    def test_wrong_size_header_word_and_hash_refused(self):
        cases = [
            (self.a[:-1], 'size'),
            (b'PK\x03\x04' + self.a[4:], 'header'),
            (self.a[:12] + b'xxxx' + self.a[16:], 'word'),
            (self.a[:-1] + b'x', 'SHA-256'),
        ]
        for body, why in cases:
            with self.subTest(why=why):
                self.source.write_bytes(body)
                self.assert_refusal(why)
                self.assertEqual(self.source.read_bytes(), body)

    def test_projected_hash_mismatch_refuses_before_write(self):
        probe = replace(self.probe, staged_sha256='0' * 64)
        self.assert_refusal('projected HGT SHA-256', probe=probe)
        self.assertEqual(self.source.read_bytes(), self.a)

    def test_inverse_refuses_unverified_candidate(self):
        output = Path(self.run_stage()['output'])
        output.write_bytes(self.r[:-1] + b'x')
        self.assert_refusal('SHA-256', source=output, run_id='restore', mode='inverse')
        self.assertEqual(self.source.read_bytes(), self.a)

    def test_wrong_root_invalid_ids_and_traversal(self):
        self.assert_refusal('named workspace', workspace=self.root)
        for run_id in ('../outside', 'a/b', 'run:stream', 'NUL', 'com1', 'name.'):
            with self.subTest(run_id=run_id):
                self.assert_refusal('invalid run id', run_id=run_id)
        self.assert_refusal('unsafe path component', source=self.scratch / '..' / A_NAME)
        self.assert_refusal('absolute local', source=Path(A_NAME))

    def test_archive_source_filename_and_ancestor_refused(self):
        archive = self.root / 'case.zip'
        archive.write_bytes(self.a)
        self.assert_refusal('filename', source=archive)
        for dirname in ('case.7z', 'ARCHIVES'):
            with self.subTest(dirname=dirname):
                wrapped = self.root / dirname / A_NAME
                wrapped.parent.mkdir()
                wrapped.write_bytes(self.a)
                self.assert_refusal('archive path', source=wrapped)

    def test_game_subtree_workspace_refused(self):
        game_workspace = self.root / 'mods' / 'example' / WORKSPACE
        (game_workspace / 'scratch').mkdir(parents=True)
        self.assert_refusal('game, save or cache', workspace=game_workspace)
        self.assertEqual(list((game_workspace / 'scratch').iterdir()), [])

    def create_link_fixture(self, create, winerror):
        try:
            create()
        except OSError as exc:
            if os.name == 'nt' and getattr(exc, 'winerror', None) == winerror:
                self.skipTest(f'Windows denied physical link fixture (WinError {winerror})')
            raise

    def test_hard_link_refused(self):
        other = self.root / 'other' / A_NAME
        other.parent.mkdir()
        self.create_link_fixture(lambda: os.link(self.source, other), 5)
        self.assert_refusal('single-link file', source=other)

    def test_symbolic_source_refused(self):
        alias = self.root / 'alias' / A_NAME
        alias.parent.mkdir()
        self.create_link_fixture(lambda: alias.symlink_to(self.source), 1314)
        self.assert_refusal('links and reparse points', source=alias)

    def test_symbolic_scratch_refused(self):
        self.scratch.rmdir()
        self.create_link_fixture(lambda: self.scratch.symlink_to(self.root, target_is_directory=True),
                                 1314)
        with self.assertRaisesRegex(ValueError, 'links and reparse points'):
            self.run_stage()

    def test_simulated_hard_link_refuses_input_through_path_guard(self):
        lstat = Path.lstat

        def hard_link(path, *args, **kwargs):
            info = lstat(path, *args, **kwargs)
            return stat_with(info, st_nlink=2) if path == self.source else info

        with patch.object(Path, 'lstat', hard_link):
            self.assert_refusal('single-link file')

    def test_simulated_reparse_refuses_source_and_scratch_through_path_guard(self):
        lstat = Path.lstat

        for target in (self.source, self.scratch):
            with self.subTest(target=target.name):
                def reparse(path, *args, **kwargs):
                    info = lstat(path, *args, **kwargs)
                    if path == target:
                        flags = getattr(info, 'st_file_attributes', 0)
                        return stat_with(info, st_file_attributes=flags | stat.FILE_ATTRIBUTE_REPARSE_POINT)
                    return info

                with patch.object(Path, 'lstat', reparse):
                    self.assert_refusal('links and reparse points')

    def test_windows_ctime_split_passes_forward_and_inverse(self):
        birth_ns = 1794876964675261300
        handle_ctime_ns = 1794876964729856900
        fstat = os.fstat

        def stat_path(path, *, directory):
            return stat_with(path_snapshot(path, directory=directory),
                             st_birthtime_ns=birth_ns, st_ctime_ns=birth_ns)

        def stat_handle(fd):
            return stat_with(fstat(fd), st_birthtime_ns=birth_ns, st_ctime_ns=handle_ctime_ns)

        with patch('stuttgart_stage.path_snapshot', side_effect=stat_path), \
             patch('stuttgart_stage.os.fstat', side_effect=stat_handle):
            forward = Path(self.run_stage()['output'])
            restored = self.run_stage(source=forward, run_id='reverse', mode='inverse')
        self.assertEqual(Path(restored['output']).read_bytes(), self.a)
        self.assertEqual(forward.read_bytes(), self.r)
        self.assertEqual(self.source.read_bytes(), self.a)

    def test_cross_view_refuses_stable_field_mismatches(self):
        fstat = os.fstat

        for field in ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_nlink', 'st_birthtime_ns'):
            with self.subTest(field=field):
                def stat_handle(fd):
                    info = fstat(fd)
                    return stat_with(info, **{field: (getattr(info, field, None) or 0) + 1})

                with patch('stuttgart_stage.os.fstat', side_effect=stat_handle):
                    self.assert_refusal('input identity changed')

    def test_same_handle_ctime_change_during_read_is_refused(self):
        info = self.source.lstat()
        changed = stat_with(info, st_ctime_ns=info.st_ctime_ns + 1)
        with patch('stuttgart_stage.os.fstat', side_effect=[info, changed]):
            self.assert_refusal('file changed while reading')

    def test_same_path_ctime_change_during_read_is_refused(self):
        info = self.source.lstat()
        changed = stat_with(info, st_ctime_ns=info.st_ctime_ns + 1)
        with patch('stuttgart_stage.path_snapshot', side_effect=[info, changed]), \
             patch('stuttgart_stage.os.fstat', return_value=info):
            with self.assertRaisesRegex(ValueError, 'file identity changed'):
                read_verified(self.source, self.probe, self.probe.before, self.probe.a_sha256)

    def test_failed_readback_removes_only_new_output(self):
        def refuse_readback(path, *args):
            if path.name == STAGED_NAME:
                raise ValueError('simulated readback failure')
            return read_verified(path, *args)

        with patch('stuttgart_stage.read_verified', side_effect=refuse_readback):
            with self.assertRaisesRegex(ValueError, 'simulated readback failure'):
                self.run_stage()
        self.assertEqual(list((self.scratch / 'forward').iterdir()), [])
        self.assertEqual(self.source.read_bytes(), self.a)

    def test_cli_fixed_production_contract_holds_small_file(self):
        result = subprocess.run(
            [sys.executable, '-I', '-S', '-B', str(Path(__file__).with_name('stuttgart_stage.py')),
             'stage', '--workspace', str(self.workspace), '--input', str(self.source),
             '--run-id', 'cli'], check=False, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(json.loads(result.stdout),
                         {'status': 'HOLD', 'reason': 'unexpected HGT size'})
        self.assertEqual(list(self.scratch.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
