"""Synthetic measured Windows API split plus independent mutation checks."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import capture_runtime_identity as identity


class StatGuardTests(unittest.TestCase):
    def states(self):
        return [SimpleNamespace(st_dev=11, st_ino=101, st_size=324,
                                st_mtime_ns=900, st_birthtime_ns=100,
                                st_ctime_ns=c) for c in (100, 200, 200, 100)]

    def accepted(self, states, platform='nt'):
        with patch.object(identity.os, 'name', platform):
            return identity._file_states_unchanged(*states)

    def test_measured_split_is_windows_only(self):
        self.assertTrue(self.accepted(self.states()))
        self.assertFalse(self.accepted(self.states(), 'posix'))
        states = self.states()
        for s in states:
            s.st_ctime_ns = 100
        self.assertTrue(self.accepted(states, 'posix'))

    def test_every_common_field_and_snapshot_rejects_independent_mutation(self):
        for field in ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns'):
            for index in range(4):
                with self.subTest(field=field, snapshot=index):
                    states = self.states()
                    setattr(states[index], field, getattr(states[index], field) + 1)
                    self.assertFalse(self.accepted(states))

    def test_each_path_and_descriptor_ctime_rejects_mutation(self):
        for index in range(4):
            with self.subTest(snapshot=index):
                states = self.states()
                states[index].st_ctime_ns += 1
                self.assertFalse(self.accepted(states))

    def test_birthtime_mutations_and_mixed_availability_reject(self):
        for index in range(4):
            with self.subTest(snapshot=index):
                states = self.states()
                states[index].st_birthtime_ns += 1
                self.assertFalse(self.accepted(states))
                states = self.states()
                del states[index].st_birthtime_ns
                self.assertFalse(self.accepted(states))
        states = self.states()
        for s in states:
            del s.st_birthtime_ns
        self.assertTrue(self.accepted(states))

    def test_posix_checks_ctime_across_all_snapshots(self):
        for index in range(4):
            with self.subTest(snapshot=index):
                states = self.states()
                for s in states:
                    s.st_ctime_ns = 100
                states[index].st_ctime_ns += 1
                self.assertFalse(self.accepted(states, 'posix'))
