"""Exercise single-file behavior using tiny TGA fixtures and the exact ledgers."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import apply_ground as tool
import replay


class TransactionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ground = self.root / replay.GROUND
        self.neighbor = self.root / "keep.txt"
        self.neighbor.write_bytes(b"distinct sibling")
        header = replay.raster_header(4, 3, 3)
        first = (21, bytes.fromhex("808000"), bytes.fromhex("008000"))
        second = (27, bytes.fromhex("40a060"), bytes.fromhex("008000"))
        protected = (36, bytes.fromhex("008000"))
        ground = bytearray(header + b"xyz" * 12)
        for offset, word in ((first[0], first[1]), (second[0], second[1]), protected):
            ground[offset:offset+3] = word
        self.before = bytes(ground)
        words = (first, second)
        self.after = replay.overlay(self.before, words)[:]
        self.plan = tool.Plan(header, len(ground), replay.digest(self.before), replay.digest(self.after),
                              words, (protected,))
        self.ground.write_bytes(self.before)

    def run_action(self, action):
        return tool.execute(self.ground, action, self.plan)

    def unchanged_neighbors(self):
        self.assertEqual({p.name for p in self.root.iterdir()}, {self.ground.name, self.neighbor.name})
        self.assertEqual(self.neighbor.read_bytes(), b"distinct sibling")

    def test_verify_apply_and_inverse_keep_single_inode_and_exact_bytes(self):
        start = tool.stamp(self.ground.stat())
        verify = self.run_action("verify")
        self.assertEqual((verify["after_state"], verify["written_words"]), ("baseline", 0))
        self.assertEqual(tool.stamp(self.ground.stat()), start)
        apply = self.run_action("apply")
        self.assertEqual((apply["after_sha256"], apply["written_words"], apply["protected_words"]),
                         (self.plan.applied, 2, 1))
        self.assertEqual(self.ground.read_bytes(), self.after)
        self.assertEqual(self.run_action("verify")["before_state"], "applied")
        inverse = self.run_action("inverse")
        self.assertEqual((inverse["after_sha256"], inverse["written_words"]), (self.plan.baseline, 2))
        self.assertEqual(self.ground.read_bytes(), self.before)
        self.assertEqual(tool.stamp(self.ground.stat())[:5], start[:5])
        self.unchanged_neighbors()

    def test_wrong_direction_refused_without_writes(self):
        for image, action, reason in [(self.before, "inverse", "requires applied"),
                                      (self.after, "apply", "requires baseline"),
                                      (self.after, "recover", "requires partial")]:
            with self.subTest(action=action):
                self.ground.write_bytes(image)
                before = tool.stamp(self.ground.stat())
                with self.assertRaisesRegex(ValueError, reason):
                    self.run_action(action)
                self.assertEqual(tool.stamp(self.ground.stat()), before)
                self.assertEqual(self.ground.read_bytes(), image)

    def test_unrelated_and_protected_drift_is_refused(self):
        for offset, reason in [(18, "outside the accepted receiver pair"), (36, "Protected Brescia")]:
            with self.subTest(offset=offset):
                drift = self.before[:offset] + b"?" + self.before[offset+1:]
                self.ground.write_bytes(drift)
                stamp = tool.stamp(self.ground.stat())
                with self.assertRaisesRegex(ValueError, reason):
                    self.run_action("apply")
                self.assertEqual(tool.stamp(self.ground.stat()), stamp)
                self.assertEqual(self.ground.read_bytes(), drift)

    def test_wrong_projection_refused_before_writing(self):
        from dataclasses import replace
        with self.assertRaisesRegex(ValueError, "projection differ"):
            tool.execute(self.ground, "apply", replace(self.plan, applied="0" * 64))
        self.assertEqual(self.ground.read_bytes(), self.before)

    def test_torn_word_and_completed_word_can_recover_without_other_writes(self):
        partial = self.after[:28] + self.before[28:]
        self.assertNotIn(partial, (self.before, self.after))
        self.ground.write_bytes(partial)
        with self.assertRaisesRegex(ValueError, "outside the accepted receiver pair"):
            self.run_action("inverse")
        result = self.run_action("recover")
        self.assertEqual((result["before_state"], result["written_words"]), ("partial", 2))
        self.assertEqual(self.ground.read_bytes(), self.before)
        self.unchanged_neighbors()

    def test_recovery_refuses_unknown_partial_and_unrelated_drift(self):
        partial = self.after[:28] + self.before[28:]
        for offset, message in [(18, "outside the Comminges words"), (28, "Unrecognized partial word")]:
            with self.subTest(offset=offset):
                changed = partial[:offset] + b"?" + partial[offset+1:]
                self.ground.write_bytes(changed)
                with self.assertRaisesRegex(ValueError, message):
                    self.run_action("recover")
                self.assertEqual(self.ground.read_bytes(), changed)

    def test_io_failure_and_cancellation_restore_exact_input(self):
        write = tool.write_word
        for error in (OSError("injected short write"), KeyboardInterrupt()):
            with self.subTest(error=type(error).__name__):
                calls = []
                def fail_after_prefix(stream, offset, target):
                    calls.append(offset)
                    if len(calls) == 2:
                        stream.write(target[:1])
                        raise error
                    write(stream, offset, target)
                with patch.object(tool, "write_word", side_effect=fail_after_prefix):
                    with self.assertRaisesRegex(ValueError, "Exact pre-operation bytes restored"):
                        self.run_action("apply")
                self.assertEqual(self.ground.read_bytes(), self.before)
                self.unchanged_neighbors()

    def test_failed_before_an_attempt_does_not_restore_a_foreign_word(self):
        seek = tool.seek_word
        calls = []
        def disturb(stream, offset, expected):
            calls.append(offset)
            if len(calls) == 2:
                stream.seek(offset)
                stream.write(self.plan.words[1][2])
            seek(stream, offset, expected)
        with patch.object(tool, "seek_word", side_effect=disturb), patch.object(
                tool, "write_word", wraps=tool.write_word) as recorder:
            with self.assertRaisesRegex(ValueError, "outside the attempted writes changed"):
                self.run_action("apply")
            self.assertEqual(recorder.call_count, 1)

    def test_alias_paths_refused(self):
        other = self.root / "hard-linked.tga"
        try:
            os.link(self.ground, other)
        except OSError as error:
            self.skipTest(f"Hardlink fixture unavailable: {error}")
        with self.assertRaisesRegex(ValueError, "singly linked"):
            self.run_action("apply")
        self.assertEqual(other.read_bytes(), self.before)

    def test_lock_collision_refused(self):
        with self.ground.open("r+b", buffering=0) as handle:
            tool.lock_writer(handle.fileno(), self.plan.size)
            with self.assertRaises(OSError):
                self.run_action("apply")
        self.assertEqual(self.ground.read_bytes(), self.before)

    def test_tga_layout_and_length_refused(self):
        for image, reason in [(self.before[:-1], "length"), (b"1" + self.before[1:], "layout")]:
            with self.subTest(reason=reason):
                self.ground.write_bytes(image)
                with self.assertRaisesRegex(ValueError, reason):
                    self.run_action("apply")
                self.assertEqual(self.ground.read_bytes(), image)


class PublishedLedgerTests(unittest.TestCase):
    def test_exact_pins_retain_all_brescia_words(self):
        plan = tool.load_plan()
        ledger = json.loads((tool.ROOT / "COMMINGES-LEDGER.json").read_bytes())
        self.assertEqual(plan.size, 62861661)
        self.assertEqual(plan.words, tuple(replay.operations(ledger["forward_rows"])))
        self.assertEqual((plan.baseline, plan.applied, len(plan.protected)),
                         (replay.GROUND_A, tool.GROUND_B, 61))
        self.assertTrue({n for n, _, _ in plan.words}.isdisjoint(n for n, _ in plan.protected))

    def test_modified_pinned_ledger_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "COMMINGES-LEDGER.json"
            shutil.copyfile(tool.ROOT / path.name, path)
            path.write_bytes(path.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "Pinned input differs"):
                tool.load_plan(path.parent)


if __name__ == "__main__":
    unittest.main()
