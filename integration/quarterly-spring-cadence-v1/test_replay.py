import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import replay as cadence


class CadenceReplayTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name).resolve()
        self.root = self.work / "source"
        self.scene = self.root / cadence.SCENE
        self.scene.parent.mkdir(parents=True)
        self.before = b"prefix\n" + cadence.OLD + b"\nunchanged footer\n"
        self.after = b"prefix\n" + cadence.NEW + b"\nunchanged footer\n"
        self.enterContext(patch.multiple(
            cadence, BEFORE=cadence.pin(self.before), AFTER=cadence.pin(self.after),
        ))
        self.scene.write_bytes(self.before)

    def test_exact_forward_inverse_and_date_tokens(self):
        self.assertEqual(cadence.replay(self.before), self.after)
        self.assertEqual(cadence.replay(self.after, inverse=True), self.before)
        self.assertEqual(cadence.OLD.splitlines()[:2], cadence.NEW.splitlines()[:2])

    def test_refuses_same_size_unrelated_drift(self):
        with self.assertRaisesRegex(ValueError, "exact input"):
            cadence.replay(b"Prefix" + self.before[6:])

    def test_refuses_wrong_direction_and_partial_edit(self):
        for body, inverse in (
            (self.before, True),
            (self.after, False),
            (self.before.replace(b"0.50", b"0.25"), False),
        ):
            with self.subTest(inverse=inverse, size=len(body)):
                with self.assertRaisesRegex(ValueError, "exact input"):
                    cadence.replay(body, inverse=inverse)

    def test_refuses_duplicate_header_even_with_matching_input_pin(self):
        duplicate = self.before + cadence.OLD
        with patch.object(cadence, "BEFORE", cadence.pin(duplicate)):
            with self.assertRaisesRegex(ValueError, "one exact Imperial header"):
                cadence.replay(duplicate)

    def test_refuses_wrong_postimage(self):
        with patch.object(cadence, "AFTER", cadence.pin(b"wrong result")):
            with self.assertRaisesRegex(ValueError, "projected result"):
                cadence.replay(self.before)

    def test_read_only_default_and_external_scratch(self):
        self.assertFalse(cadence.run(self.root, None)["output_written"])
        output = self.work / "candidate.txt"
        self.assertTrue(cadence.run(self.root, output)["output_written"])
        self.assertEqual(output.read_bytes(), self.after)
        self.assertEqual(self.scene.read_bytes(), self.before)

    def test_refuses_existing_and_source_tree_outputs(self):
        output = self.work / "reserved.txt"
        output.write_bytes(b"protected")
        with self.assertRaises(FileExistsError):
            cadence.run(self.root, output)
        self.assertEqual(output.read_bytes(), b"protected")
        with self.assertRaisesRegex(ValueError, "outside the source root"):
            cadence.run(self.root, self.root / "candidate.txt")

    def make_fixture_symlink(self, link, target):
        try:
            link.symlink_to(target)
        except OSError as error:
            if getattr(error, "winerror", None) != 1314:
                raise
            self.skipTest("Windows refused symlink creation (WinError 1314)")

    def test_refuses_linked_scene_or_output(self):
        target = self.work / "link-target.txt"
        target.write_bytes(self.before)
        link = self.work / "link-output.txt"
        self.make_fixture_symlink(link, target)
        with self.assertRaisesRegex(ValueError, "unaliased path"):
            cadence.run(self.root, link)
        self.scene.unlink()
        self.make_fixture_symlink(self.scene, target)
        with self.assertRaisesRegex(ValueError, "unaliased regular file"):
            cadence.run(self.root, None)
        self.assertEqual(target.read_bytes(), self.before)

    def test_refuses_editing_only_input(self):
        editing = self.scene.with_name("editing_descr_strat.txt")
        self.scene.rename(editing)
        with self.assertRaises(FileNotFoundError):
            cadence.run(self.root, None)


if __name__ == "__main__":
    unittest.main()
