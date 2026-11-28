import codecs
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import end_turn


def encoded(text):
    return codecs.BOM_UTF16_LE + text.encode("utf-16-le")


class EndTurnTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        self.work = Path(temporary).resolve()
        self.root = self.work / "provider"
        self.generic, self.english = (self.root / path for path in end_turn.PROVIDERS)
        text = "# first line \U0001f31e\r\n{SMT_END_TURN}{}\r\n{{OTHER}}Pass Time: Six Months\n"
        # The supplementary character exercises UTF-16 word offsets.
        self.before = encoded(text.replace("{}", end_turn.OLD))
        self.after = encoded(text.replace("{}", end_turn.NEW))
        for file in (self.generic, self.english):
            file.parent.mkdir(parents=True)
            file.write_bytes(self.before)
        self.enterContext(patch.multiple(
            end_turn, BEFORE=end_turn.pin(self.before), AFTER=end_turn.pin(self.after),
        ))

    def test_two_exact_mirrors_and_scratch_inverse(self):
        candidate = self.work / "candidate"
        restored = self.work / "restored"
        report = end_turn.run(self.root, candidate)
        self.assertEqual(report["routes"], [
            {"provider": "data/text/strat.txt", "mod_target": "data/text/strat.txt"},
            {"provider": "runtime-overlay/files/data/text/english/strat.txt",
             "mod_target": "data/text/english/strat.txt"},
        ])
        self.assertTrue(report["wrote_scratch_pair"])
        self.assertTrue(end_turn.run(candidate, restored, inverse=True)["round_trip_exact"])
        targets = [path.as_posix() for path in end_turn.PROVIDERS.values()]
        self.assertCountEqual([path.relative_to(candidate).as_posix()
                               for path in candidate.rglob("*") if path.is_file()], targets)
        for path in targets:
            self.assertEqual((candidate / path).read_bytes(), self.after)
            self.assertEqual((restored / path).read_bytes(), self.before)
        self.assertEqual(self.generic.read_bytes(), self.before)
        self.assertEqual(self.english.read_bytes(), self.before)

    def test_default_is_read_only(self):
        self.assertFalse(end_turn.run(self.root)["wrote_scratch_pair"])
        self.assertEqual(list(self.work.iterdir()), [self.root])

    def test_mixed_stale_and_already_applied_refuse_before_writing(self):
        for other in (self.after, self.before[:-2] + b"x\x00"):
            with self.subTest(other=end_turn.pin(other)):
                self.english.write_bytes(other)
                output = self.work / "absent"
                with self.assertRaisesRegex(ValueError, "english/strat.txt: Input"):
                    end_turn.run(self.root, output)
                self.assertFalse(output.exists())

    def test_missing_english_does_not_fall_back_to_generic(self):
        self.english.unlink()
        with self.assertRaises(FileNotFoundError):
            end_turn.run(self.root, self.work / "absent")
        self.assertFalse((self.work / "absent").exists())

    def test_mixed_inverse_refused(self):
        candidate = self.work / "candidate"
        end_turn.run(self.root, candidate)
        (candidate / "data/text/english/strat.txt").write_bytes(self.before)
        with self.assertRaisesRegex(ValueError, "pin for this direction"):
            end_turn.run(candidate, self.work / "absent", inverse=True)
        self.assertFalse((self.work / "absent").exists())

    def test_missing_duplicate_case_and_stale_markers(self):
        cases = (
            ("{OTHER}Pass Time: Six Months\n", "exactly one"),
            ("{SMT_END_TURN}Pass Time: Six Months\n{smt_end_turn}duplicate\n", "exactly one"),
            ("{smt_end_turn}Pass Time: Six Months\n", "spelling"),
            (" {SMT_END_TURN}Pass Time: Six Months\n", "placement"),
            ("{SMT_END_TURN}Pass Time: Five Months\n", "value differs"),
        )
        for text, reason in cases:
            with self.subTest(text=text):
                body = encoded(text)
                with patch.object(end_turn, "BEFORE", end_turn.pin(body)):
                    with self.assertRaisesRegex(ValueError, reason):
                        end_turn.transform(body)

    def test_rejects_bom_and_wrong_result(self):
        without_bom = self.before[len(codecs.BOM_UTF16_LE):]
        with patch.object(end_turn, "BEFORE", end_turn.pin(without_bom)):
            with self.assertRaisesRegex(ValueError, "BOM"):
                end_turn.transform(without_bom)
        with patch.object(end_turn, "AFTER", end_turn.pin(b"incorrect")):
            with self.assertRaisesRegex(ValueError, "projected mirror"):
                end_turn.transform(self.before)

    def test_rejects_symlink_provider(self):
        self.english.unlink()
        try:
            self.english.symlink_to(self.generic)
        except OSError as error:
            if getattr(error, "winerror", None) != 1314:
                raise
            self.skipTest("Windows refused symlink creation (WinError 1314)")
        with self.assertRaisesRegex(ValueError, "unaliased regular provider"):
            end_turn.run(self.root)

    def test_rejects_hardlink_provider(self):
        self.english.unlink()
        os.link(self.generic, self.english)
        with self.assertRaisesRegex(ValueError, "distinct files"):
            end_turn.run(self.root)

    def test_no_existing_or_in_tree_output(self):
        output = self.work / "preserved"
        output.mkdir()
        sentinel = output / "sentinel"
        sentinel.write_bytes(b"preserved")
        with self.assertRaisesRegex(ValueError, "fresh unaliased directory"):
            end_turn.run(self.root, output)
        self.assertEqual(sentinel.read_bytes(), b"preserved")
        with self.assertRaisesRegex(ValueError, "outside the provider tree"):
            end_turn.run(self.root, self.root / "delta")


if __name__ == "__main__":
    unittest.main()
